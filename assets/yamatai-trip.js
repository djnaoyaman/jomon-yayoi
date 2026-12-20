(() => {
 const step=+document.body.dataset.step, $=s=>document.querySelector(s);
 const cover='../features/yamatai.html', key='mina.yamatai.v2.';
 const memory={};
 function get(id){try{return localStorage.getItem(key+id)??memory[id]}catch{return memory[id]}}
 function set(id,val){memory[id]=val;try{if(val==null)localStorage.removeItem(key+id);else localStorage.setItem(key+id,val)}catch{}}
 const legacy=['#mina-origin','#ya-text','#ya-text-title','#ya-route-read','#ya-sequential','#ya-hub'];
 function hash(){
   if(!step&&legacy.includes(location.hash)){location.replace('../chapters/01-01.html'+location.hash);return}
   const el=document.getElementById(location.hash.slice(1));
   if(el?.closest('details')){for(let t=el;t;t=t.parentElement)if(t.matches('details'))t.open=true;el.scrollIntoView()}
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
 const titles=["南の起点", "銅鏡百枚", "記録の伝わり方", "壹と臺", "伊都国", "島の往来", "二つの百里", "旅の十日", "白鳥の仮説", "市と重り", "墓と工房", "集落の変化", "内藤の史料", "纒向の柱穴", "墓の寸法", "一年のずれ", "鏡の銘", "鉄の加工", "人と器", "都の証明"],insights=["「女王之所都」は女王が都を置いたところ。都までの距離を測るには、まず旅の起点が要ります。", "贈り先は卑弥呼。百枚のうち、今も見られる一枚を選び出せるでしょうか。", "旅をした人と、文章を残した人は別々です。手元の文章は、どのように伝わってきたのでしょう。", "国名を書き留めるときは、どの本の、どの一節にあったかも一緒に。", "海を渡る順序は読めます。使者が一人で最後まで歩いたかは、別の問題です。", "記録から追える使者の道順と、品物の行き来が示すつながりを分けて描きます。", "出発地を変えると、同じ百里が二つあっても足し算ができなくなります。", "出発点と日数の数え方。この二つが決まらないうちは、十日を距離に直せません。", "白鳥の肥後説は九州説の一例です。九州のどこを選ぶかも研究者によって違います。", "市の記録とはかりの重りは、違う角度から交易を考える材料になります。", "大陸との交流と物を作る力。その両方が見えてきても、各地を治めた人の名前は残りません。", "広い集落をひと目で眺めたあと、時期をそろえてもう一度見る。奈良でも同じことを試します。", "大和を候補に挙げた研究と、後の発掘は別々の仕事です。二つが重なるところを探します。", "柱の太さは約32センチと推定できます。誰のための建物かを教える文字は、まだありません。", "墓の形や葬り方を墓制と呼びます。大きさと年代を照らし合わせても、被葬者の名前は別に確かめる必要があります。", "使者を送った日、贈り物を受け取った日、鏡の銘に残った年。三つを分けて読んでみます。", "三角縁神獣鏡の一字は読めました。肝心の宛名、卑弥呼の名はそこにありません。", "鉄が届いた場所、鉄を加工した場所、原料から鉄を取り出した場所。地図の印は三種類に分けられます。", "器一つの移動から、国ごとの移動を読み取るには、いくつもの途中の証拠が要ります。", "都の名前と、その場所で女王が政治を行った証拠。この二つを一緒に探す旅が残っています。"];
 const spots={
 1:[[33,169,'洛陽','魏の都。卑弥呼からの使者が目指したのは、海からずっと内陸にあるこの町でした。'],[239,132,'朝鮮半島','使者の旅の途中に、魏の窓口となる帯方郡があります。'],[293,187,'九州','倭の側から海を越えるときには、地図を右から左へ読みます。'],[372,170,'奈良','奈良盆地はさらに東。ここまで来たかが論点です。']],
 2:[[172,61,'半島南岸','釜山は現代の目印。古代の港の位置を示す印ではありません。'],[202,150,'対馬','半島から海峡を越え、最初の島へ。'],[244,229,'壱岐','次の海峡を渡ると壱岐。島に暮らす人から見れば、どちらの岸にも舟を出せます。'],[315,254,'九州','南に広がるのが九州。博多湾は位置の目印です。使者の上陸地点をここに決めたわけではありません。']],
 3:[[101,75,'原の辻','海の向こうから来た品と、はかりの重り。島での取引を考えます。'],[243,145,'平原','鏡が四十枚分見つかった墓。魏の百枚に含まれるかは不明です。'],[303,147,'須玖岡本','墓と青銅器の生産。工房があった場所と品物を納めた場所を分けて見ます。'],[283,218,'吉野ヶ里','佐賀平野の環壕集落。時期をそろえると、町の広さはどう変わるでしょう。']],
 4:[[159,98,'大阪湾','海岸から東へ目を移すと、山を隔てて奈良盆地があります。'],[290,82,'奈良市','現在の奈良市を目印に、盆地を南へ。'],[293,134,'纒向','大型建物の柱穴。点線で補った部分は発掘した穴と区別します。'],[293,137,'箸墓','纒向の建物跡のすぐ南。地図では二つの点が重なるほど近くても、同じ人の建物と墓とは限りません。']],
 5:[[90,166,'糸島','海を越える交流と豊かな墓のある北部九州。'],[95,177,'吉野ヶ里','長く続いた集落。九州説には肥後など別の候補地もあります。'],[235,111,'吉備','九州と大和の間には、瀬戸内に面した吉備もあります。'],[318,117,'大和','纒向と箸墓に注目する畿内説。文献の方角をどう読むかが課題です。']],
 6:[[107,174,'山口','竹島古墳の鏡。群馬で欠けた文字を考える比較例です。'],[205,129,'兵庫','森尾古墳の鏡。離れた土地に同じ型とみられる鏡があります。'],[330,95,'群馬','蟹沢古墳の鏡。「正始元年」の銘と墓に入った年代には隔たりがあります。'],[306,84,'長野','光林寺裏山の鉄斧は弥生時代中期。鏡と同じ時期の分布としては扱えません。'],[68,197,'糸島','平原の鏡は別の資料です。同じ型の三枚と区別してください。'],[71,205,'吉野ヶ里','大きな集落と、そこにいた人の名前。両者を結ぶ手がかりを探します。'],[235,161,'纒向・箸墓','建物や墓に、女王の名が残っているわけではありません。']],
 7:[[74,28,'帯方郡','旅の起点。朝鮮半島西部のおおよその位置を示しています。'],[149,133,'半島南岸','沿岸を進み、狗邪韓国へ。ここから海を渡ります。'],[159,162,'対馬','一つ目の海を渡ると、対馬にあたる島です。'],[172,186,'壱岐','二つ目の海を越え、壱岐へ。'],[189,195,'北部九州','三つ目の海を越えて末盧国へ。伊都国より先の道順には複数の読み方があります。'],[370,156,'大和との距離','ここからは候補地の比較です。北部九州から東に離れた大和。原文の「南」との関係が問われます。']]
 };
 function atlas(fig){
   if(fig.dataset.ready)return;
   const img=fig.querySelector('img'),k=Number(img.src.match(/map-(\d+)/)?.[1]),points=spots[k];
   if(!points)return;
   fig.dataset.ready='true';
   const stage=document.createElement('div'),dot=document.createElement('span'),line=document.createElement('p'),buttons=document.createElement('div');
   stage.className='geo-stage';dot.className='geo-target';dot.setAttribute('aria-hidden','true');
   buttons.className='geo-buttons';line.className='geo-caption';line.setAttribute('aria-live','polite');
   img.before(stage);stage.append(img,dot);stage.after(buttons,line);
   const items=points.map(([x,y,name,description],i)=>{
     const b=document.createElement('button');b.type='button';b.textContent=(k===7&&i<5?(i+1)+'　':'')+name;
     b.onclick=()=>{
       items.forEach((el,j)=>el.setAttribute('aria-pressed',String(i===j)));
       dot.style.left=(100*x/420)+'%';dot.style.top=(100*y/288)+'%';
       line.textContent=description
     };buttons.append(b);return b
   });
   const initial=({2:0,5:0,6:1,9:1,10:0,11:1,12:3,13:3,14:2,15:3,16:1,17:2,18:3,19:2,20:6})[step]||0;
   items[Math.min(initial,items.length-1)].click()
 }
 function tabs(box,labels,fn,start=0){
   const buttons=labels.map((label,i)=>{
     const b=document.createElement('button');b.textContent=label;b.type='button';
     b.onclick=()=>{buttons.forEach((v,j)=>v.setAttribute('aria-pressed',String(i===j)));fn(i)};
     box.append(b);return b
   });buttons[start].click()
 }
 function updateMarks(){
   document.querySelectorAll('[data-save]').forEach(b=>{
     const on=get('pin'+b.dataset.save)==='1';
     b.hidden=false;b.setAttribute('aria-pressed',String(on));b.textContent=on?'✓ 印を外す':'＋ 印を付ける'
   })
 }
 function enhance(root){
   root.querySelectorAll('.trip-map').forEach(atlas);
   const menu=root.querySelector('.time-tabs');
   if(menu&&!menu.children.length){
     const epochs=[...root.querySelectorAll('.epoch')];
     tabs(menu,['古代の出来事','研究と発掘','両方を表示'],i=>epochs.forEach((v,j)=>v.hidden=i<2&&j!==i),[9,13,14].includes(step)?1:0)
   }
   const list=root.querySelector('.book-tabs');
   if(list&&!list.children.length){
     const groups=[...root.querySelectorAll('.voy-group')];
     let mode=0;
     function filter(i){
       mode=i;let count=0;
       groups.forEach(group=>{
         let show=0;
         group.querySelectorAll('[data-card]').forEach(c=>{
           const n=Number(c.dataset.card),pin=get('pin'+n)==='1',read=get('read'+n)==='1';
           const yes=i===0?read||n===step:i===1?pin:true;
           c.hidden=c.nextElementSibling.hidden=!yes;
           c.classList.toggle('chosen',pin);if(yes){show++;count++}
         });
         group.hidden=!show;group.open=!!show&&(i===1||step>=+group.dataset.from&&step<=+group.dataset.to||(!step&&i===0))
       });
       list.nextElementSibling.textContent=count?count+'件の手がかり':i===1?'気になった章で「印を付ける」を押してください。':'まだ読了した章はありません。「全章」で先に見ることもできます。'
     }
     tabs(list,['ここまで','印を付けたもの','全章'],filter,step===20?2:0);
     list.parentElement.addEventListener('click',e=>{if(e.target.matches('[data-save]'))queueMicrotask(()=>filter(mode))})
   }
 }
 document.addEventListener('click',e=>{
   const b=e.target.closest('[data-save]');if(!b)return;
   const id='pin'+b.dataset.save;set(id,get(id)==='1'?null:'1');updateMarks();summary()
 });
 function summary(){
   const out=$('.saved-summary');if(!out)return;
   const pins=Array.from({length:19},(_,i)=>i+1).filter(i=>get('pin'+i)==='1');
   out.hidden=!pins.length;out.replaceChildren();
   if(!pins.length)return;
   const h=document.createElement('h3');h.textContent='あなたが印を付けた手がかり';out.append(h);
   pins.forEach(i=>{
     const b=document.createElement('button');b.type='button';b.textContent='第'+i+'章　'+titles[i-1];
     b.onclick=()=>{const p=document.createElement('p');p.textContent=insights[i-1];out.querySelector('p')?.remove();out.append(p)};out.append(b)
   })
 }
 enhance(document);updateMarks();summary();addEventListener('pageshow',()=>{updateMarks();summary()});
 const sticky=document.querySelector('.trip-bar');
 if(sticky)sticky.firstElementChild.dataset.current=step?step+' / 20':'全20章';const topbar=document.querySelector('.sitebar');
 if(sticky&&topbar&&window.IntersectionObserver)new IntersectionObserver(([entry])=>sticky.classList.toggle('compact',!entry.isIntersecting)).observe(topbar);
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
       if(a.hash==='#maps'){
         const active=section.querySelectorAll('details')[step===5?6:[17,18,20].includes(step)?5:step<=4||step===16?0:step<=8?1:step<=12?2:step<=15?3:4];
         active.open=true;section.querySelector('h2').after(active)
       }
       panel.lastChild.replaceWith(section);updateMarks();enhance(section);panel.scrollTop=0;
       if(ch)panel.scrollTop=Math.max(0,ch.offsetTop-panel.clientHeight/2);
     }catch{data=null;location.assign(a.href)}
   }
 }
})();
