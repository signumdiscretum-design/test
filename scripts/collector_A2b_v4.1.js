javascript:(function(){
  const items=document.querySelectorAll('[data-marker="item"]');
  if(!items.length){alert('Объявления не найдены. Откройте страницу выдачи Авито.');return;}
  const N=s=>(s||'').replace(/\u00A0/g,' ').replace(/\s+/g,' ').trim();
  const T=(el,sel)=>{const n=el.querySelector(sel);return n?N(n.textContent):'';};
  const esc=s=>String(s==null?'':s).replace(/"/g,'""');
  const page=location.href.split('?')[0],
        query=N(new URLSearchParams(location.search).get('q')||''),
        now=new Date().toISOString();
  const rows=[];
  items.forEach(item=>{
    const id=item.getAttribute('data-item-id')||'';
    const title=T(item,'[data-marker="item-title"]')||T(item,'[itemprop="name"]');
    if(!title)return;
    let desc=T(item,'[class*="bottomBlock"] p');
    if(!desc){let best='';item.querySelectorAll('p').forEach(p=>{const t=N(p.textContent);if(t.length>best.length)best=t;});desc=best;}
    const pm=item.querySelector('[itemprop="price"]');
    const priceText=T(item,'[data-marker="item-price-value"]')||T(item,'[data-marker="item-price"]');
    const negotiable=/договорн/i.test(priceText);
    const price=negotiable?null:(pm?Number(pm.getAttribute('content'))||null:null);
    const um=priceText.match(/за\s*(погонный\s*метр|метр|ед\.?|час|сутки|услугу|точку|шт)|м²|м2/i);
    const price_unit=um?(/метр/i.test(um[0])?'метр':/м2|м²/i.test(um[0])?'м2':/ед/i.test(um[0])?'ед':/час/i.test(um[0])?'час':/сутки/i.test(um[0])?'сутки':/шт/i.test(um[0])?'шт':'услуга'):'услуга';
    const pl=[];let more=0;const hiddenRaw=[];
    const block=item.querySelector('[data-marker="price-lists-block"]');
    if(block){
      block.querySelectorAll('div[class*="value-"]').forEach(v=>{
        const t=T(v,'div[class*="title-"]'),pr=T(v,'div[class*="price-"]');
        if(t&&pr)pl.push({name:t,price:pr});
        else{const m=N(v.textContent).match(/Ещё\s+(\d+)\s+услуг/);if(m)more=+m[1];}
      });
      block.querySelectorAll('span[class*="hidden"]').forEach(s=>{const t=N(s.textContent);if(t)hiddenRaw.push(t);});
    }
    const shown=new Set(pl.map(x=>x.name));
    const hidden=[...new Set(hiddenRaw)].filter(x=>!shown.has(x));
    const a=item.querySelector('a[data-marker="item-title"]');
    const url=a?location.origin+a.getAttribute('href').split('?')[0]:'';
    const locEl=item.querySelector('[data-marker="item-location"]');
    const loc=locEl?N(locEl.textContent):'';
    let area='',travel='',scope='';
    if(locEl){
      locEl.querySelectorAll('p > span').forEach(s=>{
        const c=s.className||'';
        if(/icons/.test(c))return;
        if(/additionalInfo/.test(c)){scope=N(s.textContent);return;}
        if(!area){const t=N(s.textContent);if(t&&!/мин\./.test(t))area=t;}
      });
      const m=loc.match(/(до\s*\d+|\d+[–-]\d+|от\s*\d+)\s*мин/);if(m)travel=m[0];
    }
    const raw=N(item.textContent);
    const promo=/продвинут/i.test(raw);
    const avail=[...new Set(Array.from(item.querySelectorAll('[data-marker^="iva-item/"]')).map(e=>N(e.textContent)).filter(Boolean))].join('|');
    const rating=T(item,'[data-marker="seller-info/score"]')||T(item,'[data-marker="seller-rating/score"]');
    const revText=T(item,'[data-marker="seller-info/summary"]');
    const reviews=revText?revText.replace(/[^\d]/g,''):'';
    const stype=T(item,'[data-marker="item-services-seller-type"]');
    const badges=[...new Set(Array.from(item.querySelectorAll('[data-marker^="badge-title-"]')).map(e=>N(e.textContent)).filter(Boolean))];
    let seller='',seller_url='';
    const logo=item.querySelector('[data-marker="item-user-logo"]');
    const brandA=logo?logo.closest('a'):item.querySelector('[class*="sellerInfo"] a[href*="/brands/"]');
    if(brandA){seller_url=location.origin+brandA.getAttribute('href').split('?')[0];const p=brandA.querySelector('p');if(p)seller=N(p.textContent);}
    if(!seller){
      const si=item.querySelector('[class*="sellerInfo"]');
      if(si){const cl=si.cloneNode(true);
        cl.querySelectorAll('[data-marker="seller-rating"],[data-marker="seller-info/score"],[data-marker="seller-info/summary"],[data-marker="item-services-seller-type"],[class*="seller-badgebar"],[data-marker="item-user-logo"]').forEach(n=>n.remove());
        seller=N(cl.textContent).replace(/Нет завершённых объявлений/g,'').replace(/^[·\s]+|[·\s]+$/g,'');}
    }
    if(!seller)seller=T(item,'[data-marker="item-link"]');
    const morePhotos=(raw.match(/Ещё\s*(\d+)\s*фото/)||[])[1]||'';
    const photosVisible=item.querySelectorAll('li[data-marker^="slider-image"]').length;
    const viewed=/^Просмотрено/.test(raw);
    const similar=(raw.match(/Ещё\s*(\d+)\s*похож/)||[])[1]||0;
    rows.push({id,title,description:desc,price,priceText,price_unit,price_negotiable:negotiable,price_list:pl,price_list_more:more,hidden_services:hidden,url,location:{full:loc,area,travel_time:travel,scope},promo,availability:avail,rating,reviews,seller:{name:seller,type:stype,badges,url:seller_url},photos_more:morePhotos,photos_visible:photosVisible,viewed,similar_ads:+similar,page_url:page,query,collected_at:now,raw});
  });
  const cols=['ID','Название','Описание','Цена','ЦенаТекст','ЕдЦены','Договорная','Услуга1','Цена1','Услуга2','Цена2','ЕщёУслуг','СкрытыеУслуги','Ссылка','Адрес','Метро/Район','ВремяВыезда','Промо','Доступность','Рейтинг','Отзывы','Продавец','ТипПродавца','Бейджи','ПродавецURL','ЕщёФото','ФотоВидно','Просмотрено','Похожие','Страница','Собрано','СыройТекст','Запрос'];
  let csv='\uFEFF'+cols.join(';')+'\n';
  rows.forEach(r=>{const p1=r.price_list[0]||{},p2=r.price_list[1]||{};
    const vals=[r.id,r.title,r.description,r.price==null?'':r.price,r.priceText,r.price_unit,r.price_negotiable?'да':'',p1.name||'',p1.price||'',p2.name||'',p2.price||'',r.price_list_more,r.hidden_services.join('|'),r.url,r.location.full,r.location.area,r.location.travel_time,r.promo?'продвинуто':'',r.availability,r.rating,r.reviews,r.seller.name,r.seller.type,r.seller.badges.join('|'),r.seller.url,r.photos_more,r.photos_visible,r.viewed?'да':'',r.similar_ads,r.page_url,r.collected_at,r.raw,r.query];
    csv+=vals.map(v=>'"'+esc(v)+'"').join(';')+'\n';});
  const dl=(name,content,type)=>{const b=new Blob([content],{type});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=name;a.click();};
  const d=now.slice(0,10), slug=query?('_'+query.replace(/[^\wа-яё-]+/gi,'_').slice(0,40)):'';
  dl('avito_export_'+d+slug+'.csv',csv,'text/csv;charset=utf-8;');
  dl('avito_export_'+d+slug+'.json',JSON.stringify({meta:{page_url:page,query,collected_at:now,count:rows.length,method:'A2b_v4.1'},cards:rows},null,1),'application/json');
  alert('Готово: '+rows.length+' карточек → CSV + JSON (v4.1)'+(query?'\nЗапрос: '+query:'\nЗапрос не найден в адресе'));
})();
