/* The cover is chapter 1. The chapter links also work as ordinary HTML. */
(() => {
  const q=(s,root=document)=>root.querySelector(s),all=(s,root=document)=>Array.from(root.querySelectorAll(s));
  const step=Number(document.body.dataset.no);
  if(!step)return;
  const key='mina.transition.v1.', home=q('.tr-home').href;
  const chapters=Array.from({length:20},(_,i)=>i?new URL('../chapters/02-'+String(i+1).padStart(2,'0')+'.html',home).href:home);
  const indexOf=url=>chapters.indexOf(url.origin+url.pathname)+1;
  const onTrail=document.getElementById(location.hash.slice(1))?.classList.contains('folio-via') || location.hash==='#trail-next'; // Preserve the main bookmark while reading a three-chapter trail.
 if(onTrail){const route=document.getElementById('trail-next');if(route)route.open=true;}
 const store=(k,obj,once=false)=>{if(onTrail && k==='bookmark')return true;
    try{const st=once?sessionStorage:localStorage;
      if(obj==null)st.removeItem(key+k);else st.setItem(key+k,JSON.stringify(obj));return true
    }catch{return false}
  };
  const get=(k,once=false)=>{try{return JSON.parse((once?sessionStorage:localStorage).getItem(key+k))}catch{return null}};
  const pending=get('intent',true);store('intent',null,true);
  const action=pending&&pending.to===location.href&&Date.now()-pending.time<120000?pending:null;
  const intent=(url,a)=>store('intent',{to:url.href,time:Date.now(),...a},true);
  const activePage=()=>location.pathname+location.search+location.hash;
  const hstate=()=>history.state?.tr;
  let visit=action?action.visit:hstate()?.visit,local=null,busy=false,leaving=false,last;
  if(visit&&(!chapters[visit.step-1]||visit.step===step))visit=null;
  const saveState=(push=false,url=activePage())=>{
    try{history[push?'pushState':'replaceState']({...history.state,tr:{visit,local,last}},'',url)}catch{}
  };
  const article=q('article.reading-article'),bar=q('.tr-top'),strip=q('.tr-restore');
  const anchors=()=>all('a,summary,button',article);
  const points=()=>all('h1,h2,h3,h4,p,li,summary,dt,dd,figure,table,fieldset,.tr-switch,.tr-advance',article);
  const groups=all('.tr-switch',article);
  for(const box of groups){
    const panels=all(':scope > [data-view]',box);
    if(!panels.length)continue;
    const buttons=document.createElement('div');buttons.className='tr-controls';
    buttons.setAttribute('role','group');buttons.setAttribute('aria-label',box.dataset.label);
    const opts=panels.map((panel,i)=>{
      const btn=document.createElement('button');btn.type='button';btn.textContent=panel.dataset.view;
      btn.onclick=()=>{panels.forEach((v,j)=>{v.hidden=i!==j;opts[j].setAttribute('aria-pressed',String(i===j))})};
      buttons.append(btn);return btn
    });
    box.prepend(buttons);opts[0].click();
  }
  const poll=q('.tr-poll');
  function answer(){
    if(!poll)return;
    const opts=all('[aria-pressed]',poll);
    function update(){
      const label=n=>opts[get('answer'+n)??-1]?.textContent||'未回答';
      opts.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===get('answer'+step))));
      q('output',poll).textContent='最初の答え　'+label(1)+(step===20?'　／　読後　'+label(20):'');
      q('.tr-clear',poll).hidden=get('answer'+step)==null
    }
    opts.forEach((b,i)=>b.onclick=()=>{if(store('answer'+step,i))update();else q('output',poll).textContent='このブラウザでは、答えを保存できません。'});
    q('.tr-clear',poll).onclick=()=>{store('answer'+step,null);update()};
    update();poll.hidden=false
  }
  function refresh(root){
    for(const a of all('.tr-unit a[data-no]',root)){
      const n=Number(a.dataset.no);
      if(n===step)a.setAttribute('aria-current','page');
      q('em',a)?.remove();
      if(get('read'+n)||n===step){const tag=document.createElement('em');tag.textContent=n===step?'現在の章':'読了';q('b',a).append(tag)}
    }
    const saved=get('bookmark'),resume=q('#tr-resume');
    if(resume){
      resume.hidden=!saved||!chapters[saved.step-1]||saved.step===1&&saved.y<100;
      if(!resume.hidden){resume.href=chapters[saved.step-1]+'#transition-first';resume.textContent='第'+saved.step+'章の続きから →'}
    }
  }
  const picker=q('.tr-top .tr-index');
  const shot=(el=null)=>{
    const top=bar.getBoundingClientRect().bottom+5,ps=points();
    const idx=ps.findIndex(e=>{const r=e.getBoundingClientRect();return r.height>0&&r.bottom>top&&r.top<innerHeight});
    return {step,y:Math.round(scrollY),idx,off:ps[idx]?.getBoundingClientRect().top,
      anchor:el?anchors().indexOf(el):-1,bar:el&&bar.contains(el)?all('.tr-row a').indexOf(el):-1,
      open:all('details',article).map(d=>d.open),selected:groups.map(g=>all('.tr-controls button',g).findIndex(b=>b.getAttribute('aria-pressed')==='true'))}
  };
  const record=pos=>{
    if(!pos||leaving||busy)return;
    last=pos;saveState();
    if(!visit&&!local&&!(step===1&&scrollY<100&&location.hash!=='#transition-first')&&location.hash!=='#transition-chapters')store('bookmark',pos)
  };
  const save=()=>{if(!busy&&!leaving&&!q('dialog[open]'))record(shot())};
  function restore(pos){
    if(!pos||pos.step!==step)return;
    busy=true;
    all('details',article).forEach((el,i)=>{if(pos.open?.[i]!=null)el.open=pos.open[i]});
    groups.forEach((box,i)=>{const b=all('.tr-controls button',box)[pos.selected?.[i]];if(b&&!b.matches('[aria-pressed=true]'))b.click()});
    const move=()=>{
      const node=points()[pos.idx],r=node?.getBoundingClientRect();
      const target=pos.y>10&&r?.height&&Number.isFinite(pos.off)?scrollY+r.top-pos.off:pos.y;
      if(Number.isFinite(target))scrollTo({top:Math.max(0,target),behavior:'instant'})
    };
    const focus=pos.bar>=0?all('.tr-row a')[pos.bar]:anchors()[pos.anchor];
    focus?.focus({preventScroll:true});move();
    requestAnimationFrame(()=>{move();busy=false;record(pos)})
  }
  function showBack(){
    strip.replaceChildren();strip.hidden=!local&&!visit;
    if(strip.hidden)return;
    const pos=local||visit,b=document.createElement('a');
    b.textContent=local?'← 読んでいたところへ':'← 第'+pos.step+'章の続きへ';
    b.className='tr-return';b.href=chapters[pos.step-1]+'#transition-first';
    strip.append(b);
    if(visit&&!local){
      const stay=document.createElement('button');stay.type='button';stay.textContent='ここから読む';
      stay.onclick=()=>{visit=null;showBack();save()};strip.append(stay)
    }
  }
  const toHash=hash=>{
    const t=document.getElementById(hash.slice(1));if(!t)return;
    for(let d=t;d;d=d.parentElement)if(d.matches('details'))d.open=true;
    if(!t.hasAttribute('tabindex'))t.tabIndex=-1;
    t.focus({preventScroll:true});
    const y=scrollY+t.getBoundingClientRect().top-bar.getBoundingClientRect().height-16;
    scrollTo({top:Math.max(0,y),behavior:'instant'})
  };
  function returnHere(){
    const pos=local;local=null;showBack();saveState(false,location.pathname+location.search+'#transition-first');restore(pos)
  }
  const dlg=document.createElement('dialog');dlg.className='tr-dialog';dlg.setAttribute('aria-label','第二特集の目次');
  let toc,where;
  async function openIndex(a){
    where=shot(a);record(where);
    if(!dlg.isConnected)document.body.append(dlg);
    const form=document.createElement('form');form.method='dialog';
    const close=document.createElement('button');close.textContent='閉じる ×';form.append('第'+step+'章 / 全20章',close);
    dlg.replaceChildren(form,'目次を開いています…');dlg.showModal();
    dlg.onclick=e=>{if(e.target===dlg)dlg.close()};
    try{
      toc??=q('#transition-chapters')||await fetch(home).then(async r=>{
        if(!r.ok)throw Error();return new DOMParser().parseFromString(await r.text(),'text/html').querySelector('#transition-chapters')
      });
      if(!dlg.open)return;
      const nav=toc.cloneNode(true);nav.removeAttribute('id');nav.removeAttribute('aria-labelledby');
      all('[id]',nav).forEach(el=>el.removeAttribute('id'));
      if(all('[data-no]',nav).length!==20)throw Error();
      refresh(nav);dlg.lastChild.replaceWith(nav);
      const cur=q('[aria-current]',nav);dlg.scrollTop=Math.max(0,cur.offsetTop-dlg.clientHeight*.42)
    }catch{if(dlg.open){dlg.close();location.assign(a.href)}}
  }
  document.addEventListener('click',e=>{
    const a=e.target.closest('a[href]');
    if(!a||a.target==='_blank'||e.defaultPrevented||e.metaKey||e.ctrlKey||e.altKey||e.shiftKey||e.button!==0)return;
    const u=new URL(a.href);if(u.origin!==location.origin)return;
    if(a.matches('.tr-index')&&window.HTMLDialogElement){e.preventDefault();openIndex(a);return}
    if(a.matches('[data-back],.tr-return')&&local){e.preventDefault();returnHere();return}
    if(a.matches('.tr-return')&&visit){
      intent(u,{restore:visit});leaving=true;return
    }
    if(a.id==='tr-resume'){
      const pos=get('bookmark');
      if(pos?.step===step){e.preventDefault();visit=null;local=null;showBack();saveState(false,u.href);restore(pos)}
      else if(pos){intent(u,{restore:pos});leaving=true}
      return
    }
    if(a.hasAttribute('data-no')&&indexOf(u)===step&&dlg.open){e.preventDefault();dlg.close();restore(where);return}
    if(u.pathname===location.pathname&&u.hash){
      const dest=document.getElementById(u.hash.slice(1));if(!dest)return;
      e.preventDefault();
      if(u.hash==='#transition-first'){local=null;visit=null}
      else if(!local){local=shot(a);if(!visit)store('bookmark',local)}
      showBack();saveState(true,u.href);toHash(u.hash);save();return
    }
    const n=indexOf(u);if(!n)return;
    const source=dlg.open?where:shot(a);
    if(dlg.open)dlg.close();
    record(source);
    if(a.matches('.tr-trip')){
      if(visit?.step===n)intent(u,{restore:visit});
      else intent(u,{visit:visit||local||source})
    }else if(!a.matches('.tr-home'))intent(u,{visit:null});
    leaving=true
  });
  let timer;
  addEventListener('scroll',()=>{clearTimeout(timer);timer=setTimeout(save,170)},{passive:true});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)save()});
  addEventListener('pagehide',()=>{clearTimeout(timer);save();leaving=true});
  addEventListener('pageshow',e=>{leaving=false;answer();refresh(document);if(e.persisted&&last)restore(last)});
  addEventListener('popstate',()=>{
    if(leaving)return;
    const prior=local;
    local=hstate()?.local||null;visit=hstate()?.visit||null;showBack();
    if(prior&&!local)restore(prior)
  });
  const end=q('.tr-advance');
  if(end&&window.IntersectionObserver){
    const io=new IntersectionObserver(records=>{if(records.some(v=>v.isIntersecting)&&(!location.hash||location.hash==='#transition-first'||!local)&&!visit){store('read'+step,true);io.disconnect()}});
    io.observe(end)
  }
  const prior=hstate();
  answer();refresh(document);
  if(!action)local=prior?.local||null;
  showBack();
  const pos=action?.restore||(!action&&prior?.last);
  if(pos)last=pos;
  function start(){
    if(pos)restore(pos);
    else if(location.hash)toHash(location.hash);
    save()
  }
  if(document.readyState==='complete')start();else addEventListener('load',start,{once:true})
})();
