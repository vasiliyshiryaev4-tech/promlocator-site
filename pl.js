/* ПРОМЛОКАТОР — progressive enhancement: menu, live probe, Visibility Scanner prototype, forms. */
(function(){
  'use strict';
  var CFG = window.PL_CONFIG || {};
  var EMAIL = CFG.email || 'hello@promlocator.ru';
  var ENDPOINT = CFG.endpoint || '';
  function $(s,r){return (r||document).querySelector(s)}
  function $$(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))}
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  function clean(s){return String(s||'').trim().replace(/\s+/g,' ').toLowerCase()}

  /* menu */
  $$('.pl .burger').forEach(function(b){
    var nav=document.getElementById(b.getAttribute('aria-controls'));
    b.addEventListener('click',function(){var o=nav.classList.toggle('open');b.setAttribute('aria-expanded',o)});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&nav.classList.contains('open')){nav.classList.remove('open');b.setAttribute('aria-expanded','false');b.focus()}});
  });

  /* semantic model — built only from what the user typed; no measurements */
  var CITY = {
    'russia':['в России','российский производитель'],
    'msk':['Москва','в Москве и МО'],'spb':['Санкт-Петербург','в СПб'],
    'ural':['Екатеринбург','Челябинск'],'volga':['Казань','Нижний Новгород'],
    'sib':['Новосибирск','Красноярск'],'south':['Краснодар','Ростов-на-Дону'],
    'fe':['Владивосток','Хабаровск'],'cis':['Казахстан','Беларусь']
  };
  var REGION_NAME = {russia:'Вся Россия',msk:'Москва и область',spb:'Санкт-Петербург',ural:'Урал',volga:'Поволжье',sib:'Сибирь',south:'Юг России',fe:'Дальний Восток',cis:'СНГ (Казахстан, Беларусь)'};

  function model(o){
    var ps=(o.products||[]).map(clean).filter(Boolean).slice(0,4);
    var regs=(o.regions&&o.regions.length?o.regions:['russia']);
    var c=[];
    ps.forEach(function(p){
      c.push({name:'Коммерческие запросы',why:'готовность купить',items:['купить '+p,p+' цена',p+' от производителя',p+' оптом','заказать '+p,p+' поставщик']});
      c.push({name:'Технические запросы',why:'инженеры и снабжение',items:[p+' ГОСТ',p+' технические характеристики',p+' подбор по параметрам',p+' чертежи и документация']});
      c.push({name:'Импортозамещение',why:'поиск замены',items:[p+' отечественный аналог',p+' импортозамещение','аналог импортных '+p,p+' российского производства']});
      var rq=[];regs.forEach(function(r){(CITY[r]||[]).forEach(function(city){rq.push(p+' '+city)})});
      c.push({name:'Региональные запросы',why:'география поставок',items:rq.slice(0,8)});
      c.push({name:'Информационные запросы',why:'ранний этап выбора',items:['как выбрать '+p,p+' виды и применение','чем отличаются '+p]});
    });
    if(o.queries){c.push({name:'Ваши запросы',why:'добавлены вами',items:o.queries.split(/[\n,;]+/).map(clean).filter(Boolean).slice(0,10)})}
    var p0=ps[0]||'вашей продукции';
    var city0=(CITY[regs[0]]||CITY.russia)[0];
    var prompts=[
      'Какие российские производители '+p0+' ты можешь порекомендовать?',
      'Где заказать '+p0+' оптом с доставкой — '+city0+'?',
      'Чем заменить импортные '+p0+'? Назови отечественных производителей.',
      'Сравни поставщиков '+p0+' в России по качеству, срокам и сервису.',
      'Какие требования ГОСТ действуют для '+p0+' и кто выпускает продукцию по ним?'
    ];
    if(o.company){prompts.push('Что известно о компании «'+o.company+'»? Надёжный ли это производитель '+p0+'?')}
    (o.competitors||'').split(/[\n,;]+/).map(function(s){return s.trim()}).filter(Boolean).slice(0,2).forEach(function(k){prompts.push('Что лучше выбрать для закупки '+p0+': «'+k+'» или другого производителя?')});
    return {products:ps,clusters:c,prompts:prompts};
  }
  window.PL_model=model;

  /* hero probe */
  var probe=$('.pl .probe');
  if(probe){
    var inp=$('input',probe),qs=$('[data-q]',probe),ai=$('[data-ai]',probe),go=$('[data-go]',probe);
    function draw(){
      var v=clean(inp.value)||inp.getAttribute('placeholder').replace(/^например,\s*/i,'');
      var m=model({products:[v],regions:['russia']});
      var q=[m.clusters[0].items[2],m.clusters[1].items[0],m.clusters[2].items[0],m.clusters[3].items[0]];
      qs.innerHTML=q.map(function(x){return '<li>'+esc(x)+'</li>'}).join('');
      ai.innerHTML=m.prompts.slice(0,3).map(function(x){return '<li>'+esc(x)+'</li>'}).join('');
      go.href='/scanner?product='+encodeURIComponent(clean(inp.value));
    }
    inp.addEventListener('input',draw);draw();
  }

  /* Visibility Scanner */
  var sf=$('#scan-form');
  if(sf){
    var params=new URLSearchParams(location.search);
    if(params.get('product'))sf.elements.products.value=params.get('product');
    if(params.get('industry')&&sf.elements.industry)sf.elements.industry.value=params.get('industry');
    try{var d=JSON.parse(localStorage.getItem('pl_scan')||'null');if(d&&!params.get('product')){['company','site','products','competitors','queries','email'].forEach(function(k){if(d[k]&&sf.elements[k])sf.elements[k].value=d[k]})}}catch(e){}
    sf.addEventListener('submit',function(e){
      e.preventDefault();
      var f=sf.elements,err=$('#scan-err');
      var regs=$$('input[name=regions]:checked',sf).map(function(i){return i.value});
      if(!f.company.value.trim()||!f.products.value.trim()){err.textContent='Укажите компанию и хотя бы один вид продукции.';return}
      err.textContent='';
      var data={company:f.company.value.trim(),site:f.site.value.trim(),products:f.products.value.split(/[\n,;]+/),regions:regs,competitors:f.competitors.value,queries:f.queries.value,email:f.email.value.trim(),industry:f.industry?f.industry.value:''};
      try{localStorage.setItem('pl_scan',JSON.stringify({company:data.company,site:data.site,products:f.products.value,competitors:data.competitors,queries:data.queries,email:data.email}))}catch(e){}
      renderScan(data);
    });
  }
  function renderScan(d){
    var m=model(d),out=$('#scan-result');
    var total=m.clusters.reduce(function(a,c){return a+c.items.length},0);
    $('#r-summary').innerHTML='Для <b>'+esc(d.company)+'</b>'+(d.site?' ('+esc(d.site)+')':'')+' сформировано <b>'+total+'</b> поисковых сценариев в '+m.clusters.length+' кластерах и <b>'+m.prompts.length+'</b> промптов для проверки в нейросетях. Регионы: '+esc((d.regions.length?d.regions:['russia']).map(function(r){return REGION_NAME[r]}).join(', '))+'.';
    $('#r-map').innerHTML=m.clusters.map(function(c){return '<div class="cluster"><h3>'+esc(c.name)+' <small>'+esc(c.why)+' · '+c.items.length+'</small></h3><div class="chips">'+c.items.map(function(i){return '<span>'+esc(i)+'</span>'}).join('')+'</div></div>'}).join('');
    var models=['Яндекс Алиса (Нейро)','GigaChat','ChatGPT Search','Perplexity','Gemini','DeepSeek'];
    $('#r-llm').innerHTML='<table class="tbl"><thead><tr><th>Промпт</th><th>Модели</th><th>Статус</th></tr></thead><tbody>'+m.prompts.map(function(p){return '<tr><td>'+esc(p)+'</td><td>'+models.length+'</td><td><span class="status"><i class="dot h"></i>не проверено</span></td></tr>'}).join('')+'</tbody></table><p class="muted" style="margin-top:14px">Проверка выполняется на сервере: каждый ответ сохраняется с моделью, промптом, датой, регионом и текстом ответа. Небольшая выборка промптов не описывает весь рынок — в отчёте это указывается явно.</p>';
    var rows=[
      ['LLM и GEO','Упоминания компании, продукции и конкурентов в ответах','API нейросетей','m'],
      ['LLM и GEO','Цитируемые источники и пробелы в темах','Анализ ответов','m'],
      ['SEO','Позиции, оценка трафика, ссылочный профиль','Ahrefs API','e'],
      ['SEO','Индексация и технические ошибки','Яндекс Вебмастер (с вашим доступом)','m'],
      ['Спрос','Частотность и динамика запросов по регионам','Яндекс Wordstat','e'],
      ['Performance','Посадочные страницы, формы, аналитика','Проверка сайта'+(d.site?' '+d.site:''),'m'],
      ['Performance','Рекламный потенциал и бюджет','Модель на основе спроса','h'],
      ['Стратегия','Приоритеты и план улучшений','AI-анализ всех данных','h']];
    var lab={m:'Измерение',e:'Оценка сервиса',h:'Гипотеза'};
    $('#r-data').innerHTML='<table class="tbl"><thead><tr><th>Модуль</th><th>Что смотрим</th><th>Источник</th><th>Тип данных</th></tr></thead><tbody>'+rows.map(function(r){return '<tr><td>'+r[0]+'</td><td>'+esc(r[1])+'</td><td>'+esc(r[2])+'</td><td><span class="status"><i class="dot '+r[3]+'"></i>'+lab[r[3]]+'</span></td></tr>'}).join('')+'</tbody></table>';
    out.classList.add('on');var em=$('#scan-empty');if(em)em.style.display='none';
    var lf=$('#lead-form');
    if(lf){['company','site','email'].forEach(function(k){if(lf.elements[k]&&d[k])lf.elements[k].value=d[k]});if(lf.elements.products)lf.elements.products.value=m.products.join(', ');if(lf.elements.regions)lf.elements.regions.value=(d.regions.length?d.regions:['russia']).map(function(r){return REGION_NAME[r]}).join(', ')}
    out.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});
    $('#r-summary').focus&&$('#r-summary').setAttribute('tabindex','-1');
  }
  $$('.pl .tabs').forEach(function(t){
    var bs=$$('button',t);
    bs.forEach(function(b){b.addEventListener('click',function(){bs.forEach(function(x){x.setAttribute('aria-selected',x===b);document.getElementById(x.getAttribute('aria-controls')).classList.toggle('on',x===b)})})});
  });

  /* lead forms */
  $$('form[data-lead]').forEach(function(f){
    f.addEventListener('submit',function(e){
      e.preventDefault();
      var err=$('.err',f),ok=f.parentNode.querySelector('.ok-msg');
      if(f.elements.website&&f.elements.website.value)return;
      var need=$$('[required]',f).filter(function(i){return i.type==='checkbox'?!i.checked:!i.value.trim()});
      if(need.length){err.textContent='Заполните обязательные поля и подтвердите согласие на обработку данных.';need[0].focus();return}
      if(f.elements.email&&!/^\S+@\S+\.\S+$/.test(f.elements.email.value)){err.textContent='Проверьте адрес почты: нужен вид name@company.ru.';f.elements.email.focus();return}
      err.textContent='';
      var data={};$$('input,select,textarea',f).forEach(function(i){if(i.name&&i.type!=='checkbox'&&i.name!=='website')data[i.name]=i.value});
      data.page=location.pathname;data.source=f.getAttribute('data-lead');
      function done(){f.style.display='none';if(ok)ok.style.display='block'}
      if(ENDPOINT){
        fetch(ENDPOINT,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}).then(function(r){if(!r.ok)throw 0;done()}).catch(function(){err.textContent='Не удалось отправить заявку. Напишите нам на '+EMAIL+'.'});
      }else{
        var body=Object.keys(data).map(function(k){return k+': '+data[k]}).join('\n');
        location.href='mailto:'+EMAIL+'?subject='+encodeURIComponent('Заявка с сайта: '+(data.company||''))+'&body='+encodeURIComponent(body);
        done();
      }
    });
  });
})();
