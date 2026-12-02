# China Auto Tur

Учебный веб-проект на Django для подбора, расчёта стоимости «под ключ» и заказа автомобилей из Китая.

## Стек и структура проекта

- **Backend:** Python 3, Django (`requirements.txt`), PostgreSQL (`china_auto_tur`)
- **Frontend:** Django Templates (`templates/`), CSS3 (`static/css/style.css`, БЭМ + адаптив), Vanilla JS (`static/js/main.js`)
- **Приложения:**
  - `config/` — настройки (`settings.py`), корневой роутинг (`urls.py`), общие утилиты (`utils.py`)
  - `pages/` — главная страница, «О компании», «Контакты», политика, опрос, обратный звонок, 404 и SEO-файлы (`robots.txt`, `sitemap.xml`, `llms.txt`)
  - `catalog/` — марки, автомобили, комплектации, опции, каталог с SQL-фильтрацией, карточка авто, кабинет закупок байера и команда `seed`
  - `calc/` — калькулятор растаможки/доставки «под ключ» и аннуитетного кредита (`/calc/`, `/calc/api/`)
  - `orders/` — оформление заказа (`/order/`) и быстрая AJAX-заявка с автоподбором модели (`/quick/`)
  - `blog/` — новости и статьи, публикация сотрудниками, авто-оглавление по `<h2>`
  - `accounts/` — вход, регистрация, выход и личный кабинет со сменой статусов заявок

## Установка и запуск

1. **Создание и активация окружения:**

   - macOS / Linux:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
   - Windows:
     ```cmd
     python -m venv venv
     venv\Scripts\activate
     ```

2. **Установка зависимостей:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Настройка базы данных:**

   Создайте базу данных PostgreSQL `china_auto_tur` (параметры подключения задаются в `config/settings.py` в секции `DATABASES`), затем выполните миграции и заполните базу начальными данными:

   ```bash
   python manage.py migrate
   python manage.py seed
   ```

   Команда `seed` загрузит автомобили из `static/img/cars/`, комплектации, опции, курс CNY, таможенные ставки, статьи и тестовых пользователей:
   - Менеджер: `manager` / `manager12345`
   - Клиент: `client` / `client12345`
   - Байер: `buyer` / `buyer12345`

4. **Запуск сервера:**

   - macOS / Linux:
     ```bash
     python3 manage.py runserver
     ```
   - Windows:
     ```cmd
     python manage.py runserver
     ```

   После запуска сайт доступен по адресу `http://127.0.0.1:8000/`.

## Основные разделы

- `/` — главная страница, баннер, быстрый фильтр марок, опрос, обратный звонок
- `/catalog/` и `/catalog/<slug>/` — каталог с фильтрами/сортировкой и карточка автомобиля
- `/calc/` — онлайн-калькулятор стоимости «под ключ» и кредита
- `/order/?car=<slug>` — оформление заказа с выбором комплектации и опций
- `/news/` — новости и статьи (`/news/add/` — публикация для сотрудников)
- `/about/`, `/contacts/`, `/policy/` — информация о компании, форма обратной связи, политика
- `/accounts/login/`, `/accounts/register/`, `/accounts/cabinet/` — личный кабинет клиента/менеджера
- `/purchases/` — кабинет закупок для байеров и менеджеров
- `/admin/` — админ-панель Django

## Тесты

```bash
python manage.py test
```
