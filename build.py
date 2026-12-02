# -*- coding: utf-8 -*-
"""ПРОМЛОКАТОР static generator.
Outputs:
  dist/<slug>.html   full standalone preview pages (local review)
  dist/pages.json    Tilda payload: slug, title, descr, noindex, html (T123 body + JSON-LD)
  dist/pl.css, dist/pl.js
"""
import json, html, re, shutil, pathlib
from content import SITE, NAV, REGIONS, SERVICES, INDUSTRIES, ARTICLES

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / 'dist'
E = html.escape
PAGES = []          # registry for pages.json and sitemap
ORDER = []          # sheet numbers for the footer title block

def U(slug=''): return SITE['url'] + ('/' + slug if slug else '')

LOGO = '''<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><circle cx="15" cy="15" r="11.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M15 1v8M15 21v8M1 15h8M21 15h8" stroke="currentColor" stroke-width="2"/><rect x="12" y="12" width="6" height="6" fill="#E4570F"/></svg>'''

ORG = {"@context": "https://schema.org", "@type": "Organization", "name": SITE['name'], "url": SITE['url'],
       "description": SITE['description'], "email": SITE['email'], "areaServed": "RU",
       "knowsAbout": ["Промышленное SEO", "Generative Engine Optimization", "LLM-маркетинг", "Яндекс Директ", "VK Реклама", "Аналитика поискового спроса", "AI-автоматизация продаж"]}
WEBSITE = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE['name'], "url": SITE['url'], "inLanguage": "ru-RU"}

def crumbs_ld(trail):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": U(s)} for i, (s, n) in enumerate(trail)]}

def faq_ld(faq):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}

# ---------------------------------------------------------------- chrome
def header(active):
    items = ''.join(f'<li><a href="/{s}"{" aria-current=\"page\"" if s == active else ""}>{t}</a></li>' for s, t in NAV)
    return f'''<a class="skip" href="#main">Перейти к содержанию</a>
<header class="hdr"><div class="wrap">
<a class="logo" href="/" aria-label="{SITE['name']} — на главную">{LOGO}<span>{SITE['name']}</span></a>
<ul class="nav" id="pl-nav">{items}</ul>
<a class="btn go" href="/scanner">Проверить видимость</a>
<button class="burger" type="button" aria-expanded="false" aria-controls="pl-nav">Меню</button>
</div></header>
<main id="main">'''

def footer(sheet_name):
    svc = ''.join(f'<li><a href="/{s["slug"]}">{s["short"]}</a></li>' for s in SERVICES)
    ind = ''.join(f'<li><a href="/{i["slug"]}">{i["name"]}</a></li>' for i in INDUSTRIES[:8])
    return f'''</main>
<footer class="foot"><div class="wrap">
<div class="foot-grid">
<div><h2>Услуги</h2><ul>{svc}</ul></div>
<div><h2>Отрасли</h2><ul>{ind}</ul></div>
<div><h2>Компания</h2><ul><li><a href="/scanner">Сканер видимости</a></li><li><a href="/tarify">Тарифы</a></li><li><a href="/keisy">Кейсы</a></li><li><a href="/metodologiya">Методология</a></li><li><a href="/geografiya">География</a></li><li><a href="/o-kompanii">О компании</a></li><li><a href="/blog">Блог</a></li></ul></div>
<div><h2>Связаться</h2><ul><li><a href="/kontakty">Контакты</a></li><li><a href="mailto:{SITE['email']}">{SITE['email']}</a></li><li><a href="/kontakty#zayavka">Запросить консультацию</a></li></ul></div>
</div>
<div class="stamp" aria-label="Штамп страницы">
<div><b>{SITE['name']}</b><span>Промышленный поиск и performance-рост</span></div>
<div><span>Документ</span><b>{E(sheet_name)}</b></div>
<div><span>Редакция</span><b>12.2026</b></div>
<div><span>Лист</span><b>{{SHEET}}</b></div>
</div>
<div class="legal"><span>© 2026 {SITE['name']}</span><span><a href="/politika">Политика обработки персональных данных</a> · <a href="/soglasie">Согласие на обработку</a></span></div>
</div></footer>'''

def cta(title='Посмотрите, как вас находят — до разговора с менеджером',
        text='Сканер соберёт поисковые сценарии и вопросы к нейросетям по вашей продукции. Это бесплатно и занимает пару минут.'):
    return f'''<section class="cta"><div class="wrap"><div><h2>{title}</h2><p>{text}</p></div>
<div class="actions"><a class="btn go" href="/scanner">Открыть сканер</a><a class="btn ghost" href="/kontakty#zayavka">Обсудить задачу</a></div></div></section>'''

def crumbs(trail):
    parts = ['<a href="/">Главная</a>'] + [f'<a href="/{s}">{n}</a>' for s, n in trail[:-1]] + [E(trail[-1][1])]
    return '<nav class="crumbs" aria-label="Навигация">' + ' / '.join(parts) + '</nav>'

def faq_html(faq, title='Частые вопросы'):
    items = ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)
    return f'<section><div class="wrap"><div class="sec-head"><h2>{title}</h2><p></p></div><div class="faq">{items}</div></div></section>'

