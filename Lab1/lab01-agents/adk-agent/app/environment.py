"""Середовище агента: перевірені відомості про ризики OWASP Top 10:2025.

Детермінований код без LLM. Редакція: OWASP Top 10:2025.

Джерела фактів (перевірено 10.12.2026):
- OWASP Top 10:2025, https://owasp.org/Top10/2025/ — сторінки категорій A01-A10,
  розділи Background, Score table (кількість CWE) і How to prevent (заходи захисту);
- OWASP Top 10:2021, https://owasp.org/Top10/2021/ — попередні назви категорій A07 і A09.

Об'єкти середовища: десять категорій редакції 2025 з ідентифікаторами a01-a10.
"""

import re

OWASP_RISKS: dict[str, dict[str, str]] = {
    "a01": {
        "code": "A01:2025",
        "name": "Broken Access Control",
        "name_uk": "Порушення контролю доступу",
        "description": (
            "Зберігає перше місце, як і в редакції 2021; у 100 % протестованих "
            "застосунків знайдено певну форму порушення контролю доступу. Категорія "
            "охоплює 40 CWE, зокрема CWE-200, CWE-918 (SSRF) і CWE-352 (CSRF), і має "
            "найбільшу кількість випадків у зібраних даних."
        ),
    },
    "a02": {
        "code": "A02:2025",
        "name": "Security Misconfiguration",
        "name_uk": "Хибна конфігурація безпеки",
        "description": (
            "Піднялася з 5-го місця редакції 2021; у 100 % протестованих застосунків "
            "знайдено певну форму хибної конфігурації із середньою частотою 3,00 %. "
            "Охоплює 16 CWE, серед них CWE-16 Configuration і CWE-611 (XXE)."
        ),
    },
    "a03": {
        "code": "A03:2025",
        "name": "Software Supply Chain Failures",
        "name_uk": "Збої ланцюга постачання програмного забезпечення",
        "description": (
            "Розширення категорії, що вперше з'явилася в редакції 2013 як A9 «Using "
            "Components with Known Vulnerabilities»: тепер охоплює всі збої ланцюга "
            "постачання, а не лише компоненти з відомими вразливостями. Посіла перше "
            "місце в опитуванні спільноти (50 % респондентів), має найвищу середню "
            "частоту виявлення серед категорій і 6 CWE, зокрема CWE-1104 і CWE-1395."
        ),
    },
    "a04": {
        "code": "A04:2025",
        "name": "Cryptographic Failures",
        "name_uk": "Криптографічні збої",
        "description": (
            "Опустилася на дві позиції, з 2-го на 4-те місце; стосується відсутності "
            "криптографії, недостатньо стійкої криптографії та витоку криптографічних "
            "ключів. Охоплює 32 CWE, серед найпоширеніших CWE-327 (зламаний або "
            "ризикований алгоритм) і CWE-338 (криптографічно слабкий генератор "
            "псевдовипадкових чисел)."
        ),
    },
    "a05": {
        "code": "A05:2025",
        "name": "Injection",
        "name_uk": "Ін'єкції",
        "description": (
            "Опустилася з 3-го на 5-те місце; на ін'єкції перевіряли 100 % застосунків. "
            "Категорія має найбільшу кількість CVE серед усіх категорій і 37 CWE та "
            "включає міжсайтовий скриптинг (CWE-79, понад 30 000 CVE) і SQL-ін'єкції "
            "(понад 14 000 CVE)."
        ),
    },
    "a06": {
        "code": "A06:2025",
        "name": "Insecure Design",
        "name_uk": "Небезпечне проєктування",
        "description": (
            "Опустилася з 4-го на 6-те місце; категорію введено в редакції 2021. "
            "Стосується вад проєктування й архітектури, зокрема вад бізнес-логіки, "
            "закликає ширше застосовувати моделювання загроз, безпечні патерни "
            "проєктування й еталонні архітектури та охоплює 39 CWE."
        ),
    },
    "a07": {
        "code": "A07:2025",
        "name": "Authentication Failures",
        "name_uk": "Збої автентифікації",
        "description": (
            "Зберегла 7-ме місце з редакції 2021, де мала назву «Identification and "
            "Authentication Failures». Охоплює 36 CWE, зокрема CWE-287 (неналежна "
            "автентифікація), CWE-384 (фіксація сесії) і CWE-798 (жорстко закодовані "
            "облікові дані)."
        ),
    },
    "a08": {
        "code": "A08:2025",
        "name": "Software or Data Integrity Failures",
        "name_uk": "Порушення цілісності ПЗ або даних",
        "description": (
            "Залишилася на 8-му місці з уточненою назвою (у 2021 — «Software and Data "
            "Integrity Failures»); стосується неперевіреної цілісності ПЗ, коду й даних "
            "і порушення меж довіри на нижчому рівні, ніж A03. Охоплює 14 CWE, серед "
            "них CWE-829, CWE-915 і CWE-502 (десеріалізація недовірених даних)."
        ),
    },
    "a09": {
        "code": "A09:2025",
        "name": "Security Logging and Alerting Failures",
        "name_uk": "Збої журналювання та сповіщення безпеки",
        "description": (
            "Зберегла 9-те місце; назву змінено з «Security Logging and Monitoring "
            "Failures», щоб наголосити на сповіщенні, яке спонукає реагувати на події. "
            "Категорію важко тестувати, вона мало представлена в даних CVE (лише 723 "
            "CVE) і охоплює 5 CWE, зокрема CWE-117 і CWE-532 (чутливі дані в журналах)."
        ),
    },
    "a10": {
        "code": "A10:2025",
        "name": "Mishandling of Exceptional Conditions",
        "name_uk": "Неналежна обробка виняткових ситуацій",
        "description": (
            "Нова категорія редакції 2025, що охоплює 24 CWE. Стосується неналежної "
            "обробки помилок, логічних помилок, «відкриття за збою» (failing open) та "
            "інших сценаріїв, спричинених аномальними умовами, зокрема CWE-209 "
            "(повідомлення про помилку з чутливою інформацією) і CWE-476."
        ),
    },
}

