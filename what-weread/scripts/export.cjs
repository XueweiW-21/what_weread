// Usage: node export.cjs REPORT.html OUTPUT_DIRECTORY [msedge|chrome|chromium]
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const {chromium}=require(require.resolve('playwright-core',{paths:[process.cwd(),__dirname]}));
const [, ,html,out,channel='msedge']=process.argv;
async function run(){
 if(!html||!out)throw Error('node export.cjs REPORT.html OUT [msedge|chrome|chromium]');
 const browser=await chromium.launch({headless:true,...(channel==='chromium'?{}:{channel})});
 try{
  const p=await browser.newPage({viewport:{width:1200,height:1600},deviceScaleFactor:1.5});
  p.on('pageerror',e=>console.error(e.message));
  await p.route(/^https?:/,r=>r.abort());
  await p.goto(pathToFileURL(path.resolve(html)).href+'#print');
  const n=await p.evaluate(()=>window.ready);
  if(!n)throw Error('未能载入报告');
  const issues=await p.evaluate(()=>{
   const errors=[];
   const pages=[...document.querySelectorAll('.page')];
   const finale=pages.at(-1);
   const wishes=[...finale.querySelectorAll('.wishList input[type=checkbox]')];
   const custom=finale.querySelector('.wishLine input');
   if(!finale.matches('.awards')||wishes.length!==6||wishes.some(e=>e.checked)||!custom||custom.value||custom.clientWidth<510)errors.push('新年许愿券须有六个未勾选的选项和一条空白横线');
   if(finale.querySelector('.stub b')?.textContent!==String(d.year+1))errors.push('许愿券年份错误');
   if(finale.querySelectorAll('.citation').length!==d.awards.length)errors.push('奖项数量异常');
   const nodes=[...document.querySelectorAll('.scrapItem')];
   if(nodes.length!==(d.showCollage?Object.keys(d.motifs).length:0)||document.querySelectorAll('.wordpage').length!==Number(d.showCollage))errors.push('母题拼贴数量异常');
   if(document.querySelectorAll('.station.on').length!==Object.values(d.motifs).flat().length)errors.push('书目关联数量异常');
   const selected=[...d.features,...d.materials].flatMap(f=>f.rows);
   for(const [sel,key] of [['.quote','quote'],['.remark>div','words']]){
    const expected=selected.map(r=>r[key]).filter(Boolean);
    const actual=[...document.querySelectorAll(sel)].map(e=>e.textContent);
    if(JSON.stringify(expected)!==JSON.stringify(actual))errors.push('引文不一致 '+key);
   }
   for(const [i,page] of pages.entries()){
    const origin=page.getBoundingClientRect();
    for(const e of page.querySelectorAll('.quote,.remark,.credit,.sources,.related,.coda,.bookline,.ledger,.summary,.scrapItem strong,.epigraph,.stamp,.shelf figure,.side,.bk,.mhead,.stats,.hero h1,.ticket,.wishList label,.bookCredit,.citation,.honors,.awardTitle')){
     const r=e.getBoundingClientRect();
     if(r.bottom>origin.top+1515||r.left<origin.left||r.right>origin.right+1||e.scrollWidth>e.clientWidth+5)errors.push((i+1)+' '+e.className+' 内容越界');
     if((e.matches('.sources,.coda'))&&Number(e.style.zoom||1)<.78)errors.push((i+1)+' 字号过小，减少选段或改选较短记录');
    }
   }
   return [...new Set(errors)]
  });
  if(issues.length)throw Error(issues.join('\n'));
  fs.mkdirSync(out,{recursive:true});
  for(let i=0;i<n;i++){
   const dest=path.join(out,String(i+1).padStart(2,'0')+'.png');
   await p.screenshot({path:dest});
   await p.evaluate(()=>document.querySelector('.page:not([hidden])').hidden=true);
  }
  console.log(n+' 张 PNG，1800 × 2400');
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e.message);process.exitCode=1});