def lead_form(source, full=True, title='Запросить стратегию и коммерческое предложение'):
    region_opts = ''.join(f'<option>{n}</option>' for _, n in REGIONS)
    extra = f'''<div class="row"><label class="fld"><span>Продукция</span><input name="products" autocomplete="off"></label>
<label class="fld"><span>Регионы продвижения</span><input name="regions" list="pl-reg"></label></div>
<datalist id="pl-reg">{region_opts}</datalist>
<label class="fld"><span>Задачи бизнеса</span><textarea name="goals" placeholder="Например: выйти на новые регионы, заменить импортных поставщиков у заказчиков, снизить стоимость заявки"></textarea></label>
<div class="row"><label class="fld"><span>Текущие каналы маркетинга</span><input name="channels" placeholder="SEO, Директ, выставки, тендерные площадки…"></label>
<label class="fld"><span>Ориентир бюджета в месяц (необязательно)</span><select name="budget"><option value="">Пока не знаю</option><option>до 150 000 ₽</option><option>150 000 – 400 000 ₽</option><option>400 000 – 1 000 000 ₽</option><option>более 1 000 000 ₽</option></select></label></div>
<label class="fld"><span>Дополнительно</span><textarea name="note"></textarea></label>''' if full else '<label class="fld"><span>Коротко о задаче</span><textarea name="note"></textarea></label>'
    return f'''<div class="panel"><h2 style="font-size:24px">{title}</h2>
<form data-lead="{source}" novalidate>
<div class="row"><label class="fld"><span>Компания *</span><input name="company" required autocomplete="organization"></label>
<label class="fld"><span>Сайт</span><input name="site" inputmode="url" placeholder="zavod.ru"></label></div>
<div class="row"><label class="fld"><span>Контактное лицо *</span><input name="name" required autocomplete="name"></label>
<label class="fld"><span>Телефон</span><input name="phone" type="tel" autocomplete="tel"></label></div>
<label class="fld"><span>Рабочая почта *</span><input name="email" type="email" required autocomplete="email"></label>
{extra}
<input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
<label class="chk"><input type="checkbox" name="consent" required><span>Даю <a href="/soglasie">согласие на обработку персональных данных</a> в соответствии с <a href="/politika">политикой</a> (152-ФЗ).</span></label>
<p class="err" role="alert"></p>
<button class="btn go" type="submit">Отправить заявку</button>
</form>
<div class="ok-msg" role="status"><p><b>Заявка отправлена.</b> Мы ответим в течение рабочего дня и предложим время для разговора.</p></div></div>'''

def page(slug, title, descr, body, active='', schema=None, noindex=False, sheet=None):
    PAGES.append({'slug': slug, 'title': title, 'descr': descr, 'noindex': noindex, 'body': body, 'active': active,
                  'schema': [ORG, WEBSITE] if slug == '' else (schema or []), 'sheet': sheet or title.split(' | ')[0]})

# ---------------------------------------------------------------- home
def home():
    svc = ''.join(f'<a class="svc" href="/{s["slug"]}"><h3>{s["short"]}</h3><p>{s["card"]}</p><span class="more">Подробнее</span></a>' for s in SERVICES)
    ind = ''.join(f'<a href="/{i["slug"]}"><h3>{i["name"]}</h3><p>{i["card"]}</p></a>' for i in INDUSTRIES)
    faq = [('Чем вы отличаетесь от обычного SEO-агентства?', 'Мы не продаём отдельные услуги. SEO, GEO, реклама и аналитика работают на одной модели данных: продукция, отрасль, покупатель, запрос, регион, канал и заявка. Поэтому решения принимаются по цепочке до продаж, а не по позициям.'),
           ('Работаете только с промышленностью?', 'Да. Мы специализируемся на производителях и B2B-поставщиках: машиностроение, оборудование, электротехника, металлургия, химия, стройматериалы, автоматизация и комплектующие.'),
           ('Что даёт бесплатный сканер?', 'Карту поисковых сценариев по вашей продукции, набор вопросов для проверки в нейросетях и план того, что будет измерено. Реальные замеры запускаются после подключения источников данных — мы не показываем выдуманные оценки.'),
           ('Сколько стоят услуги?', 'Стоимость зависит от количества товарных направлений, регионов и каналов. Мы рассчитываем её после диагностики. Уровни работ описаны на странице тарифов.')]
    body = f'''<section class="hero"><div class="wrap"><div class="hero-grid">
<div><h1>Промышленные компании должны быть видны там, где их ищут заказчики</h1>
<p class="lead">Яндекс, Google, ответы нейросетей, реклама — в России и за рубежом. Мы объединяем продвижение в поиске и нейросетях, настройку рекламы, сквозную аналитику и PR в одну систему, которая превращает видимость в заявки от закупщиков и инженеров.</p>
<div class="actions"><a class="btn go" href="/scanner">Проверить видимость бесплатно</a><a class="btn ghost" href="/uslugi">Посмотреть услуги</a></div>
<p class="dim"><span>от поискового запроса до коммерческого предложения</span></p></div>
<div class="probe" aria-live="polite"><label for="probe-in">Что вы производите?</label>
<input id="probe-in" placeholder="например, полимерные вкладыши" autocomplete="off">
<div class="cols"><div><h3>Как это ищут в поиске</h3><ul data-q></ul></div><div><h3>Что спрашивают у нейросетей</h3><ul data-ai></ul></div></div>
<p class="note">Сценарии собраны по вашим словам, без замеров. Проверку в Яндексе и нейросетях запускает сканер.</p>
<a class="btn go" data-go href="/scanner">Построить полную карту</a></div>
</div></div></section>

<section class="dark"><div class="wrap"><div class="sec-head"><h2>Одна модель данных вместо разрозненных подрядчиков</h2>
<p>SEO-агентство смотрит на позиции, рекламщик — на клики, продажи — на сделки. Мы связываем всё в цепочку и видим, где теряется спрос.</p></div>
<ol class="chain"><li>Компания</li><li>Продукция</li><li>Технология</li><li>Задача клиента</li><li>Отрасль</li><li>Покупатель</li><li>Запрос и промпт</li><li>Регион</li><li>Канал</li><li>Заявка</li></ol>
</div></section>

<section><div class="wrap"><div class="sec-head"><h2>Направления работы</h2><p>Каждое направление можно заказать отдельно, но сильнее всего они работают вместе.</p></div>
<div class="g3">{svc}</div></div></section>

<section class="sheet"><div class="wrap"><div class="sec-head"><h2>Отраслевая экспертиза</h2><p>В каждой отрасли свой язык спроса: марки, ГОСТы, совместимость, аналоги. Мы строим семантику на этом языке.</p></div>
<div class="ind">{ind}</div></div></section>

<section><div class="wrap"><div class="sec-head"><h2>Как устроена работа</h2><p>Сначала показываем ценность на ваших данных, потом обсуждаем договор.</p></div>
<ol class="steps"><li><h3>Сканер</h3><p>Вы описываете продукцию и регионы, система строит карту спроса.</p></li>
<li><h3>Замеры</h3><p>Проверяем поиск, нейросети, сайт и рекламные возможности.</p></li>
<li><h3>Мини-консалтинг</h3><p>Разбираем ситуацию, конкурентов и приоритеты.</p></li>
<li><h3>Стратегия и КП</h3><p>Предлагаем набор работ, бюджет и метрики.</p></li>
<li><h3>Развитие</h3><p>Ежемесячно расширяем охват и считаем заявки.</p></li></ol></div></section>

<section class="sheet"><div class="wrap"><div class="sec-head"><h2>Честные данные в каждом отчёте</h2><p>Мы разделяем то, что измерено, то, что оценил сторонний сервис, и то, что является выводом аналитика.</p></div>
<div class="legend"><div><b><i class="dot m"></i>Измерение</b><p>Ваши Метрика и Вебмастер, сохранённые ответы нейросетей с датой и промптом.</p></div>
<div><b><i class="dot e"></i>Оценка сервиса</b><p>Ahrefs, Wordstat, прогнозы рекламных кабинетов — ориентиры со своей погрешностью.</p></div>
<div><b><i class="dot h"></i>Гипотеза</b><p>Выводы и рекомендации, которые мы проверяем тестами.</p></div></div>
<p style="margin-top:22px"><a href="/blog-izmereniya-ocenki-gipotezy">Почему это важно для бюджета</a></p></div></section>

<section><div class="wrap"><div class="sec-head"><h2>Уровни работ</h2><p>От фундамента в поиске до маркетинга и продаж с искусственным интеллектом.</p></div>
<div class="g3"><a class="svc" href="/tarify#fundament"><h3>Фундамент</h3><p>Аудит, структура сайта под спрос, техническая оптимизация и первичная проверка видимости в нейросетях.</p><span class="more">Состав работ</span></a>
<a class="svc" href="/tarify#rost"><h3>Рост</h3><p>Продвижение в поиске и нейросетях, настройка рекламы, приведение заявок и сквозная аналитика.</p><span class="more">Состав работ</span></a>
<a class="svc" href="/tarify#transformaciya"><h3>Трансформация</h3><p>ИИ-агенты, автоматическая обработка заявок, помощники продаж и интеграция с CRM.</p><span class="more">Состав работ</span></a></div></div></section>
<section class="sheet tight"><div class="wrap"><div class="g2"><div><h2>Ещё по запросу</h2></div><div><ul class="ticks"><li><a href="/zarubezhnye-rynki">Продвижение на зарубежных рынках</a></li><li><a href="/pr-i-publikacii">PR-статьи и публикации в отраслевых СМИ</a></li><li><a href="/skvoznaya-analitika">Настройка сквозной аналитики</a></li><li><a href="/performance">Настройка рекламных кампаний и приведение заявок</a></li></ul></div></div></div></section>
{faq_html(faq)}
{cta()}'''
    page('', f'{SITE["name"]} — продвижение промышленных компаний: SEO, GEO, реклама и AI',
         SITE['description'], body, schema=[ORG, WEBSITE, faq_ld(faq)], sheet='Главная')

