# Regional Price & Deals

Course project for CS Python, Turin Polytechnic University in Tashkent (Project 1).

A platform that helps people in the Fergana Valley save money on everyday
shopping. An operator enters shop prices on a private website, and a Telegram
bot publishes posts to a channel at the scheduled time.

## Planned parts

- **web**: a Django website for shops, products, prices, baskets and posts
- **worker**: a Telegram publisher that sends scheduled posts to the channel
- **database**: SQLite, shared by both parts

## Planned tools

Python 3.11+, Django 5, aiogram 3, SQLite, Docker Compose

## Run it on Windows

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py seed_demo
.venv\Scripts\python manage.py createsuperuser
.venv\Scripts\python manage.py runserver
```

Put your own `DJANGO_SECRET_KEY` in `.env`, then open
http://127.0.0.1:8000/admin/

`seed_demo` adds demo cities, stores, products, six weeks of prices
and some promotions. The stores and prices are invented.

Run the tests with `.venv\Scripts\python manage.py test`.

## Status

Done: database for cities, stores, categories, products and price history,
the Django admin for them, and demo data. Next: custom pages.
