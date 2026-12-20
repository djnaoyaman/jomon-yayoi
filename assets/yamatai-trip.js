(() => {
 const step=+document.body.dataset.step, $=s=>document.querySelector(s);
 const cover='../features/yamatai.html', key='mina.yamatai.v2.';
 const memory={};
 function get(id){try{return localStorage.getItem(key+id)??memory[id]}catch{return memory[id]}}
 function set(id,val){if(val!=null)val=String(val);memory[id]=val;try{if(val==null)localStorage.removeItem(key+id);else localStorage.setItem(key+id,val)}catch{}}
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
     if(!get('read'+n)&&(!step||step<=n)&&!a.closest('details.trip-extra')){
       const wrap=document.createElement('details'),title=document.createElement('summary');
       title.textContent=a.querySelector('b').textContent+'を開く';wrap.className='trip-extra';
       a.replaceWith(wrap);wrap.append(title,a)
     }
   })
 }
 // A visit (timeline, notes, related reading) must not replace the reading bookmark.
 const paths=["chapters/01-01.html","chapters/01-06.html","chapters/01-02.html","chapters/01-03.html","chapters/01-04.html","chapters/01-09.html","chapters/01-07.html","chapters/01-08.html","chapters/01-10.html","chapters/01-05.html","chapters/01-11.html","chapters/01-14.html","chapters/01-12.html","chapters/01-13.html","chapters/01-18.html","chapters/01-19.html","chapters/01-16.html","chapters/01-17.html","chapters/01-15.html","chapters/01-20.html"];
 const chURL=n=>new URL('../'+paths[n-1],location.href);
 const chapter=url=>paths.findIndex(p=>new URL('../'+p,location.href).pathname===url.pathname)+1;
 const decode=s=>{try{return JSON.parse(s)}catch{return null}};
 const intentKey=key+'navigate';
 function travel(url,action) {
   try{sessionStorage.setItem(intentKey,JSON.stringify({...action,to:url.href,time:Date.now()}))}catch{}
 }
 function intent(){
   try{
     const a=decode(sessionStorage.getItem(intentKey));sessionStorage.removeItem(intentKey);
     return a?.to===location.href&&Date.now()-a.time<90000?a:null
   }catch{return null}
 }
 const action=intent();
 const old=history.state?.yamatai;
 let origin=action?action.visit:null;
 if(!action&&old)origin=old.visit;
 if(origin&&(!paths[origin.step-1]||origin.step===step))origin=null;
 function remember(){try{history.replaceState({...history.state,yamatai:{visit:origin}},'')}catch{}}
 remember();
 const article=$('.reading-article');
 const choices='.trip-choice,.ya-route-choices,.yt-mode-buttons,.geo-buttons,.geo-choose,.route-switch';
 const roots=()=>[...article.querySelectorAll('h1,h2,h3,p,figure,summary,.vote,.forward')];
 function capture(){
   const pos={step,y:Math.round(scrollY),width:innerWidth};
   const top=($('.trip-bar')?.getBoundingClientRect().bottom||0)+12;
   if(article){
     const visible=roots();
     pos.anchor=visible.findIndex(el=>{const r=el.getBoundingClientRect();return r.width>0&&r.bottom>=top&&r.top<innerHeight});
     if(pos.anchor>=0)pos.offset=visible[pos.anchor].getBoundingClientRect().top;
     pos.expanded=[...article.querySelectorAll('details')].map(e=>e.open);
     pos.choices=[...article.querySelectorAll(choices)].map(group=>[...group.querySelectorAll('button')].findIndex(b=>b.getAttribute('aria-pressed')==='true'));
   }
   return pos
 }
 function place(pos){
   if(!pos||pos.step!==step||!article)return;
   article.querySelectorAll('details').forEach((e,i)=>{if(pos.expanded?.[i]!=null)e.open=!!pos.expanded[i]});
   article.querySelectorAll(choices).forEach((e,i)=>{
     const selected=e.querySelectorAll('button')[pos.choices?.[i]];
     if(selected&&selected.getAttribute('aria-pressed')!=='true')selected.click()
   });
   const move=()=>{
     const el=roots()[pos.anchor],r=el?.getBoundingClientRect();
     const y=pos.y>10&&r?.width&&Number.isFinite(pos.offset)?scrollY+r.top-pos.offset:pos.y;
     if(Number.isFinite(y))scrollTo({top:Math.max(0,y),behavior:'instant'});
   };
   move();
   requestAnimationFrame(move);
 }
 function saveSpot(pos){
   if(!step||origin||!article)return;
   set('current',String(step));set('place',JSON.stringify(pos||capture()))
 }
 const targetSpot=action?.restore;
 let lastReading=null, active=true, scrollTimer;
 function saveVisible(){
   if(origin||!active||!article||document.querySelector('dialog[open]'))return;
   lastReading=capture();saveSpot(lastReading)
 }
 if(step){
   if(!origin)set('current',String(step));
   const end=$('.trip-end');
   if(end&&'IntersectionObserver' in window){
     const obs=new IntersectionObserver(items=>{if(items[0].isIntersecting){set('read'+step,'1');obs.disconnect()}});
     obs.observe(end)
   }
   if(origin){
     const back=document.createElement('a');
     back.className='read-return';back.href=chURL(origin.step).href;
     back.textContent='← 第'+origin.step+'章の続きへ';
     const stay=document.createElement('button');stay.type='button';stay.textContent='ここから読む';
     const trail=document.createElement('section');trail.className='side-trip';
     trail.setAttribute('aria-label','読みかけの章へ戻る');trail.append(back,stay);$('.trip-bar').append(trail);
     stay.onclick=()=>{origin=null;remember();trail.remove();saveVisible()};
   }
   addEventListener('scroll',()=>{clearTimeout(scrollTimer);scrollTimer=setTimeout(saveVisible,170)},{passive:true});
   addEventListener('pagehide',()=>{
     clearTimeout(scrollTimer);
     if(active&&!origin)saveSpot(document.querySelector('dialog[open]')?lastReading:null);
     active=false
   });
   addEventListener('pageshow',e=>{
     active=true;
     if(e.persisted){document.querySelector('dialog[open]')?.close();if(lastReading)place(lastReading)}
     if(!origin)set('current',String(step));
   });
   document.addEventListener('visibilitychange',()=>{if(document.hidden)saveVisible()});
   if(targetSpot)document.addEventListener('DOMContentLoaded',()=>place(targetSpot),{once:true});
 }
 document.addEventListener('click',e=>{
   const a=e.target.closest('a[href]');
   if(!a||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||a.target==='_blank'||a.hasAttribute('download'))return;
   const url=new URL(a.href);
   if(url.origin!==location.origin)return;
   const n=chapter(url);
   if(!step){
     if(a.id==='resume')travel(url,{restore:decode(get('place'))});
     else if(n&&(a.closest('#years,#notes')||a.dataset.year)){
       const pos=decode(get('place'));if(pos&&pos.step!==n)travel(url,{visit:pos})
     }
     return
   }
   if(a.closest('.trip-bar div'))return;
   if(n===step&&url.hash)return;
   if(!n&&url.pathname!==new URL(cover,location.href).pathname)return;
   const here=a.closest('dialog')&&lastReading?lastReading:capture();
   lastReading=here;saveSpot(here);active=false;
   if(!n)return;
   if(a.matches('.read-return')||origin&&n===origin.step){travel(url,{restore:origin});return}
   const deliberate=a.hasAttribute('data-ch')||a.closest('.trip-end')&&!a.hash;
   if(!deliberate)travel(url,{visit:origin||here});
   else travel(url,{visit:null});
 },true);
 function resume(){
   if(step)return;
   mark(document);
   const a=$('#resume'),row=Array.from(document.querySelectorAll('[data-ch]')).find(e=>e.dataset.ch===get('current'));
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
   vote.querySelector('.forget').onclick=()=>{set('vote'+step,null);update()};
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
 const titles=["南の起点","銅鏡百枚","記録の伝わり方","壹と臺","伊都国","島の往来","二つの百里","旅の十日","白鳥の仮説","市と重り","墓と工房","集落の変化","内藤の史料","纒向の柱穴","墓の寸法","一年のずれ","鏡の銘","鉄の加工","人と器","都の証明"],insights=["「女王之所都」は女王が都を置いたところ。都までの距離を測るには、まず旅の起点が要ります。","贈り先は卑弥呼。百枚のうち、今も見られる一枚を選び出せるでしょうか。","旅をした人と、文章を残した人は別々です。手元の文章は、どのように伝わってきたのでしょう。","国名を書き留めるときは、どの本の、どの一節にあったかも一緒に。","海を渡る順序は読めます。使者が一人で最後まで歩いたかは、別の問題です。","記録から追える使者の道順と、品物の行き来が示すつながりを分けて描きます。","出発地を変えると、同じ百里が二つあっても足し算ができなくなります。","出発点と日数の数え方。この二つが決まらないうちは、十日を距離に直せません。","白鳥の肥後説は九州説の一例です。九州のどこを選ぶかも研究者によって違います。","市の記録とはかりの重りは、違う角度から交易を考える材料になります。","大陸との交流と物を作る力。その両方が見えてきても、各地を治めた人の名前は残りません。","広い集落をひと目で眺めたあと、時期をそろえてもう一度見る。奈良でも同じことを試します。","大和を候補に挙げた研究と、後の発掘は別々の仕事です。二つが重なるところを探します。","柱の太さは約32センチと推定できます。誰のための建物かを教える文字は、まだありません。","墓の形や葬り方を墓制と呼びます。大きさと年代を照らし合わせても、被葬者の名前は別に確かめる必要があります。","倭の使者が出発した年、魏の使者が倭に来た年、鏡に刻まれた年。年号が重なっても、同じ一枚の鏡かどうかは分かりません。","三角縁神獣鏡の一字は読めました。肝心の宛名、卑弥呼の名はそこにありません。","矢じりがあれば、そこに道具があったことが分かります。作った場所を探すなら、炉の跡や鉄をたたいたときのくずに注目します。","器一つの移動から、国ごとの移動を読み取るには、いくつもの途中の証拠が要ります。","都の名前と、その場所で女王が政治を行った証拠。この二つを一緒に探す旅が残っています。"];
 const spots={
 1:[[33,169,'洛陽','魏の都。卑弥呼からの使者が目指したのは、海からずっと内陸にあるこの町でした。'],[239,132,'朝鮮半島','使者の旅の途中に、魏の窓口となる帯方郡があります。'],[293,187,'九州','倭の側から海を越えるときには、地図を右から左へ読みます。'],[372,170,'奈良','奈良盆地はさらに東。ここまで来たかが論点です。']],
 2:[[172,61,'半島南岸','釜山は現代の目印。古代の港の位置を示す印ではありません。'],[202,150,'対馬','半島から海峡を越え、最初の島へ。'],[244,229,'壱岐','次の海峡を渡ると壱岐。島に暮らす人から見れば、どちらの岸にも舟を出せます。'],[315,254,'九州','南に広がるのが九州。博多湾は位置の目印です。使者の上陸地点をここに決めたわけではありません。']],
 3:[[101,75,'原の辻','海の向こうから来た品と、はかりの重り。島での取引を考えます。'],[243,145,'平原','鏡が四十枚分見つかった墓。魏の百枚に含まれるかは不明です。'],[303,147,'須玖岡本','墓と青銅器の生産。工房があった場所と品物を納めた場所を分けて見ます。'],[283,218,'吉野ヶ里','佐賀平野の環壕集落。時期をそろえると、町の広さはどう変わるでしょう。']],
 4:[[159,98,'大阪湾','海岸から東へ目を移すと、山を隔てて奈良盆地があります。'],[290,82,'奈良市','現在の奈良市を目印に、盆地を南へ。'],[293,134,'纒向','大型建物の柱穴。点線で補った部分は発掘した穴と区別します。'],[293,137,'箸墓','纒向の建物跡のすぐ南。地図では二つの点が重なるほど近くても、同じ人の建物と墓とは限りません。']],
 5:[[90,166,'糸島','海を越える交流と豊かな墓のある北部九州。'],[95,177,'吉野ヶ里','佐賀平野の大きな集落。さらに南にある肥後とは別の場所です。'],[235,111,'吉備','九州と大和の間には、瀬戸内に面した吉備もあります。'],[318,117,'大和','奈良盆地の纒向と箸墓。北部九州から見ると、原文の「南」とは違う方角にあります。'],[109,203,'肥後（熊本）','白鳥庫吉が都を探したのは、有明海の東側に広がる肥後です。今の熊本県を中心とする地域です。'],[92,193,'有明海','白鳥は、使者がこの海を船で進んだと考えました。倭人条には海の名までは書かれていません。'],[145,139,'周防','すおう。今の山口県の一部。内藤湖南が投馬国の候補に挙げた地域です。']],
 6:[[107,174,'山口','竹島古墳の鏡。群馬で欠けた文字を考える比較例です。'],[205,129,'兵庫','森尾古墳の鏡。離れた土地に同じ型とみられる鏡があります。'],[330,95,'群馬','蟹沢古墳の鏡。「正始元年」の銘と墓に入った年代には隔たりがあります。'],[306,84,'長野','光林寺裏山の鉄斧は弥生時代中期。鏡と同じ時期の分布としては扱えません。'],[68,197,'糸島','平原の鏡は別の資料です。同じ型の三枚と区別してください。'],[71,205,'吉野ヶ里','大きな集落と、そこにいた人の名前。両者を結ぶ手がかりを探します。'],[235,161,'纒向・箸墓','建物や墓に、女王の名が残っているわけではありません。']],
 7:[[74,28,'帯方郡','旅の起点。朝鮮半島西部のおおよその位置を示しています。'],[149,133,'半島南岸','沿岸を進み、狗邪韓国へ。ここから海を渡ります。'],[159,162,'対馬','一つ目の海を渡ると、対馬にあたる島です。'],[172,186,'壱岐','二つ目の海を越え、壱岐へ。'],[189,195,'北部九州','三つ目の海を越えて末盧国へ。伊都国より先の道順には複数の読み方があります。'],[189,196,'◇ 伊都国の候補地','北部九州の丸印とほぼ同じ位置です。◇は、伊都国の中心と考えられる糸島の三雲・井原遺跡のあたり。国の広さを示す印ではありません。'],[370,156,'大和との距離','ここからは候補地の比較です。北部九州から東に離れた大和。原文の「南」との関係が問われます。']],
 8:[[83,192,'周防','すおう。今の山口県の東部。瀬戸内海に面する四地域のうち、最も西にあります。'],[182,146,'安芸','あき。今の広島県の西部。広島湾の奥から山あいへと川をさかのぼる道が考えられます。'],[307,120,'備中南部','びっちゅう。今の岡山県の西側で、瀬戸内海に近い地域に注目します。'],[341,107,'備前','びぜん。今の岡山県の南東部。西隣の備中南部と、見つかった鉄器の種類まで同じだったでしょうか。']]
 };
 function mapNumber(box){return Number(box.querySelector('img')?.src.match(/map-(\d+)/)?.[1])}
 function atlas(fig){
   if(fig.dataset.ready)return;
   const img=fig.querySelector('img'),k=mapNumber(fig),points=spots[k];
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
       dot.classList.toggle('candidate',k===7&&i===5);fig.dataset.spot=String(i);line.textContent=description
     };buttons.append(b);return b
   });
   const current=document.querySelector('main .trip-map:not([hidden]), article .trip-map:not([hidden])');
   const counterpart=fig.closest('dialog')&&current&&mapNumber(current)===k?current:null;
   const initial=counterpart?.dataset.spot??({1:{16:1},2:{6:1},3:{9:1,11:1,12:3},4:{13:3,14:2,15:3},5:{9:4,13:3,19:2,20:4},6:{17:2,20:6}}[k]?.[step]??0);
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
     b.hidden=!!b.previousElementSibling?.matches('[data-card][hidden]');b.setAttribute('aria-pressed',String(on));b.textContent=on?'✓ 印を外す':'＋ 印を付ける'
   })
 }
 function enhance(root){
   root.querySelectorAll('.geo-review').forEach(box=>{
     const choices=box.querySelector('.geo-choose');
     if(!choices||choices.children.length)return;
     const maps=[...box.querySelectorAll('.trip-map')];
     tabs(choices,maps.map(fig=>fig.dataset.view),i=>maps.forEach((fig,j)=>{fig.hidden=i!==j}))
   });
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
         const recap=group.querySelector('.part-recap');if(recap)recap.hidden=i===1||i===0&&!get('read'+group.dataset.to)&&step<=+group.dataset.to;
         group.hidden=!show;group.open=!!show&&(i===1||step>=+group.dataset.from&&step<=+group.dataset.to||(!step&&i===0))
       });
       list.nextElementSibling.textContent=count?count+'件の手がかり':i===1?'気になった章で「印を付ける」を押してください。':'まだ読了した章はありません。「全章」で先に見ることもできます。'
     }
     tabs(list,[step?'読んだ章と今の章':'読んだ章','印を付けたもの','全章'],filter,step===20?2:0);
     if(!step)addEventListener('pageshow',e=>{if(e.persisted)filter(mode)});
     list.parentElement.addEventListener('click',e=>{if(e.target.matches('[data-save]'))queueMicrotask(()=>filter(mode))})
   }
 }
 document.addEventListener('click',e=>{
   const b=e.target.closest('[data-save]');if(!b)return;
   const id='pin'+b.dataset.save;set(id,get(id)==='1'?null:'1');updateMarks();summary()
 });
 function summary(){
   const out=$('.saved-summary');if(!out)return;
   const pins=Array.from({length:titles.length},(_,i)=>i+1).filter(i=>get('pin'+i)==='1');
   out.hidden=!pins.length;out.replaceChildren();
   if(!pins.length)return;
   const h=document.createElement('h3');h.textContent='あなたが印を付けた手がかり（'+pins.length+'件）';out.append(h);
   pins.forEach(i=>{
     const b=document.createElement('button');b.type='button';b.textContent='第'+i+'章　'+titles[i-1];
     b.setAttribute('aria-pressed','false');b.onclick=()=>{out.querySelectorAll('button').forEach(v=>v.setAttribute('aria-pressed',String(v===b)));const p=document.createElement('p');p.setAttribute('aria-live','polite');p.textContent=insights[i-1];out.querySelector('p')?.remove();out.append(p)};out.append(b)
   })
 }
 enhance(document);updateMarks();summary();addEventListener('pageshow',()=>{updateMarks();summary()});
 const sticky=document.querySelector('.trip-bar');
 if(sticky)sticky.firstElementChild.dataset.current=step?step+' / 20':'全20章';const topbar=document.querySelector('.sitebar');
 if(sticky&&topbar&&window.IntersectionObserver)new IntersectionObserver(([entry])=>sticky.classList.toggle('compact',!entry.isIntersecting)).observe(topbar);
 // Show an object or the full photograph without leaving the article.
 for(const a of document.querySelectorAll('[data-preview]')){
   if(!window.HTMLDialogElement)continue;
   a.addEventListener('click',async e=>{
     if(e.ctrlKey||e.metaKey||e.altKey||e.shiftKey)return;
     e.preventDefault();
     const dlg=document.createElement('dialog');
     dlg.className='ya-zoom';dlg.setAttribute('aria-label',a.textContent);
     const bar=document.createElement('form');bar.method='dialog';
     const close=document.createElement('button');close.textContent='閉じて第'+step+'章へ戻る ×';
     bar.append(close);
     const area=document.createElement('div');area.className='close-look';
     const more=document.createElement('a');more.href=a.href;more.target='_blank';more.rel='noopener';
     more.textContent=a.dataset.preview==='photo'?'写真だけを別タブで開く ↗':'図鑑の全文と出典を別タブで読む ↗';
     dlg.append(bar,area,more);document.body.append(dlg);
     dlg.onclose=()=>{dlg.remove();a.focus({preventScroll:true})};
     dlg.onclick=x=>{if(x.target===dlg)dlg.close()};
     dlg.showModal();
     if(a.dataset.preview==='photo'){
       const img=new Image();img.src=a.href;img.alt='蟹沢古墳の三角縁同向式神獣鏡の拡大写真';
       const zoom=document.createElement('button');zoom.type='button';zoom.textContent='原寸で見る';
       zoom.onclick=()=>{
         const large=area.classList.toggle('large');zoom.textContent=large?'全体を見る':'原寸で見る';
         if(large)area.scrollLeft=(area.scrollWidth-area.clientWidth)/2;
       };
       bar.prepend(zoom);area.append(img);
       const caption=document.createElement('p');caption.textContent='人や動物の外側を囲む文字の列に沿って、「始元年」の直前を探してください。欠けた一字が「□」のところです。';
       const credit=document.createElement('small');credit.textContent='三角縁同向式神獣鏡　東京国立博物館 J-5800　撮影 Saigen Jiro';caption.append(document.createElement('br'),credit);
       more.before(caption);return
     }
     area.textContent='図鑑を開いています…';
     try{
       const r=await fetch(a.href);if(!r.ok)throw Error();
       const doc=new DOMParser().parseFromString(await r.text(),'text/html');
       const h=doc.querySelector('h1'),pic=doc.querySelector('img.header-image-main');
       const block=[...doc.querySelectorAll('section.part')].find(s=>s.querySelector('h2')?.textContent==='知る');
       if(!h||!pic||!block)throw Error();
       const title=document.createElement('h2');title.append(...h.cloneNode(true).childNodes);
       const image=new Image();image.alt=pic.alt;image.src=new URL(pic.getAttribute('src'),r.url).href;
       area.replaceChildren(title,image);
       for(const original of block.querySelectorAll('p')){
         const p=original.cloneNode(true);
         p.querySelectorAll('a').forEach(ref=>{ref.href=new URL(ref.getAttribute('href'),r.url).href;ref.target='_blank';ref.rel='noopener'});
         area.append(p)
       }
     }catch{area.textContent='図鑑の本文は下のリンクから別タブで開けます。'}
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
     e.preventDefault();saveVisible();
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
         const here=document.querySelector('main .trip-map:not([hidden]), article .trip-map:not([hidden])');
         const mapId=here?mapNumber(here):[1,1,1,1,7,2,2,2,5,3,3,3,5,4,4,1,6,8,5,7][step-1];
         const maps=[...section.querySelectorAll('details')];
         const active=maps.find(entry=>mapNumber(entry)===mapId)||maps[0];
         active.open=true;section.querySelector('h2').after(active)
       }
       panel.lastChild.replaceWith(section);updateMarks();enhance(section);panel.scrollTop=0;
       if(ch)panel.scrollTop=Math.max(0,ch.offsetTop-panel.clientHeight/2);
     }catch{data=null;location.assign(a.href)}
   }
 }
})();