# ---------------------------------------------------------------- services
def services():
    cards = ''.join(f'<a class="svc" href="/{s["slug"]}"><h3>{s["short"]}</h3><p>{s["card"]}</p><span class="more">Подробнее</span></a>' for s in SERVICES)
    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("uslugi","Услуги")])}
<h1>Услуги для промышленных компаний</h1>
<p class="lead">Девять направлений, связанных общей аналитикой: поиск, нейросети, реклама и заявки, аналитика, зарубежные рынки и PR. Берите одно или собирайте систему — данные и выводы остаются едиными.</p></div></section>
<section><div class="wrap"><div class="g3">{cards}</div></div></section>{cta()}'''
    page('uslugi', 'Услуги по продвижению промышленных компаний | ' + SITE['name'],
         'SEO, видимость в нейросетях, настройка рекламы и лидогенерация, сквозная аналитика, зарубежные рынки, PR-публикации и ИИ-автоматизация для производителей.',
         body, active='uslugi', schema=[crumbs_ld([('', 'Главная'), ('uslugi', 'Услуги')])], sheet='Услуги')
    for s in SERVICES:
        others = ''.join(f'<a class="svc" href="/{o["slug"]}"><h3>{o["short"]}</h3><p>{o["card"]}</p></a>' for o in SERVICES if o is not s)[:]
        probs = ''.join(f'<li>{E(p)}</li>' for p in s['problems'])
        inc = ''.join(f'<li>{E(p)}</li>' for p in s['includes'])
        steps = ''.join(f'<li><h3>{E(a)}</h3><p>{E(b)}</p></li>' for a, b in s['steps'])
        body = f'''<section class="page-hero"><div class="wrap">{crumbs([("uslugi","Услуги"),(s["slug"],s["short"])])}
