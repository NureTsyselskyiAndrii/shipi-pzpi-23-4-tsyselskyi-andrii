---
tags: [terraform, змінні]
aliases: [tfvars, variables]
source: "https://developer.hashicorp.com/terraform/language/values/variables"
updated: 2026-12-17
---
# Змінні Terraform
Вхідні змінні – це параметри модуля. Завдяки їм той самий код створює різні середовища.

## Звідки Terraform бере значення змінної

Значення змінної може надійти з кількох джерел. Пріоритет від найвищого до найнижчого:

1. параметри `-var` і `-var-file` у командному рядку;
2. файли `*.auto.tfvars` в алфавітному порядку;
3. файл `terraform.tfvars.json`;
4. файл `terraform.tfvars`;
5. змінні оточення з префіксом `TF_VAR_`;
6. значення `default` у самій змінній.

Якщо змінна не має `default` і значення не задано, Terraform запитає його перед плануванням.

## Як перевіряти значення змінних

Значення змінної перевіряє блок `validation`: помилка з'явиться ще до плану, а не під час створення ресурсів.

```hcl
variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Дозволено dev, staging або prod."
  }
}
```

Для кожного середовища тримають свій файл `terraform.tfvars`: [[Середовища dev, staging і prod]]. Паролі в ці файли не пишуть, для них є інші способи: [[Секрети в Terraform]].