# Заходи захисту з розділів How to prevent сторінок OWASP Top 10:2025 (друга дія).
CONTROLS: dict[str, list[str]] = {
    "a01": [
        "виконувати перевірки доступу лише в довіреному серверному коді або serverless API, "
        "де нападник не може змінити перевірку чи її метадані",
        "забороняти доступ за замовчуванням (deny by default), крім публічних ресурсів",
        "реалізувати механізми контролю доступу один раз і повторно використовувати їх, "
        "мінімізуючи використання CORS",
        "перевіряти право власності на записи замість дозволу будь-якому користувачу "
        "створювати, читати, змінювати чи видаляти будь-який запис",
    ],
    "a02": [
        "повторюваний автоматизований процес посилення захисту (hardening): однаково "
        "налаштовані середовища розроблення, QA і продакшн з різними обліковими даними",
        "мінімальна платформа без зайвих функцій, компонентів, документації та зразків",
        "регулярно переглядати й оновлювати конфігурації відповідно до бюлетенів "
        "безпеки, оновлень і патчів",
    ],
    "a03": [
        "централізовано формувати й вести перелік компонентів ПЗ (SBOM)",
        "відстежувати не лише прямі, а й транзитивні залежності; вилучати "
        "невикористовувані залежності та компоненти",
        "безперервно інвентаризувати версії компонентів (OWASP Dependency-Track, "
        "OWASP Dependency-Check, retire.js) і стежити за CVE та NVD",
    ],
    "a04": [
        "класифікувати дані й визначити, які з них чутливі",
        "не зберігати чутливі дані без потреби; шифрувати всі чутливі дані у стані спокою",
        "використовувати перевірені реалізації актуальних стійких алгоритмів і протоколів",
        "зберігати найчутливіші ключі в апаратному або хмарному HSM",
    ],
    "a05": [
        "відокремлювати дані від команд і запитів: безпечний API, параметризований "
        "інтерфейс або ORM",
        "позитивна валідація вхідних даних на сервері (додатковий, не повний захист)",
        "для залишкових динамічних запитів екранувати спеціальні символи синтаксисом "
        "конкретного інтерпретатора",
    ],
    "a06": [
        "безпечний життєвий цикл розроблення за участі фахівців з безпеки застосунків",
        "бібліотека безпечних патернів проєктування або перевірених компонентів",
        "моделювання загроз для критичних частин: автентифікація, контроль доступу, "
        "бізнес-логіка, ключові потоки",
        "вимоги й засоби безпеки в user stories",
    ],
    "a07": [
        "багатофакторна автентифікація проти credential stuffing, brute force і "
        "повторного використання викрадених облікових даних",
        "не постачати й не розгортати систему з обліковими даними за замовчуванням",
        "перевіряти нові та змінені паролі за списками найгірших і скомпрометованих паролів",
    ],
    "a08": [
        "цифрові підписи або подібні механізми для перевірки джерела й незмінності ПЗ і даних",
        "бібліотеки й залежності (npm, Maven) лише з довірених репозиторіїв",
        "процес рев'ю змін коду й конфігурації",
        "сегрегація, конфігурація та контроль доступу в конвеєрі CI/CD",
    ],
    "a09": [
        "журналювати всі збої входу, контролю доступу й серверної валідації з достатнім "
        "контекстом користувача і зберігати журнали достатньо довго для розслідування",
        "журналювати кожну частину застосунку із засобом безпеки — і успіх, і невдачу",
        "формат журналів, зручний для систем керування журналами, і коректне кодування "
        "даних журналу проти ін'єкцій",
    ],
    "a10": [
        "перехоплювати й обробляти кожну можливу помилку там, де вона виникає "
        "(зрозуміле повідомлення, запис у журнал, за потреби сповіщення), і мати "
        "глобальний обробник винятків",
        "за збою посеред транзакції відкочувати її повністю (failing closed)",
        "обмеження частоти запитів, квоти ресурсів і throttling",
    ],
}