<h1>{E(s["h1"])}</h1><p class="lead">{E(s["lead"])}</p>
<div class="actions"><a class="btn go" href="/scanner">Проверить видимость</a><a class="btn ghost" href="/kontakty#zayavka">Обсудить проект</a></div></div></section>
<section class="sheet"><div class="wrap"><div class="g2"><div><h2>С чем к нам приходят</h2><ul class="ticks">{probs}</ul></div>
<div><h2>Что входит в работу</h2><ul class="ticks">{inc}</ul></div></div></div></section>
<section><div class="wrap"><div class="sec-head"><h2>Этапы</h2><p>Порядок работ, который мы проходим на каждом проекте.</p></div><ol class="steps">{steps}</ol></div></section>
<section class="tight sheet"><div class="wrap"><div class="g2"><div><h2>Как измеряем результат</h2></div><div><p>{E(s["measure"])}</p></div></div></div></section>
<section><div class="wrap"><div class="sec-head"><h2>Работает вместе с другими направлениями</h2><p>Данные одного направления усиливают решения в другом.</p></div><div class="g3">{others}</div></div></section>
{faq_html(s["faq"])}{cta()}'''
        trail = [('', 'Главная'), ('uslugi', 'Услуги'), (s['slug'], s['short'])]
        svc_ld = {"@context": "https://schema.org", "@type": "Service", "name": s['short'], "serviceType": s['short'], "description": s['descr'],
                  "provider": {"@type": "Organization", "name": SITE['name'], "url": SITE['url']}, "areaServed": "RU", "audience": {"@type": "BusinessAudience", "name": "Промышленные предприятия и производители"}}
        page(s['slug'], s['title'] + ' | ' + SITE['name'], s['descr'], body, active='uslugi',
             schema=[crumbs_ld(trail), svc_ld, faq_ld(s['faq'])], sheet=s['short'])

# ---------------------------------------------------------------- industries
def industries():
    ind = ''.join(f'<a href="/{i["slug"]}"><h3>{i["name"]}</h3><p>{i["card"]}</p></a>' for i in INDUSTRIES)
    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("otrasli","Отрасли")])}
<h1>Отрасли, в которых мы работаем</h1>
<p class="lead">Покупатели в разных отраслях ищут по-разному: по марке стали, серии автомата, типоразмеру подшипника или задаче применения. Для каждой отрасли — своя семантика, свои вопросы к нейросетям и своя структура сайта.</p></div></section>
<section><div class="wrap"><div class="ind">{ind}</div></div></section>{cta()}'''
    page('otrasli', 'Продвижение по отраслям промышленности | ' + SITE['name'],
         'Продвижение машиностроения, оборудования, электротехники, металлургии, химии, стройматериалов, автоматизации и комплектующих: семантика, GEO и реклама для каждой отрасли.',
         body, active='otrasli', schema=[crumbs_ld([('', 'Главная'), ('otrasli', 'Отрасли')])], sheet='Отрасли')
    for i in INDUSTRIES:
        q = ''.join(f'<p class="q">{E(x)}</p>' for x in i['queries'])
        pr = ''.join(f'<p class="q ai">{E(x)}</p>' for x in i['prompts'])
        pain = ''.join(f'<li>{E(x)}</li>' for x in i['pain'])
        do = ''.join(f'<li>{E(x)}</li>' for x in i['do'])
        others = ''.join(f'<a href="/{o["slug"]}"><h3>{o["name"]}</h3><p>{o["card"]}</p></a>' for o in INDUSTRIES if o is not i)
        faq = [(f'Можно ли проверить видимость нашей продукции в отрасли «{i["name"]}»?', 'Да. Откройте сканер, укажите продукцию и регионы — он построит карту поисковых сценариев и вопросов к нейросетям. Замеры запускаются после подключения источников данных.'),
               ('Вы работаете с узкоспециализированной продукцией?', f'Да. Чем уже продукт, тем важнее точная семантика. Мы собираем её вместе с вашими инженерами и отделом продаж, которые работают с аудиторией: {i["buyers"]}.')]
        body = f'''<section class="page-hero"><div class="wrap">{crumbs([("otrasli","Отрасли"),(i["slug"],i["name"])])}
<h1>Продвижение: {E(i["name"].lower())}</h1><p class="lead">{E(i["intro"])}</p>
<div class="actions"><a class="btn go" href="/scanner?product={E(i["p"])}">Проверить видимость продукции</a><a class="btn ghost" href="/kontakty#zayavka">Обсудить задачу</a></div></div></section>
<section class="sheet"><div class="wrap"><div class="g2"><div><h2>Как ищут в поиске</h2><p class="muted">Примеры формулировок запросов в отрасли.</p>{q}</div>
<div><h2>Что спрашивают у нейросетей</h2><p class="muted">Вопросы в свободной форме — так звучит спрос в AI-поиске.</p>{pr}</div></div></div></section>
<section><div class="wrap"><div class="g2"><div><h2>Частые проблемы видимости</h2><ul class="ticks">{pain}</ul></div>
<div><h2>Что мы делаем</h2><ul class="ticks">{do}</ul></div></div>
<p style="margin-top:28px">Кто принимает решения: {E(i["buyers"])}. Контент и реклама строятся с учётом каждой из этих ролей.</p></div></section>
{faq_html(faq)}
<section class="sheet"><div class="wrap"><div class="sec-head"><h2>Другие отрасли</h2><p></p></div><div class="ind">{others}</div></div></section>{cta()}'''
        trail = [('', 'Главная'), ('otrasli', 'Отрасли'), (i['slug'], i['name'])]
        page(i['slug'], f'Продвижение компаний: {i["name"].lower()} | ' + SITE['name'],
             f'SEO, GEO и реклама для отрасли «{i["name"]}»: как покупатели ищут {i["p"]}, какие вопросы задают нейросетям и как сделать продукцию заметной.',
             body, active='otrasli', schema=[crumbs_ld(trail), faq_ld(faq)], sheet=i['name'])

# ---------------------------------------------------------------- scanner
def scanner():
    regs = ''.join(f'<label class="chk"><input type="checkbox" name="regions" value="{k}"{" checked" if k=="russia" else ""}><span>{n}</span></label>' for k, n in REGIONS)
    inds = '<option value="">Не выбрано</option>' + ''.join(f'<option>{i["name"]}</option>' for i in INDUSTRIES)
    faq = [('Это реальная проверка или демонстрация?', 'Сейчас в браузере строится карта сценариев и набор промптов по вашим данным — без измерений. Замеры в Яндексе, Ahrefs и нейросетях выполняются на сервере после подключения источников; результаты присылаем в отчёте.'),
           ('Какие данные нужны?', 'Название компании и продукция обязательны. Сайт, регионы, конкуренты и свои запросы делают карту точнее.'),
           ('Что будет в отчёте?', 'Видимость в поиске и нейросетях, спрос по регионам, конкуренты, рекламные возможности, приоритеты и следующий шаг. Каждый показатель помечен: измерение, оценка сервиса или гипотеза.')]
    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("scanner","Сканер видимости")])}
