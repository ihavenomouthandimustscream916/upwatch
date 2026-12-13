# UpWatch

[![CI](https://github.com/ihavenomouthandimustscream916/upwatch/actions/workflows/ci.yml/badge.svg)](https://github.com/ihavenomouthandimustscream916/upwatch/actions/workflows/ci.yml)


Система моніторингу доступності мережевих сервісів для малих організацій. UpWatch періодично перевіряє сервери, сайти та мережеві пристрої (ICMP / TCP / HTTP), автоматично відкриває інцидент у разі збою та надсилає сповіщення черговому інженеру.

Навчальний проєкт з дисципліни «Інженерія програмного забезпечення».

## Структура репозиторію

```
upwatch/
├── docs/        # проєктна документація (.docx)
│   └── diagrams/  # діаграми (BPMN, UML / PlantUML)
├── upwatch/     # код: моделі, перевірки, сервіс моніторингу, CLI
├── tests/       # unit-тести (pytest)
├── requirements.txt
├── .gitignore
└── README.md
```

## Документація

| Документ | Файл |
|---|---|
| Бріф проєкту | [docs/01_Project_Brief.docx](docs/01_Project_Brief.docx) |
| Проєктне бачення | [docs/02_Vision_Document.docx](docs/02_Vision_Document.docx) |
| Специфікація v0.1 | [docs/03_Specification_v0.1.docx](docs/03_Specification_v0.1.docx) |
| Склад команди | [docs/04_Team.docx](docs/04_Team.docx) |
| Специфікація вимог (SRS) | [docs/SRS.docx](docs/SRS.docx) |
| План проєкту | [docs/project_plan.docx](docs/project_plan.docx) |
| Тест-план | [docs/test_plan.docx](docs/test_plan.docx) |
| **Project Portfolio** (навігатор по всіх ЛР) | [docs/PROJECT_PORTFOLIO.md](docs/PROJECT_PORTFOLIO.md) |

## Моделі процесів

BPMN-діаграма ключового процесу «Обробка збою вузла»: перевірка за таймером → N невдач поспіль → інцидент і сповіщення в Telegram → підтвердження інженером → автозакриття після відновлення.

![BPMN: Обробка збою вузла](docs/diagrams/bpmn_incident_process.svg)

Файли: [bpmn_incident_process.bpmn](docs/diagrams/bpmn_incident_process.bpmn) (BPMN 2.0 XML, відкривається в Camunda Modeler або [demo.bpmn.io](https://demo.bpmn.io)) · [.svg](docs/diagrams/bpmn_incident_process.svg) · [.png](docs/diagrams/bpmn_incident_process.png). Опис – розділ 7 [SRS](docs/SRS.docx).

## Architecture

UML-діаграми в PlantUML: вихідний код (`.puml`) і зображення (`.png`) лежать у [docs/diagrams](docs/diagrams). Опис – розділ 8 [SRS](docs/SRS.docx).

| Діаграма | Що показує | Файли |
|---|---|---|
| Use Case | актори та варіанти використання (US-001 – US-014) | [use_case.puml](docs/diagrams/use_case.puml) · [png](docs/diagrams/use_case.png) |
| Class | сутності (Node, CheckResult, Incident, User…) і сервісний шар | [class.puml](docs/diagrams/class.puml) · [png](docs/diagrams/class.png) |
| Sequence | перевірка вузла: відкриття / закриття інциденту, сповіщення | [sequence_node_check.puml](docs/diagrams/sequence_node_check.puml) · [png](docs/diagrams/sequence_node_check.png) |

![Use Case Diagram](docs/diagrams/use_case.png)

![Class Diagram](docs/diagrams/class.png)

![Sequence Diagram](docs/diagrams/sequence_node_check.png)

## Запуск

Потрібен Python 3.10+.

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux / macOS: source .venv/bin/activate
pip install -r requirements.txt

python -m upwatch check tcp github.com --port 443      # разова перевірка
python -m upwatch add web http https://github.com --interval 60
python -m upwatch run 1                                # перевірити вузол #1 і зберегти результат
```

## Тести

```bash
pip install -r requirements-dev.txt
pytest                     # unit-тести + звіт покриття (pytest-cov)
```

Тести в [tests/](tests) не звертаються до зовнішньої мережі: перевірки підміняються фейками, TCP / HTTP перевіряються на локальних серверах. Тест-кейси описані в [docs/test_plan.docx](docs/test_plan.docx).

## Стек (попередній)

Python 3.12 · Flask · SQLite (SQLAlchemy) · APScheduler · pytest · GitHub Actions