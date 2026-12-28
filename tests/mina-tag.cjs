'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync(path.join(__dirname,'..',f),'utf8');
const host='https://djnaoyaman.github.io',prefix='/jomon-yayoi/',consent='mina:consent:jomon_yayoi:v1';
const paths=[...read('sitemap.xml').matchAll(/<loc>([^<]+)<\/loc>/g)].map(m=>new URL(m[1]).pathname);
const allowed=new Set(paths),loader=read('assets/analytics.js');
function target(tag){return {tag,listeners:{},addEventListener(e,fn){(this.listeners[e]??=[]).push(fn)},fire(e,arg={}){(this.listeners[e]||[]).forEach(fn=>fn(arg))},append(...xs){(this.elements??=[]).push(...xs)},setAttribute(k,v){this[k]=v},focus(){},textContent:''}}
function store(entries={}){return {entries,getItem(k){return this.entries[k]??null},setItem(k,v){this.entries[k]=v}}}
function mock(url,config={}){
 const loc=new URL(url,host),p=loc.pathname===prefix+'index.html'?prefix:loc.pathname.endsWith('/')&&loc.pathname!==prefix?loc.pathname+'index.html':loc.pathname,tags=[],body=target('body');
 const {marker=allowed.has(p)?p:null,canonical=allowed.has(p)?host+p:null,robots='index,follow',cookie='',prerendering=false,iframe=false,container='GTM-5C8NB8QH',...envConfig}=config;
 const doc=Object.assign(target('document'),{body,cookie,prerendering,currentScript:{getAttribute(k){return k==='data-mina-page'?marker:k==='data-gtm-container-id'?container:null}},
  head:{appendChild(s){tags.push(s)}},querySelector(x){return x==='link[rel="canonical"]'?{getAttribute(){return canonical}}:x==='meta[name="robots"]'?{getAttribute(){return robots}}:null},
  createElement(tag){return target(tag)}});
 const env=Object.assign(target('window'),{URL,URLSearchParams,location:loc,document:doc,navigator:{},localStorage:store({[consent]:'granted'}),sessionStorage:store()},envConfig);
 env.window=env.self=env;env.top=iframe?{}:env;
 vm.createContext(env);vm.runInContext(loader,env);vm.runInContext(loader,env);
 const events=()=>JSON.parse(JSON.stringify((env.dataLayer||[]).filter(x=>x[0]==='event').map(x=>[x[1],x[2]])));
 return {env,doc,body,events,tags};
}
const ids=new Set();
for(const p of paths){
 const s=mock(p+'?utm_source=PRIVATE_VALUE#PRIVATE_VALUE');
 assert.equal(s.tags.length,1,p);assert.equal(s.tags[0].src,'https://www.googletagmanager.com/gtm.js?id=GTM-5C8NB8QH');assert.equal(s.tags[0].referrerPolicy,'no-referrer');
 for(const e of ['pageshow','popstate','hashchange','storage'])s.env.fire(e);s.doc.fire('visibilitychange');
 assert.equal(s.events().length,1,p);
 const [name,data]=s.events()[0];assert.equal(name,'page_view');assert.equal(data.site_id,'jomon_yayoi');
 assert.equal(data.site_category,'history');assert.equal(data.page_location,host+p);assert.equal(data.page_referrer,'');assert.equal(data.send_to,'G-H8FLV1B8H1');
 assert.equal(s.env.dataLayer[0][2].ad_storage,'denied');assert.equal(s.env.dataLayer[1][1].send_page_view,false);
 assert(!JSON.stringify(s.env.dataLayer).includes('PRIVATE_VALUE'));ids.add(data.content_id);
}
assert.equal(ids.size,paths.length);
for(const p of [prefix+'index.html',...paths.filter(p=>p.endsWith('/index.html')).map(p=>p.replace(/index\.html$/,''))]){
 const s=mock(p);assert.equal(s.events().length,1,p);
}
const excluded=[
 [prefix+'404.html'],[prefix+'about/use.html'],[prefix+'library.html'],[prefix+'search-v06.html'],[prefix+'chapters/not-approved.html'],
 [prefix+'chapters/not-approved.html',{marker:prefix,canonical:host+prefix}],['/'],['/kpp/'],['https://example.invalid'+prefix],
 [prefix,{marker:null}],[prefix,{canonical:null}],[prefix,{robots:'noindex,follow'}],[prefix,{container:'GTM-OLDTEST'}],[prefix,{iframe:true}],
 ...['q','s','search','query','keyword','qa','gtm_debug','preview','mina_no_track','mina_internal'].map(k=>[prefix+'?'+k+'=1']),
 [prefix+'#test'],[prefix,{navigator:{webdriver:true}}],[prefix,{navigator:{userAgent:'CodexBrowser'}}],[prefix,{navigator:{userAgent:'HeadlessChrome'}}],
 [prefix,{navigator:{globalPrivacyControl:true}}],[prefix,{navigator:{doNotTrack:'1'}}],[prefix,{'ga-disable-G-H8FLV1B8H1':true}],
 [prefix,{'ga-disable-G-OLDTEST00':true}],[prefix,{localStorage:store()}],[prefix,{localStorage:store({[consent]:'denied'})}],
 [prefix,{localStorage:store({[consent]:'granted','mina:production':'1'})}],
 [prefix,{localStorage:store({[consent]:'granted',analytics_consent:'denied'})}],
 [prefix,{sessionStorage:store({mina_internal:'1'})}],[prefix,{cookie:'mina_internal=1'}],[prefix,{localStorage:{getItem(){throw Error('denied')}}}],
 [prefix,{prerendering:true}],[prefix,{gtag(){throw Error('legacy present')}}]
];
for(const [p,c] of excluded){const s=mock(p,c);assert.equal(s.tags.length,0,p);assert.equal(s.events().length,0,p);assert.equal(s.env.dataLayer,undefined,p)}
const s=mock(prefix,{localStorage:store()});const panel=s.body.elements[0];panel.elements[0].fire('click');
const [yes,no]=panel.elements[1].elements.filter(x=>x.tag==='button');assert.equal(s.events().length,0);yes.fire('click');assert.equal(s.events().length,1);
assert(s.env.minaAnalytics.track('share',{method:'native',query:'PRIVATE_VALUE'}));
assert(s.env.minaAnalytics.track('copy_link',{method:'clipboard',text:'PRIVATE_VALUE'}));
assert(!s.env.minaAnalytics.track('site_search',{location:'home',result_count:3,query:'PRIVATE_VALUE'}));
assert(!s.env.minaAnalytics.track('page_view',{}));assert.deepEqual(s.events().map(e=>e[0]),['page_view','share','share']);
assert(!JSON.stringify(s.events()).includes('PRIVATE_VALUE'));
no.fire('click');assert(s.env['ga-disable-G-H8FLV1B8H1']);s.env.fire('pageshow');assert.equal(s.events().length,3);assert(!s.env.minaAnalytics.track('share',{method:'native'}));
const st=mock(prefix);st.env.localStorage.setItem(consent,'denied');st.env.fire('storage');assert(st.env['ga-disable-G-H8FLV1B8H1']);
const failure=mock(prefix);failure.tags[0].onerror();assert(failure.env['ga-disable-G-H8FLV1B8H1']);
const pre=mock(prefix,{prerendering:true});pre.doc.prerendering=false;pre.doc.fire('prerenderingchange');assert.equal(pre.events().length,1);
console.log('PASS '+paths.length+' sitemap routes; '+excluded.length+' exclusions; aliases; consent/withdrawal, no search values; exact one PV and safe shares; no network');
