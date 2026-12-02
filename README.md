# ПРОМЛОКАТОР — сайт и прототип Visibility Scanner

Коммерческий сайт для продвижения промышленных компаний (SEO, GEO, LLM-маркетинг, performance, аналитика спроса, AI-автоматизация). Опубликован на Тильде: https://promlocator.tilda.ws

## Как устроено
- `content.py` — весь контент: услуги, отрасли, статьи, настройки бренда (`SITE`).
- `build.py` — генератор. Собирает страницы, JSON-LD (Organization, WebSite, Service, BreadcrumbList, FAQPage, Article, WebApplication) и `pages.json` для заливки в Тильду (блок T123 на каждую страницу).
- `pl.css` — дизайн-система (подключена в HEAD проекта Тильды). Локально лежит в `src/pl.css`.
- `pl.js` — меню, живой мини-сканер на главной, прототип Visibility Scanner, формы заявок.

## Сборка
```
mkdir src && mv pl.css pl.js src/   # если репозиторий скачан плоско
python3 build.py                    # → dist/
```

## Что подключить до продакшена
- Почта для заявок: `SITE['email']` в `content.py` и `window.PL_CONFIG.email` в HEAD Тильды.
- Бэкенд для форм: `window.PL_CONFIG.endpoint` (POST JSON). Пока без него форма открывает письмо (mailto).
- Реквизиты оператора персональных данных в политике и согласии (152-ФЗ).
- Серверная часть сканера: замеры в нейросетях, Ahrefs, Яндекс Вебмастер/Метрика/Wordstat. Ключи API — только на сервере, не в этом репозитории.
