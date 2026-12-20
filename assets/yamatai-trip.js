(() => {
 const step=+document.body.dataset.step, $=s=>document.querySelector(s);
 const cover='../features/yamatai.html', key='mina.yamatai.v2.';
 const memory={};
 function get(id){try{return localStorage.getItem(key+id)??memory[id]}catch{return memory[id]}}
 function set(id,val){memory[id]=val;try{if(val==null)localStorage.removeItem(key+id);else localStorage.setItem(key+id,val)}catch{}}
 const legacy=['#ya-text','#ya-text-title','#ya-route-read','#ya-sequential','#ya-hub'];
 function hash(){
   if(!step&&legacy.includes(location.hash)){location.replace('../chapters/01-01.html'+location.hash);return}
   const el=document.getElementById(location.hash.slice(1));
   if(el?.closest('details')){el.closest('details').open=true;el.scrollIntoView()}
   if(el?.matches('.ya-route-panel'))document.querySelector('[data-ya-show="'+el.id+'"]')?.click()
 }
 hash();addEventListener('hashchange',hash);
 function mark(root){
   root.querySelectorAll('[data-ch]').forEach(a=>{
     if(get('read'+a.dataset.ch)&&!a.querySelector('em')){
       const tag=document.createElement('em');tag.textContent=' 読了';a.querySelector('b').append(tag)
     }
   });
   root.querySelectorAll('[data-end]').forEach(a=>{
     const n=Number(a.dataset.end);
     if(!get('read'+n)&&(!step||step<=n)&&!a.querySelector('details')){
       const wrap=document.createElement('details'),title=document.createElement('summary');
       title.textContent=a.querySelector('b').textContent+'を開く';wrap.className='trip-extra';
       a.replaceWith(wrap);wrap.append(title,a)
     }
   })
 }
 function resume(){
   if(step){
     set('current',step);
     const end=document.querySelector('.trip-end');
     if(end&&'IntersectionObserver' in window){
       const obs=new IntersectionObserver(items=>{if(items[0].isIntersecting){set('read'+step,1);obs.disconnect()}});
       obs.observe(end)
     }
     return
   }
   mark(document);
   const a=$('#resume'), row=Array.from(document.querySelectorAll('[data-ch]')).find(e=>e.dataset.ch===get('current'));
   if(a&&row){a.href=row.href;a.textContent='第'+row.dataset.ch+'章から再開 →';a.hidden=false}
 }
 resume();addEventListener('pageshow',resume);
 const vote=$('.vote');
 if(vote){
   const opts=[...vote.querySelectorAll('[aria-pressed]')],label=n=>opts[Number(get('vote'+n)??-1)]?.textContent||'未回答';
   function update(){
     opts.forEach((o,i)=>o.setAttribute('aria-pressed',String(i)===get('vote'+step)));
     vote.querySelector('[role=status]').textContent='読む前　'+label(1)+(step===20?'　／　読んだあと　'+label(20):'')
   }
   opts.forEach((o,i)=>o.onclick=()=>{set('vote'+step,i);update()});
   vote.querySelector('.forget').onclick=()=>{set('vote1',null);set('vote20',null);update()};
   vote.hidden=false;update();addEventListener('pageshow',update)
 }
 function select(menu,names,fn){
   menu.hidden=false;menu.className='trip-choice';
   names.forEach((name,i)=>{const b=document.createElement('button');b.textContent=name;b.type='button';
     b.onclick=()=>{for(const e of menu.children)e.setAttribute('aria-pressed',e===b);fn(i)};menu.append(b)});
   menu.firstChild.click()
 }
 if(step===8){
   const tracks=[...document.querySelectorAll('.yt-track')],m=document.createElement('div');
   tracks[0].parentElement.before(m);
   select(m,['全体','A 直前','B 共通','C 通算'],i=>tracks.forEach((e,j)=>e.hidden=i>0&&j!==i-1))
 }
 if(step===14){
   const m=$('.layers'),s=m.nextElementSibling.querySelector('svg'),post=s.querySelector('path[stroke-dasharray]');
   const beam=document.createElementNS(s.namespaceURI,'path');beam.setAttribute('d','M92 39H294 M93 39L192 8L293 39');beam.setAttribute('stroke','#171717');beam.setAttribute('stroke-dasharray','5 5');beam.setAttribute('stroke-width','2');beam.setAttribute('fill','none');s.append(beam);
   const note=document.createElement('p');m.after(note);
   select(m,['柱穴','柱を立てる','屋根を想像する'],i=>{
     post.setAttribute('visibility',i?'visible':'hidden');beam.setAttribute('visibility',i===2?'visible':'hidden');
     note.textContent=['地面に残った穴の断面を見ます。','点線は、穴にあったと考えられる柱です。','屋根の形と高さは説明のための想像です。実際の建物の復元図ではありません。'][i]
   })
 }
 if(!step||!window.HTMLDialogElement)return;
 let data;
 const panel=document.createElement('dialog');document.body.append(panel);
 panel.setAttribute('aria-label','読書ガイド');
 panel.addEventListener('click',e=>{if(e.target===panel||e.target.closest('a'))panel.close()});
 for(const a of document.querySelectorAll('.trip-bar div a')){
   a.onclick=async e=>{
     if(e.metaKey||e.ctrlKey||e.shiftKey)return;
     e.preventDefault();
     panel.innerHTML='<form method="dialog"><button>閉じる ×</button></form><div>読込中…</div>';
     panel.showModal();
     try{
       data??=fetch(cover).then(r=>{if(!r.ok)throw Error();return r.text()}).then(t=>new DOMParser().parseFromString(t,'text/html'));
       const doc=await data;
       if(!panel.open)return;
       const section=doc.querySelector(a.hash).cloneNode(true);
       section.querySelectorAll('[id]').forEach(el=>el.removeAttribute('id'));
       mark(section);
       const ch=section.querySelector('[data-ch="'+step+'"]');
       if(ch)ch.setAttribute('aria-current','page');
       section.querySelectorAll('[data-year="'+step+'"]').forEach(el=>el.setAttribute('aria-current','step'));
       const end=[3,8,12,15,20].find(x=>x>=step);
       section.querySelector('[data-end="'+end+'"]')?.setAttribute('aria-current','step');
       if(a.hash==='#maps')section.querySelectorAll('details')[step<=4||step===16?0:step<=8?1:step<=12?2:step<=15?3:4].open=true;
       panel.lastChild.replaceWith(section);panel.scrollTop=0;
       if(ch)panel.scrollTop=Math.max(0,ch.offsetTop-panel.clientHeight/2);
     }catch{data=null;location.assign(a.href)}
   }
 }
})();
