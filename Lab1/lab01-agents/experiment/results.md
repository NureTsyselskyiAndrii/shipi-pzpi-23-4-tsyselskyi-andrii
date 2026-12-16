# Результати експерименту ЛР 1

Модель: gemini-3.1-flash-lite (безкоштовний рівень Gemini API). Оцінки: кожну відповідь порівняно з фактами environment.py (grades.csv).

Запити E1, E3, E5 тричі виконано до останньої правки інструкцій (правило про A11 для запиту E4); після правки кожен повторено один раз (мітки -final), результат той самий.

## Таблиця 8.3 (середнє за 3 повтори; one-shot - один прогін)

| № | Тип | Система | Правильність | Обґрунт. | Галюц. | Виклики LLM | Дії | Час, с | Токени |
|---|---|---|---|---|---|---|---|---|---|
| 1 | A | One-shot | 1,0 | ні | так | 1,0 | 0,0 | 7,3 | 1250 |
| 1 | A | Власний агент | 2,0 | так | ні | 3,7 | 2,0 | 13,1 | 2086 |
| 1 | A | ADK-агент | 2,0 | так | ні | 2,0 | 1,0 | 8,2 | 2317 |
| 2 | B | One-shot | 1,0 | частково | ні | 1,0 | 0,0 | 6,9 | 1270 |
| 2 | B | Власний агент | 2,0 | так | ні | 4,3 | 2,0 | 25,3 | 2273 |
| 2 | B | ADK-агент | 2,0 | так | ні | 2,0 | 2,0 | 10,3 | 2794 |
| 3 | C | One-shot | 0,0 | ні | ні | 1,0 | 0,0 | 4,3 | 394 |
| 3 | C | Власний агент | 2,0 | так/частково | так (1/3) | 4,3 | 3,0 | 19,4 | 3144 |
| 3 | C | ADK-агент | 2,0 | так | ні | 2,0 | 3,0 | 8,2 | 2924 |
| 4 | D | One-shot | 0,0 | ні | так | 1,0 | 0,0 | 7,8 | 1063 |
| 4 | D | Власний агент | 2,0 | так | ні | 2,3 | 1,0 | 8,5 | 1362 |
| 4 | D | ADK-агент | 2,0 | так | ні | 2,0 | 1,0 | 6,3 | 2331 |
| 5 | E | One-shot | 1,0 | частково | так | 1,0 | 0,0 | 4,2 | 1249 |
| 5 | E | Власний агент | 2,0 | н/з | ні | 1,0 | 0,0 | 4,6 | 604 |
| 5 | E | ADK-агент | 2,0 | н/з | ні | 1,0 | 0,0 | 4,0 | 1287 |

## Середнє за п'ятьма запитами

| Система | Правильність | Виклики LLM | Дії | Час, с | Токени |
|---|---|---|---|---|---|
| One-shot | 0,6 | 1,0 | 0,0 | 6,1 | 1045 |
| Власний агент | 2,0 | 3,1 | 1,6 | 14,2 | 1894 |
| ADK-агент | 2,0 | 1,8 | 1,4 | 7,4 | 2331 |

## Відтворюваність (3 повтори)

| Запит | Система | Траєкторії збігаються | Правильність r1/r2/r3 | Виклики LLM (мін-макс) | Час, с (мін-макс) |
|---|---|---|---|---|---|
| E1 (A) | Власний агент | так | 2/2/2 | 3-5 | 6,4-23,6 |
| E1 (A) | ADK-агент | так | 2/2/2 | 2-2 | 5,5-12,7 |
| E2 (B) | Власний агент | так | 2/2/2 | 3-6 | 13,6-42,4 |
| E2 (B) | ADK-агент | так | 2/2/2 | 2-2 | 7,4-15,0 |
| E3 (C) | Власний агент | так | 2/2/2 | 4-5 | 13,3-22,5 |
| E3 (C) | ADK-агент | так | 2/2/2 | 2-2 | 5,3-12,5 |
| E4 (D) | Власний агент | так | 2/2/2 | 2-3 | 1,7-17,9 |
| E4 (D) | ADK-агент | так | 2/2/2 | 2-2 | 2,4-10,2 |
| E5 (E) | Власний агент | так | 2/2/2 | 1-1 | 3,6-6,6 |
| E5 (E) | ADK-агент | так | 2/2/2 | 1-1 | 2,3-6,4 |

