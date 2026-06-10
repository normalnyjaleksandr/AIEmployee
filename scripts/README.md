# Scripts для управления GitHub Projects V2

## Содержание

- `project_manager.py` - Создание и настройка проекта
- `issue_manager.py` - Управление issues и их распределением
- `setup.sh` - Bash скрипт для быстрой настройки
- `requirements.txt` - Python зависимости

## Требования

- Python 3.8+
- GitHub Personal Access Token
- Доступ к репозиторию

## Быстрый старт

### 1. Создание Personal Access Token

1. Перейдите на https://github.com/settings/tokens
2. Нажмите "Generate new token" → "Generate new fine-grained token"
3. Выдайте следующие разрешения:
   - ✅ `repo` (полный доступ к репозиториям)
   - ✅ `project` (управление проектами)
4. Скопируйте токен

### 2. Установка переменной окружения

```bash
export GITHUB_TOKEN='your_token_here'
export GITHUB_OWNER='normalnyjaleksandr'
export GITHUB_REPO='AIEmployee'
```

### 3. Запуск setup скрипта

```bash
bash setup.sh
```

Или вручную:

```bash
cd scripts
pip install -r requirements.txt
python3 project_manager.py
```

## Использование

### Создание проекта

```python
from project_manager import GitHubProjectManager

manager = GitHubProjectManager(
    token='your_token',
    owner='normalnyjaleksandr',
    repo='AIEmployee'
)

project_id = manager.setup_project()
```

### Добавление issues в проект

```python
from issue_manager import IssueManager

manager = IssueManager(
    token='your_token',
    owner='normalnyjaleksandr',
    repo='AIEmployee',
    project_id='project_id_from_setup'
)

manager.add_issue_to_project(issue_number=1)
```

## Структура проекта

После запуска скрипта будут созданы:

### Custom Fields
- **Status**: Draft, Ready, In Progress, In Review, Done
- **Priority**: Critical, High, Medium, Low
- **Type**: Task, Bug, Feature, Epic
- **Target Date**: Дата завершения

### Views (Доски)
- 📥 Инбокс - Table view для всех новых задач
- 🗺️ Дорожная карта - Roadmap view по целевым датам
- 💻 Бэкенд - Board view для backend задач
- 🎨 Фронтенд - Board view для frontend задач
- 🚀 Фулстек - Board view для fullstack задач
- 🧪 Тестирование - Board view для тестирования
- 🐛 Баги - Board view для ошибок
- ⚡ Срочное - Board view для критичных задач

## Автоматизация

Для полной автоматизации распределения issues используйте GitHub Actions:

```yaml
name: Distribute Issue
on:
  issues:
    types: [opened]

jobs:
  distribute:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run issue manager
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          ISSUE_NUMBER: ${{ github.event.issue.number }}
        run: |
          cd scripts
          pip install -r requirements.txt
          python3 issue_manager.py
```

## Ошибки и решения

### Error: GITHUB_TOKEN not found
- Убедитесь, что токен установлен как переменная окружения
- `export GITHUB_TOKEN='your_token'`

### Error: GraphQL Error
- Проверьте, что токен имеет правильные разрешения
- Убедитесь в правильности owner и repo

### Error: project_config.json not found
- Запустите `python3 project_manager.py` перед использованием issue_manager.py

## Лицензия

MIT