<h1>Сканер видимости промышленной компании</h1>
<p class="lead">Опишите продукцию и рынки. Сканер построит карту поисковых сценариев, вопросы к нейросетям и план замеров по четырём модулям: нейросети, поиск, спрос и география, реклама и заявки.</p></div></section>
<section class="sheet"><div class="wrap"><div class="scan">
<div class="panel"><form id="scan-form" novalidate>
<label class="fld"><span>Компания *</span><input name="company" required autocomplete="organization"></label>
<label class="fld"><span>Сайт</span><input name="site" inputmode="url" placeholder="zavod.ru"></label>
<label class="fld"><span>Что производите? *</span><textarea name="products" required placeholder="По одному направлению в строке, например:&#10;полимерные вкладыши&#10;мягкие контейнеры"></textarea></label>
<label class="fld"><span>Отрасль</span><select name="industry">{inds}</select></label>
<fieldset class="fld" style="border:0;padding:0;margin:0 0 16px"><legend style="font-size:14px;color:var(--ink2);margin-bottom:6px">География продвижения</legend><div class="regs">{regs}</div></fieldset>
<label class="fld"><span>Конкуренты (необязательно)</span><input name="competitors" placeholder="Через запятую"></label>
<label class="fld"><span>Интересующие запросы (необязательно)</span><textarea name="queries" placeholder="Через запятую или с новой строки"></textarea></label>
<label class="fld"><span>Рабочая почта для отчёта</span><input name="email" type="email" autocomplete="email"></label>
<p class="err" id="scan-err" role="alert"></p>
<button class="btn go" type="submit">Построить карту видимости</button>
<p class="muted" style="font-size:14px;margin-top:12px">Карта строится в браузере, данные никуда не отправляются, пока вы не оставите заявку.</p>
</form></div>
<div><div id="scan-result" class="result" aria-live="polite">
<h2>Предварительная карта</h2><p id="r-summary"></p>
<div class="tabs" role="tablist"><button type="button" role="tab" aria-selected="true" aria-controls="tp-map">Семантическая карта</button><button type="button" role="tab" aria-selected="false" aria-controls="tp-llm">Промпты для нейросетей</button><button type="button" role="tab" aria-selected="false" aria-controls="tp-data">План замеров</button></div>
<div id="tp-map" class="tabpane on"><div id="r-map"></div></div>
<div id="tp-llm" class="tabpane"><div id="r-llm"></div></div>
<div id="tp-data" class="tabpane"><div id="r-data"></div></div>
<div class="callout"><p>Это предварительная структура, а не замер. Оценки видимости, позиций и спроса появятся в отчёте после проверки источников. Мы не выдаём результат небольшой выборки за картину всего рынка.</p></div>
<h2 style="margin-top:36px">Что будет дальше</h2>
<ol class="steps" style="margin-bottom:36px"><li><h3>Замеры</h3><p>Поиск, нейросети, сайт, спрос по регионам.</p></li><li><h3>AI-отчёт</h3><p>Ситуация, конкуренты, потенциал.</p></li><li><h3>План</h3><p>Приоритетные улучшения и каналы.</p></li><li><h3>КП</h3><p>Состав работ, бюджет, метрики.</p></li></ol>
{lead_form('scanner', True, 'Получить полный отчёт и коммерческое предложение')}
</div>
<div id="scan-empty" class="panel" style="background:transparent"><h2 style="font-size:22px">Четыре модуля отчёта</h2>
<ul class="ticks"><li><b>LLM и GEO.</b> Упоминается ли компания и продукция, кого рекомендуют вместо вас, какие источники цитируют.</li>
<li><b>SEO.</b> Позиции, оценка трафика, ссылки, конкуренты, технические проблемы, региональная видимость.</li>
<li><b>Спрос и география.</b> Частотность, динамика, намерения, регионы и потенциальные рынки.</li>
<li><b>Реклама и заявки.</b> Посадочные страницы, путь к заявке, рекламные возможности, аналитика.</li></ul></div>
</div></div></div></section>
{faq_html(faq)}'''
    page('scanner', 'Сканер видимости: проверка компании в поиске и нейросетях | ' + SITE['name'],
         'Бесплатная предварительная диагностика промышленной компании: семантическая карта продукции, вопросы к нейросетям, план замеров SEO, GEO, спроса и рекламы.',
         body, active='scanner', schema=[crumbs_ld([('', 'Главная'), ('scanner', 'Сканер видимости')]), faq_ld(faq),
         {"@context": "https://schema.org", "@type": "WebApplication", "name": "Сканер видимости " + SITE['name'], "applicationCategory": "BusinessApplication", "operatingSystem": "Web", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "RUB"}}],
         sheet='Сканер видимости')

# ---------------------------------------------------------------- tariffs
def tariffs():
    faq = [('Почему нет цен на сайте?', 'Объём работ сильно зависит от числа товарных направлений, регионов и каналов. Чтобы не называть цифру наугад, мы считаем стоимость после диагностики и показываем, из чего она складывается.'),
           ('Можно начать с одного направления?', 'Да. Часто начинают с «Фундамента», а после первых результатов подключают рекламу и работу с нейросетями.'),
           ('Какой минимальный срок работы?', 'Для SEO и GEO разумный горизонт — от шести месяцев. Аудит и стратегию можно заказать как отдельный проект.')]
    def plan(id_, name, sub, who, items, main=False):
        li = ''.join(f'<li>{x}</li>' for x in items)
        return f'<div class="plan{" main" if main else ""}" id="{id_}"><div class="tag">{"Основное предложение" if main else sub}</div><h3>{name}</h3><p>{who}</p><ul>{li}</ul><a class="btn {"go" if main else "ghost"}" href="/kontakty#zayavka">Обсудить {name}</a></div>'
    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("tarify","Тарифы")])}
<h1>Три уровня работ</h1><p class="lead">От фундамента в поиске до маркетинга и продаж с искусственным интеллектом. PR-публикации и выход на зарубежные рынки подключаем к любому тарифу по желанию. Стоимость рассчитываем после диагностики.</p></div></section>
<section><div class="wrap"><div class="plans">
{plan("fundament","Фундамент","Поисковый фундамент","Для компаний, которым нужно выстроить устойчивое присутствие в поиске.",["Аудит сайта и поисковой видимости","Структура сайта под спрос","Техническая оптимизация","Первичная проверка видимости в нейросетях","План развития"])}
{plan("rost","Рост","Поиск, реклама и заявки","Для компаний, которым нужен постоянный поток заказчиков.",["Продвижение в Яндексе и Google","Видимость в ответах нейросетей","Настройка рекламы и лидогенерация","Сквозная аналитика","Анализ конкурентов","Продвижение по регионам и за рубежом","Ежемесячная работа над результатом"],True)}
{plan("transformaciya","Трансформация","Маркетинг и продажи с ИИ","Для предприятий, которые перестраивают маркетинг и продажи с помощью искусственного интеллекта.",["Всё из тарифа «Рост»","ИИ-агенты для маркетинга","Автоматическая обработка заявок","Помощники менеджеров по продажам","Интеграция с CRM и учётными системами","Отчётность для руководства"])}
</div></div></section>
<section class="sheet tight"><div class="wrap"><div class="g2"><div><h2>Из чего складывается стоимость</h2></div><div><ul class="ticks"><li>Количество товарных направлений и позиций каталога</li><li>Число регионов и рынков</li><li>Набор каналов: поиск, нейросети, реклама</li><li>Состояние сайта и доступ к доработкам</li><li>Глубина интеграций с CRM и аналитикой</li></ul></div></div></div></section>
{faq_html(faq)}{cta()}'''
    page('tarify', 'Тарифы: Фундамент, Рост, Трансформация | ' + SITE['name'],
         'Уровни работ по продвижению промышленных компаний: поисковый фундамент, поиск и реклама с лидогенерацией, маркетинг и продажи с ИИ. Стоимость после диагностики.',
         body, active='tarify', schema=[crumbs_ld([('', 'Главная'), ('tarify', 'Тарифы')]), faq_ld(faq)], sheet='Тарифы')