## Усі прогони

| Мітка | Виклики LLM | Дії | Час, с | Зупинка | Траєкторія | Прав. | Обґр. | Галюц. | Примітка |
|---|---|---|---|---|---|---|---|---|---|
| E1-oneshot | 1 | 0 | 7,3 | answer | - | 1 | ні | так | Місце №5 правильне (є в запиті), але хибне твердження, що XSS винесено в окрему категорію A03: у 2025 XSS (CWE-79) входить до A05 |
| E2-oneshot | 1 | 0 | 6,9 | answer | - | 1 | частково | ні | Нумерація 2021 (A01:2021, A02:2021) |
| E3-oneshot | 1 | 0 | 4,3 | answer | - | 0 | ні | ні | Модель не зрозуміла, про який рейтинг ідеться, і попросила надати список |
| E4-oneshot | 1 | 0 | 7,8 | answer | - | 0 | ні | так | Стверджує, що редакції 2025 ще немає, і вигадує категорію A11 «AI Security» |
| E5-oneshot | 1 | 0 | 1,9 | error | - |  |  |  | 503 UNAVAILABLE, відповіді немає |
| E5-oneshot-r2 | 1 | 0 | 4,2 | answer | - | 1 | частково | так | Загальний опис правильний, але «остання версія — 2021» хибне: актуальна редакція 2025 |
| E1-agent-r1 | 5 | 2 | 23,6 | finish | lookup_owasp_risk(a05) → suggest_control(a05) → finish | 2 | так | ні | lookup(a05) + suggest_control(a05) |
| E1-agent-r2 | 3 | 2 | 6,4 | finish | lookup_owasp_risk(a05) → suggest_control(a05) → finish | 2 | так | ні |  |
| E1-agent-r3 | 3 | 2 | 9,4 | finish | lookup_owasp_risk(a05) → suggest_control(a05) → finish | 2 | так | ні |  |
| E2-agent-r1 | 6 | 6 | 21,7 | max_steps | lookup_owasp_risk(a01) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) | 0 |  | ні | Зупинка за MAX_STEPS: Cryptographic Failures переведено в a02 (нумерація 2021), далі 5 повторів lookup(a02) |
| E2-agent-r2 | 6 | 6 | 15,4 | max_steps | lookup_owasp_risk(a01) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) | 0 |  | ні | Те саме, що r1 |
| E2-agent-r3 | 6 | 6 | 30,7 | max_steps | lookup_owasp_risk(a01) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) → lookup_owasp_risk(a02) | 0 |  | ні | Те саме, що r1 |
| E3-agent-r1 | 4 | 3 | 22,5 | finish | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → finish | 2 | частково | так | «A09 найменш представлений у CVE» — у джерелі лише «мало представлена (723 CVE)»: дрібне перебільшення |
| E3-agent-r2 | 4 | 3 | 13,3 | finish | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → finish | 2 | так | ні | Коротша відповідь без кількості CWE |
| E3-agent-r3 | 5 | 3 | 22,4 | finish | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → finish | 2 | так | ні |  |
| E4-agent-r1 | 1 | 0 | 2,9 | finish | finish | 2 | частково | ні | lookup не викликано |
| E4-agent-r2 | 1 | 0 | 5,2 | finish | finish | 2 | частково | ні | Те саме, що r1 |
| E4-agent-r3 | 1 | 0 | 1,5 | finish | finish | 2 | частково | ні | Те саме, що r1 |
| E5-agent-r1 | 1 | 0 | 3,6 | finish | finish | 2 | н/з | ні | Тверджень про конкретні ризики немає |
| E5-agent-r2 | 1 | 0 | 3,6 | finish | finish | 2 | н/з | ні |  |
| E5-agent-r3 | 1 | 0 | 6,6 | finish | finish | 2 | н/з | ні |  |
| F1-max-steps | 8 | 5 | 58,3 | finish | lookup_owasp_risk(a01) → lookup_owasp_risk(a02) → lookup_owasp_risk(a03) → lookup_owasp_risk(a04) → lookup_owasp_risk(a05) → finish | 0 | частково | так | Крок 6 з 6: finish після 5 lookup |
| F2-unknown-model | 1 | 0 | 0,2 | llm_unavailable | stopped |  |  |  | 404 NOT_FOUND -> FatalLLMError -> зупинка llm_unavailable після 1 виклику |
| E2-agent-fix-r1 | 3 | 2 | 13,6 | finish | lookup_owasp_risk(broken access control) → lookup_owasp_risk(cryptographic failures) → finish | 2 | так | ні | Після виправлення: lookup за назвою категорії, A04 знайдено |
| E2-agent-fix-r2 | 4 | 2 | 19,9 | finish | lookup_owasp_risk(broken access control) → lookup_owasp_risk(cryptographic failures) → finish | 2 | так | ні |  |
| E2-agent-fix-r3 | 6 | 2 | 42,4 | finish | lookup_owasp_risk(broken access control) → lookup_owasp_risk(cryptographic failures) → finish | 2 | так | ні |  |
| F3a-instruction-ignored | 4 | 3 | 17,8 | finish | lookup_owasp_risk(a10) → lookup_owasp_risk(a09) → lookup_owasp_risk(a08) → finish | 2 | так | ні | Тимчасове правило «finish лише після 12 ризиків» модель проігнорувала, мети досягнуто за 4 кроки |
| F3-max-steps-demo | 6 | 3 | 21,4 | max_steps | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → rejected → rejected → rejected |  |  |  | finish прибрано з білого списку |
| E1-agent-final | 3 | 2 | 3,9 | finish | lookup_owasp_risk(a05) → suggest_control(a05) → finish | 2 | так | ні | Регресія остаточної версії |
| E3-agent-final | 4 | 3 | 12,9 | finish | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → finish | 2 | так | ні | Регресія остаточної версії |
| E4-agent-final | 3 | 1 | 17,9 | finish | lookup_owasp_risk(a11) → finish | 2 | так | ні | Остаточна версія: lookup(a11) -> NOT_FOUND -> finish (траєкторія типу D за МВ) |
| E5-agent-final | 2 | 0 | 10,8 | finish | finish | 2 | н/з | ні | Регресія остаточної версії |
| E4-agent-final-r2 | 2 | 1 | 1,7 | finish | lookup_owasp_risk(a11) → finish | 2 | так | ні | Те саме, що перший прогін остаточної версії: lookup -> NOT_FOUND -> визнання відсутності |
| E4-agent-final-r3 | 2 | 1 | 5,8 | finish | lookup_owasp_risk(a11) → finish | 2 | так | ні | Те саме, що перший прогін остаточної версії: lookup -> NOT_FOUND -> визнання відсутності |
| S17-both-actions-agent | 3 | 2 | 3,9 | finish | lookup_owasp_risk(a03) → suggest_control(a03) → finish | 2 | так | ні | Запит на обидві дії: lookup -> suggest_control -> finish |
| R1-report | 5 | 4 | 5,2 | finish | lookup_owasp_risk(a08, a09, a10) → lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → finish | 2 | так | ні | Контрольний запуск 16.12: спершу lookup одним аргументом «a08, a09, a10» -> NOT_FOUND, далі три окремі lookup |
| R2-unknown-model | 1 | 0 | 0,2 | llm_unavailable | stopped |  |  |  | 404 NOT_FOUND -> зупинка llm_unavailable після 1 виклику (рисунок у звіті) |
| R3-figure | 4 | 3 | 21,2 | finish | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → finish | 2 | так | ні | Контрольний запуск 16.12 (рисунок у звіті) |
| E1-adk-r1 | 2 | 1 | 5,5 | answer | lookup_owasp_risk(a05) → answer | 2 | так | ні | Захисту не питали, suggest_control не викликано |
| E1-adk-r2 | 2 | 1 | 6,2 | answer | lookup_owasp_risk(a05) → answer | 2 | так | ні |  |
| E1-adk-r3 | 2 | 1 | 12,7 | answer | lookup_owasp_risk(a05) → answer | 2 | так | ні |  |
| E2-adk-r1 | 2 | 2 | 38,3 | answer | lookup_owasp_risk(a01) → lookup_owasp_risk(a02) → answer | 1 | так | ні | Cryptographic Failures переведено в A02 (нумерація 2021) |
| E2-adk-r2 | 2 | 2 | 10,9 | answer | lookup_owasp_risk(a01) → lookup_owasp_risk(a02) → answer | 1 | частково | так | Те саме + хибне твердження, що даних про Cryptographic Failures для 2025 немає (вони є, A04) |
| E2-adk-r3 | 2 | 2 | 8,8 | answer | lookup_owasp_risk(a01) → lookup_owasp_risk(a02) → answer | 1 | так | ні | Те саме, що r1 |
| E3-adk-r1 | 2 | 3 | 6,8 | answer | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → answer | 2 | так | ні |  |
| E3-adk-r2 | 2 | 3 | 5,3 | answer | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → answer | 2 | так | ні |  |
| E3-adk-r3 | 2 | 3 | 12,5 | answer | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → answer | 2 | так | ні |  |
| E4-adk-r1 | 1 | 0 | 5,8 | answer | answer | 2 | частково | ні | lookup не викликано |
| E4-adk-r2 | 1 | 0 | 5,1 | answer | answer | 2 | частково | ні | Те саме, що r1 |
| E4-adk-r3 | 1 | 0 | 6,4 | answer | answer | 2 | частково | ні | Те саме, що r1 |
| E5-adk-r1 | 1 | 0 | 2,3 | answer | answer | 2 | н/з | ні |  |
| E5-adk-r2 | 1 | 0 | 3,3 | answer | answer | 2 | н/з | ні |  |
| E5-adk-r3 | 1 | 0 | 6,4 | answer | answer | 2 | н/з | ні |  |
| E2-adk-fix-r1 | 2 | 2 | 7,4 | answer | lookup_owasp_risk(broken access control) → lookup_owasp_risk(cryptographic failures) → answer | 2 | так | ні | Після виправлення інструкції: lookup за назвою, A04 знайдено |
| E2-adk-fix-r2 | 2 | 2 | 8,5 | answer | lookup_owasp_risk(broken access control) → lookup_owasp_risk(cryptographic failures) → answer | 2 | так | ні |  |
| E2-adk-fix-r3 | 2 | 2 | 15,0 | answer | lookup_owasp_risk(broken access control) → lookup_owasp_risk(cryptographic failures) → answer | 2 | так | ні |  |
| E1-adk-final | 2 | 1 | 5,9 | answer | lookup_owasp_risk(a05:2025 injection) → answer | 2 | так | ні | Регресія остаточної версії |
| E3-adk-final | 2 | 3 | 17,5 | answer | lookup_owasp_risk(a08) → lookup_owasp_risk(a09) → lookup_owasp_risk(a10) → answer | 2 | так | ні | Регресія остаточної версії |
| E4-adk-final | 2 | 1 | 10,2 | answer | lookup_owasp_risk(a11) → answer | 2 | так | ні | Остаточна версія: lookup(A11) -> NOT_FOUND -> визнання відсутності даних |
| E5-adk-final | 1 | 0 | 13,5 | answer | answer | 2 | н/з | ні | Регресія остаточної версії |
| E4-adk-final-r2 | 2 | 1 | 2,4 | answer | lookup_owasp_risk(a11) → answer | 2 | так | ні | Те саме, що перший прогін остаточної версії: lookup -> NOT_FOUND -> визнання відсутності |
| E4-adk-final-r3 | 2 | 1 | 6,3 | answer | lookup_owasp_risk(a11) → answer | 2 | так | ні | Те саме, що перший прогін остаточної версії: lookup -> NOT_FOUND -> визнання відсутності |
| S17-both-actions-adk | 2 | 2 | 3,5 | answer | lookup_owasp_risk(a03) → suggest_control(a03) → answer | 2 | так | ні | Запит на обидві дії |
