// Fully intercepted browser: not a production measurement test.
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'),host='https://djnaoyaman.github.io',prefix='/jomon-yayoi/';
const urls=[...fs.readFileSync(path.join(root,'sitemap.xml'),'utf8').matchAll(/<loc>([^<]+)<\/loc>/g)].map(m=>m[1]);
const article=urls.find(x=>x.includes('/chapters/01-01.html')),collection=urls.find(x=>x.includes('/researchers/index.html'));
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
  const tags=[],ctx=await browser.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
  // Only in this fully intercepted fixture, simulate a consenting ordinary visitor.
  await ctx.addInitScript(()=>{Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false});Object.defineProperty(Navigator.prototype,'userAgent',{get:()=> 'IsolatedReader'})});
  await ctx.route('**/*',async route=>{
   const u=new URL(route.request().url());
   if(u.hostname==='www.googletagmanager.com'){tags.push(u.href);return route.fulfill({contentType:'text/javascript',body:'// intercepted: never sent to Google'});}
   if(u.origin!==host||!u.pathname.startsWith(prefix))return route.abort();
   let f=path.resolve(root,decodeURIComponent(u.pathname.slice(prefix.length)));
   if(!f.startsWith(root+path.sep)&&f!==root)return route.abort();
   if(u.pathname.endsWith('/'))f=path.join(f,'index.html');
   if(!fs.existsSync(f)||!fs.statSync(f).isFile())return route.fulfill({status:404,contentType:'text/plain',body:'Offline asset unavailable'});
   return route.fulfill({path:f});
  });
  const page=await ctx.newPage(),panel=page.locator('.mina-analytics-consent'),toggle=panel.getByRole('button',{name:/アクセス解析の設定/});
  const waitTag=async n=>{for(let i=0;i<100&&tags.length<n;i++)await new Promise(r=>setTimeout(r,50));assert.equal(tags.length,n)};
  const events=()=>page.evaluate(()=>Array.from(window.dataLayer||[]).filter(x=>x[0]==='event').map(x=>[x[1],x[2]]));
  await page.goto(host+prefix,{waitUntil:'domcontentloaded'});await toggle.waitFor();assert.equal(tags.length,0);assert.deepEqual(await events(),[]);
  await toggle.scrollIntoViewIfNeeded();const box=await toggle.boundingBox();assert(box&&box.y>=0&&box.y+box.height<=844);
  await toggle.click();assert(await panel.getByText(/18歳未満の方は保護者/).isVisible());await panel.getByRole('button',{name:'許可する',exact:true}).click();
  await page.waitForFunction(()=>window.dataLayer?.some(x=>x[0]==='event'&&x[1]==='page_view'));assert.equal((await events()).length,1);
  await waitTag(1);
  await page.goto(article+'?utm_source=PRIVATE_VALUE#PRIVATE_VALUE',{waitUntil:'domcontentloaded'});await toggle.waitFor();assert.equal((await events()).length,1);assert.equal((await events())[0][1].page_location,article);
  await page.evaluate(()=>window.minaAnalytics.track('copy_link',{method:'clipboard',query:'PRIVATE_VALUE'}));assert.deepEqual((await events()).map(x=>x[0]),['page_view','share']);assert(!JSON.stringify(await events()).includes('PRIVATE_VALUE'));
  await waitTag(2);
  await page.goto(collection.replace(/index\.html$/,''),{waitUntil:'domcontentloaded'});await toggle.waitFor();assert.equal((await events()).length,1);assert.equal((await events())[0][1].page_location,collection);
  await waitTag(3);
  const before=tags.length;
  for(const name of ['library.html','about/use.html','search-v06.html','404.html','chapters/not-approved.html']){
   await page.goto(host+prefix+name,{waitUntil:'domcontentloaded'});assert.equal(await panel.count(),0);assert.deepEqual(await events(),[]);
   if(name==='library.html'){const q=page.locator('#q'); if(await q.isVisible()){await q.fill('PRIVATE_VALUE');assert.deepEqual(await events(),[])}}
  }
  assert.equal(tags.length,before);
  await page.goto(article+'?q=PRIVATE_VALUE',{waitUntil:'domcontentloaded'});await toggle.waitFor();assert.deepEqual(await events(),[]);
  await page.goto(article,{waitUntil:'domcontentloaded'});await toggle.waitFor();await toggle.click();await panel.getByRole('button',{name:'許可しない',exact:true}).click();
  await page.reload({waitUntil:'domcontentloaded'});await toggle.waitFor();assert.deepEqual(await events(),[]);
  assert(tags.every(x=>x==='https://www.googletagmanager.com/gtm.js?id=GTM-5C8NB8QH'));
  console.log('PASS isolated mobile consent/withdrawal, articles & canonical alias, safe share, noindex & 404 excluded; all HTTP intercepted');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