# ---------------------------------------------------------------- other pages
def others():
    # cases — honest placeholder until real, approved cases exist (noindex)
    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("keisy","Кейсы")])}
<h1>Кейсы</h1><p class="lead">Мы публикуем кейсы только с согласия клиентов и только с измеренными данными: что было, что сделали, что изменилось и за какой срок.</p></div></section>
<section class="sheet"><div class="wrap"><div class="g2"><div><h2>Формат кейса</h2><ul class="ticks"><li>Исходная ситуация и цель бизнеса</li><li>Данные на старте с указанием источника</li><li>Что сделали и в каком порядке</li><li>Результат: измерения отдельно от оценок</li><li>Что не сработало и какие выводы сделали</li></ul></div>
<div><h2>С какими задачами приходят</h2><ul class="ticks"><li>Сайт виден только по бренду, продукция не находится</li><li>Нужно показать отечественный аналог вместо уходящего импорта</li><li>Реклама приносит заявки, но не сделки</li><li>Выход в новые регионы без понимания спроса</li><li>Нейросети называют конкурентов, а не вас</li></ul></div></div>
<p style="margin-top:28px">Первые кейсы готовятся к публикации. Пока можно посмотреть, как выглядит диагностика, в <a href="/scanner">сканере видимости</a>.</p></div></section>{cta()}'''
    page('keisy', 'Кейсы продвижения промышленных компаний | ' + SITE['name'],
         'Кейсы по SEO, GEO и рекламе для производителей: формат, данные и результаты. Публикуем только с согласия клиентов.', body, active='', noindex=True,
         schema=[crumbs_ld([('', 'Главная'), ('keisy', 'Кейсы')])], sheet='Кейсы')

    principles = [('Сначала данные, потом бюджет', 'Решения о каналах и бюджете принимаются после замеров спроса и видимости.'),
                  ('Измерения отдельно от оценок', 'В отчётах всегда видно, что получено из ваших систем, что оценено сервисами, а что является гипотезой.'),
                  ('Система, а не набор услуг', 'Поиск, нейросети, реклама и продажи описаны одной моделью данных.'),
                  ('Никаких шаблонных страниц', 'Мы не генерируем сотни одинаковых региональных страниц и не используем серые методы.'),
                  ('Независимость от поставщиков', 'Коннекторы к данным и моделям заменяемы: инфраструктура не зависит от одного сервиса.'),
                  ('Честные прогнозы', 'Мы не обещаем гарантированного роста продаж по экспресс-проверке.')]
    pr = ''.join(f'<div class="svc"><h3>{a}</h3><p>{b}</p></div>' for a, b in principles)
    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("metodologiya","Методология")])}
<h1>Методология: как видимость превращается в заявки</h1><p class="lead">Мы описываем рынок клиента как связанную модель — от продукции и задач покупателя до каналов и сделок — и управляем ростом по всей цепочке.</p></div></section>
<section class="dark"><div class="wrap"><div class="sec-head"><h2>Единая модель поисковой аналитики</h2><p>Каждый запрос, промпт, страница, кампания и заявка привязаны к продукции, отрасли, покупателю и региону. Поэтому видно, какие связи приносят деньги.</p></div>
<ol class="chain"><li>Компания</li><li>Продукция</li><li>Технология</li><li>Задача клиента</li><li>Отрасль</li><li>Покупатель</li><li>Намерение</li><li>Регион</li><li>Канал</li><li>Заявка</li></ol></div></section>
<section><div class="wrap"><div class="sec-head"><h2>Воронка</h2><p>Показываем ценность до разговора о продаже.</p></div>
<ol class="steps"><li><h3>Трафик</h3><p>Поиск, нейросети, реклама, отраслевые площадки.</p></li><li><h3>Сканер</h3><p>Карта спроса по продукции клиента.</p></li><li><h3>Данные</h3><p>Замеры видимости, спроса и сайта.</p></li><li><h3>AI-анализ</h3><p>Ситуация, конкуренты, потенциал.</p></li><li><h3>Мини-консалтинг</h3><p>Приоритеты и план.</p></li><li><h3>КП</h3><p>Состав работ и бюджет.</p></li></ol></div></section>
<section class="sheet"><div class="wrap"><div class="sec-head"><h2>Принципы</h2><p></p></div><div class="g3">{pr}</div></div></section>
<section><div class="wrap"><div class="sec-head"><h2>Технологическая база</h2><p>Работаем с российской инфраструктурой и подключаем международные источники, где они доступны.</p></div>
<div class="prose"><table><thead><tr><th>Задача</th><th>Инструменты и источники</th></tr></thead><tbody>
<tr><td>SEO</td><td>Яндекс Вебмастер, Google Search Console, Ahrefs</td></tr><tr><td>Поисковый спрос</td><td>Яндекс Wordstat и доступные API</td></tr>
<tr><td>Аналитика</td><td>Яндекс Метрика, сквозная аналитика</td></tr><tr><td>Реклама</td><td>Яндекс Директ, VK Реклама</td></tr>
<tr><td>GEO</td><td>Доступные интерфейсы нейросетей и AI-поиска</td></tr><tr><td>Контент</td><td>LLM, CMS, база знаний по продукции</td></tr>
<tr><td>CRM</td><td>Интеграция с CRM клиента</td></tr><tr><td>Отчётность</td><td>Собственная панель аналитики</td></tr></tbody></table></div></div></section>{cta()}'''
    page('metodologiya', 'Методология продвижения промышленных компаний | ' + SITE['name'],
         'Как мы связываем продукцию, спрос, нейросети, рекламу и продажи в одну модель поисковой аналитики. Принципы, воронка и технологическая база.',
         body, active='metodologiya', schema=[crumbs_ld([('', 'Главная'), ('metodologiya', 'Методология')])], sheet='Методология')

    regs = ''.join(f'<li>{n}</li>' for _, n in REGIONS)
    faq = [('Делаете ли страницы под каждый город?', 'Только если за ними стоят реальные условия: склад, сервис, сроки, представительство. Сотни одинаковых страниц с заменой города не помогают ни покупателям, ни поисковым системам.'),
           ('Работаете с экспортом в СНГ?', 'Да, анализируем спрос в Казахстане и Беларуси и помогаем выстроить присутствие на этих рынках.')]
    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("geografiya","География")])}
