# Project Portfolio: UpWatch

Система моніторингу доступності мережевих сервісів для малих організацій: періодично перевіряє сервери, сайти та мережеві пристрої (ICMP / TCP / HTTP), відкриває інцидент у разі збою та сповіщає чергового інженера в Telegram.

Навчальний проєкт з дисципліни «Інженерія програмного забезпечення», 2026.

## Команда

| Учасник | Роль |
|---|---|
| [ihavenomouthandimustscream916](https://github.com/ihavenomouthandimustscream916) | Project Lead, аналітик, архітектор, розробник, тестувальник (проєкт виконується індивідуально) |

## Репозиторій

- GitHub: https://github.com/ihavenomouthandimustscream916/upwatch
- CI Status: [![CI](https://github.com/ihavenomouthandimustscream916/upwatch/actions/workflows/ci.yml/badge.svg)](https://github.com/ihavenomouthandimustscream916/upwatch/actions/workflows/ci.yml)
- Дошка задач: [GitHub Projects «UpWatch»](https://github.com/users/ihavenomouthandimustscream916/projects/1)

## Артефакти за лабораторними роботами

| ЛР | Тема | Документи / артефакти | Посилання |
|----|------|-----------------------|-----------|
| ЛР1 | Ідея та середовище | Бріф, Бачення, Специфікація v0.1, Склад команди | [docs/](.) |
| ЛР2 | Вимоги (SRS) | SRS (ISO/IEC/IEEE 29148), 14 User Stories, GitHub Issues #1–#14 | [SRS.docx](SRS.docx) · [Issues](https://github.com/ihavenomouthandimustscream916/upwatch/issues?q=label%3Auser-story) |
| ЛР3 | Планування (Agile) | MoSCoW, Story Points, Milestones Sprint 0–3, Kanban, Roadmap (Gantt), план і ризики | [project_plan.docx](project_plan.docx) · [Projects](https://github.com/users/ihavenomouthandimustscream916/projects/1) |
| ЛР4 | BPMN | Процес «Обробка збою вузла» (BPMN 2.0) | [diagrams/bpmn_incident_process.bpmn](diagrams/bpmn_incident_process.bpmn) · [png](diagrams/bpmn_incident_process.png) |
| ЛР5 | Архітектура (UML) | Use Case, Class, Sequence (PlantUML) | [diagrams/](diagrams) |
| ЛР6 | Розробка (Git) | US-002: перевірки ICMP / TCP / HTTP; GitHub Flow, PR з ШІ code review | [PR #18](https://github.com/ihavenomouthandimustscream916/upwatch/pull/18) |
| ЛР7 | Метрики та рефакторинг | radon: CC, MI, Halstead; SOLID-рефакторинг, метрики до / після | [PR #19](https://github.com/ihavenomouthandimustscream916/upwatch/pull/19) |
| ЛР8 | Тестування | Тест-план (18 тест-кейсів), 53 unit-тести pytest, покриття 96 % | [test_plan.docx](test_plan.docx) · [tests/](../tests) · [PR #20](https://github.com/ihavenomouthandimustscream916/upwatch/pull/20) |
| ЛР9 | CI/CD | GitHub Actions: тести на Python 3.10 / 3.12, поріг покриття, контроль складності, badge | [ci.yml](../.github/workflows/ci.yml) · [PR #21](https://github.com/ihavenomouthandimustscream916/upwatch/pull/21) · [Actions](https://github.com/ihavenomouthandimustscream916/upwatch/actions) |

## Ключові рішення проєкту

- **Self-hosted, без агентів.** UpWatch працює на одному сервері в локальній мережі й перевіряє вузли «ззовні» (ICMP / TCP / HTTP), тому на контрольовані вузли нічого не встановлюється.
- **Поріг N невдач поспіль (за замовчуванням 3).** Захищає від хибних тривог через короткочасні збої мережі; інцидент відкривається лише на N-й невдачі, тому повторних сповіщень немає.
- **Python + SQLite (SQLAlchemy 2.0).** Мінімум залежностей для малої організації; база – один файл.
- **Реєстр перевірок і впровадження залежностей.** Новий тип перевірки додається без зміни наявного коду (OCP), а `MonitoringService` отримує фабрику перевірок ззовні (DIP) – тому логіку можна тестувати без мережі.
- **Windows ping і «Destination host unreachable».** Успіхом вважається лише відповідь з `TTL=` – інакше вимкнений вузол виглядав би доступним (знайдено на code review в ЛР6).
- **GitHub Flow + Squash and merge.** Кожна задача – окрема гілка і PR, історія `main` – один коміт на задачу; CI перевіряє кожен PR.

## Використання ШІ у проєкті

- **ЛР1:** Claude – генерація й порівняння ідей проєкту.
- **ЛР2:** Claude – перевірка вимог на повноту й несуперечливість.
- **ЛР3:** Claude – первинний розподіл MoSCoW, оцінка Story Points, перелік ризиків (оцінки скориговано вручну).
- **ЛР4:** Claude – сценарій процесу, чернетка BPMN XML, перевірка діаграми (діаграму спрощено).
- **ЛР5:** Claude – PlantUML-код трьох діаграм (Use Case переставлено, Sequence спрощено з 29 до 15 кроків).
- **ЛР6:** Claude Code – написання коду US-002; Claude – code review (9 зауважень: 7 прийнято, 2 відхилено).
- **ЛР7:** Claude – аналіз якості та SOLID; radon – вимірювання метрик.
- **ЛР8:** Claude – генерація тестів; мутаційна перевірка виявила 2 слабкі тести, їх виправлено.
- **ЛР9:** Claude – налаштування CI-конвеєра.
