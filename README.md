# AIEmployee
# Создание проекта
gh project create --title "AIEmployee" --format table

# Добавление issues в проект
gh project item-add <project-id> <issue-number>

1. scripts/project_manager.py

Основной скрипт для создания проекта с полной структурой:

    ✅ Создание проекта V2
    ✅ Добавление 4 custom fields (Status, Priority, Type, Target Date)
    ✅ Создание 8 views/досок (Инбокс, Дорожная карта, Бэкенд, Фронтенд и т.д.)

2. scripts/issue_manager.py

Управление issues и их распределением в проекте
3. scripts/setup.sh

Bash скрипт для быстрой настройки (проверка зависимостей, установка и запуск)
4. scripts/requirements.txt

Python зависимости (requests, python-dotenv)
5. scripts/README.md

Полная документация по использованию скриптов


🚀 Как использовать
Шаг 1: Создать Personal Access Token
bash

# Перейдите на [https://github.com/settings/tokens]
# Создайте токен с разрешениями: repo, project

Шаг 2: Установить переменные окружения
bash

export GITHUB_TOKEN='your_token_here'
export GITHUB_OWNER='normalnyjaleksandr'
export GITHUB_REPO='AIEmployee'

Шаг 3: Запустить setup скрипт
bash

cd AIEmployee
bash scripts/setup.sh

Или вручную:
bash
```
cd scripts
pip install -r requirements.txt
python3 project_manager.py
```