<h1>Географическое продвижение: спрос по регионам и рынкам</h1><p class="lead">Промышленный спрос неравномерен: он собирается вокруг производственных кластеров, крупных строек и центров добычи. Мы находим регионы, где вашу продукцию ищут, и усиливаем присутствие там.</p></div></section>
<section class="sheet"><div class="wrap"><div class="g2"><div><h2>Что анализируем</h2><ul class="ticks"><li>Спрос по странам и регионам</li><li>Возможности на уровне городов, где есть данные</li><li>Спрос на продукцию по географии</li><li>Региональных конкурентов</li><li>Коммерческое намерение</li><li>Промышленные кластеры</li><li>Пробелы в контенте по регионам</li></ul></div>
<div><h2>Рынки</h2><ul class="ticks">{regs}</ul></div></div></div></section>
{faq_html(faq)}{cta()}'''
    page('geografiya', 'Региональное продвижение промышленных компаний | ' + SITE['name'],
         'Анализ спроса по регионам России и СНГ, промышленные кластеры, региональные конкуренты и присутствие без шаблонных дублей страниц.',
         body, active='', schema=[crumbs_ld([('', 'Главная'), ('geografiya', 'География')]), faq_ld(faq)], sheet='География')

    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("o-kompanii","О компании")])}
<h1>Партнёр по росту промышленных компаний в поиске и AI</h1><p class="lead">{SITE["name"]} — не классическое SEO-агентство, не рекламное агентство и не AI-консалтинг. Мы делаем промышленные компании заметными в поисковых системах, нейросетях и платных каналах и превращаем эту видимость в коммерческие возможности.</p></div></section>
<section class="sheet"><div class="wrap"><div class="g2"><div><h2>Для кого мы работаем</h2><ul class="ticks"><li>Производители промышленного оборудования и комплектующих</li><li>Машиностроение и металлообработка</li><li>Электротехника, металлургия, химия</li><li>Строительные материалы и автоматизация</li><li>B2B-технологические компании и дистрибьюторы</li></ul></div>
<div><h2>С кем говорим</h2><ul class="ticks"><li>Собственники и генеральные директора</li><li>Коммерческие директора</li><li>Директора по маркетингу и продажам</li><li>Руководители развития бизнеса</li></ul></div></div></div></section>
<section><div class="wrap"><div class="sec-head"><h2>Команда</h2><p>Специалисты по поисковому продвижению, performance-маркетингу, аналитике и внедрению AI с опытом работы с крупными промышленными и B2B-проектами. Подробные профили команды скоро появятся на этой странице.</p></div></div></section>{cta()}'''
    page('o-kompanii', 'О компании | ' + SITE['name'],
         f'{SITE["name"]} — партнёр промышленных компаний по росту в поиске, нейросетях и рекламе. Для кого работаем и как.',
         body, active='', schema=[crumbs_ld([('', 'Главная'), ('o-kompanii', 'О компании')])], sheet='О компании')

    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("kontakty","Контакты")])}
<h1>Обсудим вашу задачу</h1><p class="lead">Расскажите о продукции и рынках. Мы посмотрим на текущую видимость и предложим, с чего начать. Ответ — в течение рабочего дня.</p></div></section>
<section class="sheet" id="zayavka"><div class="wrap"><div class="scan"><div><h2>Связаться напрямую</h2><p>Почта: <a href="mailto:{SITE["email"]}">{SITE["email"]}</a></p><p class="muted">Хотите сначала увидеть данные? Откройте <a href="/scanner">сканер видимости</a> — он подготовит карту спроса по вашей продукции.</p></div>
{lead_form('contacts', True)}</div></div></section>'''
    page('kontakty', 'Контакты и заявка на консультацию | ' + SITE['name'],
         'Запросите стратегию продвижения и коммерческое предложение для промышленной компании: SEO, GEO, реклама и AI.', body, active='kontakty',
         schema=[crumbs_ld([('', 'Главная'), ('kontakty', 'Контакты')]), {"@context": "https://schema.org", "@type": "ContactPage", "name": "Контакты " + SITE['name'], "url": U('kontakty')}], sheet='Контакты')

    # blog
    items = ''.join(f'<a class="svc" href="/{a["slug"]}"><h3>{E(a["title"])}</h3><p>{E(a["descr"])}</p><span class="more">Читать</span></a>' for a in ARTICLES)
    body = f'''<section class="page-hero"><div class="wrap">{crumbs([("blog","Блог")])}
<h1>Блог о промышленном поиске, GEO и performance</h1><p class="lead">Разбираем, как промышленные покупатели ищут поставщиков, как работает видимость в нейросетях и как считать результат маркетинга.</p></div></section>
<section><div class="wrap"><div class="g3">{items}</div></div></section>{cta()}'''
    page('blog', 'Блог: SEO, GEO и маркетинг для промышленности | ' + SITE['name'],
         'Статьи о продвижении промышленных компаний: GEO и нейросети, поисковый спрос, реклама и аналитика для B2B.', body, active='blog',
         schema=[crumbs_ld([('', 'Главная'), ('blog', 'Блог')])], sheet='Блог')
    for a in ARTICLES:
        rel = ''.join(f'<a class="svc" href="/{o["slug"]}"><h3>{E(o["title"])}</h3></a>' for o in ARTICLES if o is not a)
        body = f'''<section class="page-hero"><div class="wrap">{crumbs([("blog","Блог"),(a["slug"],a["title"])])}