NOT_FOUND = "NOT_FOUND"

# Альтернативні назви: англійські та українські назви категорій -> ідентифікатор.
_ALIASES: dict[str, str] = {}
for _key, _risk in OWASP_RISKS.items():
    for _name in (_risk["name"], _risk["name_uk"]):
        _ALIASES[re.sub(r"[\s_]+", "-", _name.lower().replace("'", ""))] = _key
_ALIASES.update(
    {
        "access-control": "a01",
        "misconfiguration": "a02",
        "supply-chain": "a03",
        "cryptography": "a04",
        "injection": "a05",
        "sql-injection": "a05",
        "xss": "a05",
        "insecure-design": "a06",
        "authentication": "a07",
        "integrity": "a08",
        "logging": "a09",
        "exceptional-conditions": "a10",
    }
)


def normalize_risk(risk: str) -> str:
    """Зводить 'A1', 'a01', 'A01:2025', '1', ' Broken access control ', 'ін’єкції' до ключа.

    Повертає ідентифікатор a01-a10 або нормалізований рядок, якого немає в середовищі.
    """
    text = risk.strip().lower()
    for apostrophe in ("’", "ʼ", "'", "`"):
        text = text.replace(apostrophe, "")
    text = re.sub(r"[\s_]+", "-", text)
    if re.search(r"20(0|1|2)\d", text.replace("2025", "")):
        return text  # інша редакція (2021, 2017 ...): нумерація інша, у середовищі її немає
    text = re.sub(r"[:\-]?2025$", "", text).strip("-")
    match = re.fullmatch(r"a?0?(\d{1,2})", text) or re.match(
        r"a0?(\d{1,2})(?:-|:|$)", text
    )
    if match and 1 <= int(match.group(1)) <= 10:
        return f"a{int(match.group(1)):02d}"
    return _ALIASES.get(text, text)


def lookup_owasp_risk(risk: str) -> str:
    """Return verified information about one OWASP Top 10:2025 web application risk.

    Use it when the user asks about a specific risk category of the OWASP Top 10
    (2025 edition): its rank, what it covers, its notable CWEs and how its position
    changed since 2021. Call it once per risk.

    Args:
        risk: risk identifier such as "a01" ... "a10" (also accepts "A05:2025",
            "5" or the category name, for example "Injection").

    Returns:
        "<id>: <code> <name> (<Ukrainian name>). <description>" or a line starting
        with NOT_FOUND if the environment has no such risk.
    """
    key = normalize_risk(risk)
    if key not in OWASP_RISKS:
        return (
            f"{NOT_FOUND}: no verified information about '{risk}' in OWASP Top 10:2025."
        )
    item = OWASP_RISKS[key]
    return f"{key}: {item['code']} {item['name']} ({item['name_uk']}). {item['description']}"


def suggest_control(risk: str) -> str:
    """Return verified prevention controls for one OWASP Top 10:2025 risk.

    Use it when the user asks how to prevent, mitigate or protect against a specific
    OWASP Top 10 risk. The controls come from the "How to prevent" section of the
    official OWASP Top 10:2025 page of that risk.

    Args:
        risk: risk identifier such as "a01" ... "a10" (also accepts "A05:2025",
            "5" or the category name).

    Returns:
        "<id> controls: 1) ...; 2) ..." or a line starting with NOT_FOUND.
    """
    key = normalize_risk(risk)
    if key not in CONTROLS:
        return f"{NOT_FOUND}: no verified controls for '{risk}' in OWASP Top 10:2025."
    items = "; ".join(f"{i}) {text}" for i, text in enumerate(CONTROLS[key], start=1))
    return f"{key} controls ({OWASP_RISKS[key]['code']}): {items}."


def list_owasp_risks() -> str:
    """Return identifiers and names of all risks known to the environment."""
    return ", ".join(f"{key} {item['name']}" for key, item in OWASP_RISKS.items())