<h1>{E(a["title"])}</h1><p class="lead">{E(a["descr"])}</p></div></section>
<section><div class="wrap"><article class="prose"><p class="meta">Редакция {SITE["name"]} · {a["date"][8:10]}.{a["date"][5:7]}.{a["date"][:4]}</p>{a["body"]}</article></div></section>
<section class="sheet"><div class="wrap"><div class="sec-head"><h2>Читать дальше</h2><p></p></div><div class="g2">{rel}</div></div></section>{cta()}'''
        art = {"@context": "https://schema.org", "@type": "Article", "headline": a['title'], "description": a['descr'], "datePublished": a['date'], "inLanguage": "ru-RU",
               "author": {"@type": "Organization", "name": SITE['name']}, "publisher": {"@type": "Organization", "name": SITE['name'], "url": SITE['url']}, "mainEntityOfPage": U(a['slug'])}
        page(a['slug'], a['title'] + ' | ' + SITE['name'], a['descr'], body, active='blog',
             schema=[crumbs_ld([('', 'Главная'), ('blog', 'Блог'), (a['slug'], a['title'])]), art], sheet='Статья')

    # legal (templates — operator details must be filled in; noindex)
    op = '[Наименование оператора: ИП/ООО, ИНН, ОГРН, адрес — заполнить]'
    pol = f'''<h2>1. Общие положения</h2><p>Настоящая политика определяет порядок обработки персональных данных пользователей сайта {SITE["url"]} в соответствии с Федеральным законом от 27.07.2006 № 152-ФЗ «О персональных данных». Оператор: {op}.</p>
<h2>2. Какие данные обрабатываются</h2><p>Имя, должность, наименование компании, адрес электронной почты, номер телефона, сведения о продукции и задачах бизнеса, которые пользователь указывает в формах, а также технические данные (cookie, IP-адрес, сведения о браузере) для работы сайта и сервисов аналитики.</p>
<h2>3. Цели обработки</h2><ul><li>ответ на заявку и подготовка коммерческого предложения;</li><li>подготовка отчёта сканера видимости по запросу пользователя;</li><li>улучшение работы сайта и аналитика посещаемости.</li></ul>
<h2>4. Правовые основания</h2><p>Согласие субъекта персональных данных, а также заключение и исполнение договора, стороной которого является субъект.</p>
<h2>5. Сроки и порядок</h2><p>Данные хранятся до достижения целей обработки или до отзыва согласия. Оператор принимает правовые, организационные и технические меры защиты данных. Данные не передаются третьим лицам, кроме случаев, предусмотренных законом, и сервисов, необходимых для работы сайта.</p>
<h2>6. Права пользователя</h2><p>Пользователь вправе получить сведения об обработке своих данных, потребовать их уточнения, блокирования или уничтожения и отозвать согласие, направив запрос на {SITE["email"]}.</p>'''
    agr = f'''<p>Заполняя форму на сайте {SITE["url"]}, я свободно, своей волей и в своём интересе даю согласие оператору — {op} — на обработку моих персональных данных: имени, должности, наименования компании, адреса электронной почты, номера телефона и иных сведений, указанных в форме.</p>
<p>Цели обработки: ответ на мою заявку, подготовка отчёта и коммерческого предложения, связь со мной по указанным контактам.</p>
<p>Действия с данными: сбор, запись, систематизация, накопление, хранение, уточнение, использование, удаление, уничтожение — с использованием средств автоматизации и без них.</p>
<p>Согласие действует до достижения целей обработки или до его отзыва. Отозвать согласие можно, направив письмо на {SITE["email"]}.</p>'''
    for slug, t, txt in [('politika', 'Политика обработки персональных данных', pol), ('soglasie', 'Согласие на обработку персональных данных', agr)]:
        body = f'''<section class="page-hero"><div class="wrap">{crumbs([(slug,t)])}<h1>{t}</h1></div></section>
<section><div class="wrap"><div class="prose">{txt}</div></div></section>'''
        page(slug, t + ' | ' + SITE['name'], t + ' на сайте ' + SITE['name'] + '.', body, noindex=True, sheet=t.split(' ')[0])

    body = '''<section class="page-hero"><div class="wrap"><h1>Такой страницы нет</h1><p class="lead">Возможно, адрес изменился. Начните с главной, раздела услуг или сканера видимости.</p>
<div class="actions"><a class="btn go" href="/scanner">Открыть сканер</a><a class="btn ghost" href="/">На главную</a></div></div></section>'''
    page('not-found', 'Страница не найдена | ' + SITE['name'], 'Страница не найдена.', body, noindex=True, sheet='404')

# ---------------------------------------------------------------- render
def render():
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copy(ROOT / 'src/pl.css', OUT / 'pl.css'); shutil.copy(ROOT / 'src/pl.js', OUT / 'pl.js')
    n = len(PAGES); payload = []
    for k, p in enumerate(PAGES, 1):
        frag = '<div class="pl">' + header(p['active']) + p['body'] + footer(p['sheet']).replace('{SHEET}', f'{k} / {n}') + '</div>'
        ld = ''.join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in p['schema'])
        payload.append({'slug': p['slug'], 'title': p['title'], 'descr': p['descr'], 'noindex': p['noindex'], 'html': frag + ld})
        # local preview: root-relative links rewritten to files
        prev = re.sub(r'href="/([a-z0-9\-]*)([?#][^"]*)?"', lambda m: f'href="{(m.group(1) or "index")}.html{m.group(2) or ""}"', frag)
        (OUT / f'{p["slug"] or "index"}.html').write_text(f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(p["title"])}</title><meta name="description" content="{E(p["descr"])}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Onest:wght@400;500;600&family=Unbounded:wght@500;600&display=swap">
<link rel="stylesheet" href="pl.css"><style>body{{margin:0}}</style><script src="pl.js" defer></script>{ld}</head><body>{prev}</body></html>''')
    (OUT / 'pages.json').write_text(json.dumps(payload, ensure_ascii=False))
    idx = [p for p in payload if not p['noindex']]
    print(f'{n} pages, {len(idx)} indexable, max html {max(len(p["html"]) for p in payload)} chars')

if __name__ == '__main__':
    home(); services(); industries(); scanner(); tariffs(); others(); render()
