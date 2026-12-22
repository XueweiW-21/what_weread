function paper(){
 let c=document.createElement("canvas");c.width=c.height=800;
 let g=c.getContext('2d'),px=g.createImageData(800,800),a=px.data;
 let seed=2914417;
 const rn=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 for(let i=0;i<a.length;i+=4){
  let u=rn(),b=255-u*u*37-(u>.997?95:0);
  a[i]=b;a[i+1]=b-1;a[i+2]=b-4;a[i+3]=255;
 }
 g.putImageData(px,0,0);
 for(let i=0;i<610;i++){let x=rn()*800,y=rn()*800;g.beginPath();g.moveTo(x,y);g.lineTo(x-4+8*rn(),y+1+rn()*2);g.strokeStyle="rgba(80,40,0,0.12)";g.stroke()}
 document.body.style.setProperty('--texture','url('+c.toDataURL()+')');
}
paper()
const spark=(c='var(--accent)')=>'<svg class="spark" viewBox="0 0 48 48"><path fill="'+c+'" d="M24 0 L27 17 41 7 31 21 48 24 31 27 41 41 27 31 24 48 21 31 7 41 17 27 0 24 17 21 7 7 21 17Z"/></svg>';
function header(chapter,en,num){
 return '<div class="running"><div>'+spark()+'<b>同人作者读书特刊</b> &nbsp; '+d.year+'</div><div><em>'+en+'</em> / <b>'+chapter+'</b></div></div><div class="folio"><div>IN THE MARGINS &nbsp; / &nbsp; <b>年度阅读记录</b></div><div>'+spark()+'<em>'+num+'</em></div></div>'
}

const target=document.querySelector('#paper'),pad=n=>String(n).padStart(2,'0');
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;");
const md=s=>s.slice(5).replace('-','.');
const year=d.year,end=d.until,month=Number(end.slice(5,7)),lastDay=Number(end.slice(-2));
const sorted=d.books.map(b=>({...b,name:esc(b.name),author:esc(b.author)}))
  .sort((a,b)=>(a.finish||'9999').localeCompare(b.finish||'9999'));
const lookup=id=>sorted.find(b=>b.id===id);
const finished=sorted.filter(b=>b.finish.startsWith(year+'-'));
const cover=b=>b.image?'<img src="'+b.image+'" alt="'+b.name+'">':'<span class="subcover"><span>'+b.name+'</span></span>';
const duration=sec=>Math.floor(sec/3600)+'<small>小时</small>'+pad(Math.floor(sec%3600/60))+'<small>分</small>';
const total=Object.values(d.daily),complete=total.length===Math.round((Date.parse(end)-Date.parse(year+'-01-01'))/86400000)+1;
const days=Number.isInteger(d.totals.days)?d.totals.days:complete?total.filter(x=>x>0).length:null;
const seconds=Number.isInteger(d.totals.seconds)?d.totals.seconds:complete?total.reduce((a,b)=>a+b,0):null;
const byMonth=Array.from({length:12},(_,i)=>{
 const len=i+1<month?new Date(year,i+1,0).getDate():i+1===month?lastDay:0;
 const prefix=year+'-'+pad(i+1)+'-';
 const daily=Array.from({length:len},(_,k)=>d.daily[prefix+pad(k+1)]);
 return {daily,total:daily.length&&!daily.includes(undefined)?daily.reduce((a,b)=>a+b,0):null,done:finished.filter(b=>b.finish.startsWith(prefix))}
});
const words=Object.entries(d.motifs).map(([name,ids])=>({name:esc(name),ids,n:ids.length})).sort((a,b)=>b.n-a.n);
const related=sorted.filter(b=>words.some(w=>w.ids.includes(b.id)));
const mhead='<div class="mhead"><h1 class="heading">年度母题</h1><span class="english">Motifs.</span><div class="aside"><b>'+related.length+'</b> 本书　/　<b>'+words.length+'</b> 个母题<br>每个母题至少涉及两本书</div></div>';
const most=related.map(b=>[b,words.filter(w=>w.ids.includes(b.id)).length]).sort((a,b)=>b[1]-a[1])[0];
let serial=1;
const chapter=(name,en)=>header(name,en,pad(++serial));
function shelf(){
 const all=finished.length?finished:sorted;
 const n=all.length, rows=Math.max(1,Math.ceil(Math.sqrt(n/2.2)-.13)), h=954/rows;
 const cols=Math.ceil(n/rows),w=Math.min(270,1020/cols,h*.51);
 let start=0,wall='';
 for(let i=0;i<rows;i++){
  const length=Math.ceil((n-start)/(rows-i));
  const size=Math.min(n<=3?446:270,1010/length,h*(n<=3?.61:.51));
  wall+='<div class="shelf" style="height:'+h+'px;--sw:'+size+'px;--sh:'+size*1.42+'px;--foot:'+Math.min(72,h*.22)+'px">'+all.slice(start,start+length).map(b=>'<figure>'+cover(b)+'<figcaption>'+(finished.length?md(b.finish):'')+'</figcaption></figure>').join('')+'</div>';
  start+=length;
 }
 const stat=(n,label)=>'<div class="stat"><b>'+n+'</b><span>'+label+'</span></div>';
 const stats=[stat(n+'<small>本</small>',finished.length?'今年读完':'留有笔记')];
 if(seconds!=null)stats.push(stat(duration(seconds),'累计阅读时长'));
 if(days!=null)stats.push(stat(days+'<small>天</small>','阅读天数'));
 if(stats.length===1)stats.push(stat((d.counts.lines||0)+(d.counts.comments||0)+'<small>条</small>','划线与划线评'));
 const mast=year===2026?'<img class="mast" src="'+d.art.mast+'">':'<div class="year">'+year+spark('var(--gold)')+'</div>';
 return '<div class="page cover"><div class="kicker"><b>READING ANNUAL</b><i class="wing"></i><span>同人作者读书特刊</span><i class="wing"></i><b>'+year+' / '+pad(month)+' / '+pad(lastDay)+'</b></div>'+mast+'<div class="big">我的年度书架</div><div class="wall '+(n<4?'few':'')+'">'+wall+'</div><div class="stats">'+stats.join(spark('var(--teal)'))+'</div><div class="tail"><b>IN THE MARGINS</b>'+spark('var(--gold)')+'划线 '+(d.counts.lines||0)+' 条'+spark('var(--gold)')+'划线评 '+(d.counts.comments||0)+' 条'+spark('var(--gold)')+'截至 '+month+' 月 '+lastDay+' 日</div></div>'
}
const chartDays=Array.from({length:31},(_,i)=>'<span>'+([1,5,10,15,20,25,31].includes(i+1)?i+1:'')+'</span>').join('');

function calendarPage(){
 if(!finished.length&&!total.length)return '';
 const heat=n=>n==null?'x':n===0?0:n<900?1:n<1800?2:n<3600?3:4;
 const best=Math.max(...byMonth.map(m=>m.total));
 const lines=byMonth.map((m,i)=>{
 const dur=m.total==null?'—':duration(m.total).replaceAll('small','span').replace('小时','时');
 const covers=m.done.length>5?m.done.slice(0,4).map(cover).join('')+'<b>+'+(m.done.length-4)+'</b>':m.done.map(cover).join('');
 return '<div class="line"><div class="month '+(best&&m.total===best?'hot':'')+'">'+pad(i+1)+'</div><div class="week">'+m.daily.map(v=>'<i class="lev'+heat(v)+'"></i>').join('')+'</div><div class="tm">'+dur+'</div><div class="titles">'+(covers||'<i class="empty"></i>')+'</div></div>'
 }).join('');
 const spans=finished.filter(b=>b.start&&b.start<b.finish&&b.start.slice(0,7)!==b.finish.slice(0,7)).sort((a,b)=>(Date.parse(b.finish)-Date.parse(b.start))-(Date.parse(a.finish)-Date.parse(a.start))).slice(0,3);
 const strip=spans.length?'<div class="label">跨月阅读<small>开读 → 读完</small></div>'+spans.map(b=>'<div class="spanbook">《'+b.name+'》<time>'+(b.start.startsWith(year+'-')?md(b.start):b.start)+' → '+md(b.finish)+'</time></div>').join(''):'';
 return '<div class="page inside tempo">'+chapter('阅读轨迹','ALMANAC')+
 '<div class="toptime hline"><h1 class="heading">阅读轨迹</h1><div class="english">Reading<br>Calendar</div><div class="seal">'+spark()+'<span>阅读年历</span><b>'+md(end).replace('.','·')+'</b><span>统计截至此日</span>'+spark()+'</div></div>'+
 '<div class="ledger"><div class="line legend"><div>月</div><div class="dayindex">'+chartDays+'</div><div>阅读时长</div><div>当月读完</div></div>'+lines+'</div>'+
 '<div class="bottom">'+['未读','不足 15 分钟','15 至 29 分钟','30 至 59 分钟','1 小时及以上'].map((n,i)=>'<div><i class="lev'+i+'"></i>'+n+'</div>').join('')+(!complete?'<div><i class="levx"></i>缺记录</div>':'')+'</div>'+
 '<div class="spans">'+strip+'</div><div class="summary">'+(days!=null?'<div>读了 <b>'+days+'</b> 天</div>':'')+spark()+(seconds!=null?'<div>累计 <b>'+Math.floor(seconds/3600)+'</b> 小时 <b>'+Math.floor(seconds%3600/60)+'</b> 分</div>':'')+spark()+'<div>读完 <b>'+finished.length+'</b> 本</div></div></div>'
}

const themes=['#192925,#efb532,wild heavy rough dots','#f4ead2,#192925,glow rough','#192925,transparent,shade','#b5311d,transparent,edge','#086759,transparent,sealcut','#f4ead2,#086759,heavy rough','#192925,transparent,edge','#f4ead2,#ca3922,rough heavy','#192925,#efb532,dots','#192925,transparent,edge','#192925,#efb532,rough','#f4ead2,#192925,heavy','#086759,transparent,edge','#f4ead2,#b5311d,heavy','#192925,transparent,shade','#192925,#efb532,dots heavy','#f4ead2,#086759,rough','#b5311d,transparent,edge','#192925,#efb532,rough'];
const sup=w=>'<sup>'+w.n+'<small>本</small></sup>';
function stripe(parts,base,weight,dense){
 return '<div class="stripe" style="--weight:'+weight+'">'+parts.map((w,i)=>{
  const pos=base+i,[fg,bg,style]=themes[pos%themes.length].split(',');
  const angle=[2,-2,-4,1,-7,-3,3,-2,2,3,-2,2,-3,-2,1,3,-2,3,-2][pos%19];
  const width=dense?mass(w):(.95+Math.max(0,w.name.length-2)*.29)*(pos==0?.94:pos==1?1.12:pos==4?.91:1);
  return '<div class="slot scrapItem '+style+'" data-motif="'+w.name+'" style="--fg:'+fg+';--bg:'+bg+';--width:'+width+';--angle:'+angle+'deg"><strong>'+w.name+'</strong>'+sup(w)+(style.includes('glow')?spark('var(--butter)')+spark('var(--paper)'):'')+'</div>'
 }).join('')+'</div>';
}
function mass(w){return Array.from(w.name).length+1.1}
function groups(items){
 const n=items.length;
 if(n>19){
  // Balance total text width per line. Earlier, larger motifs get fewer neighbours.
  let sum=items.reduce((acc,w)=>acc+mass(w),0), start=0;
  const lines=Math.min(n,Math.round(Math.sqrt(sum*.48)));
  const result=[];
  for(let row=0;row<lines;row++){
   const left=lines-row;
   const goal=sum/left*(row===0?.81:row===1?.93:1);
   let end=start+1, used=mass(items[start]);
   while(end<n-left+1 && (left===1||used+mass(items[end])/2<=goal)){
    used+=mass(items[end++]);
   }
   result.push(end-start);start=end;sum-=used;
  }
  return result;
 }
 const rows=[[],[1],[2],[3],[2,2],[2,3],[3,3],[2,2,3],[2,3,3],[2,3,4],[3,3,4],[2,3,3,3],[2,3,3,4],[2,3,4,4],[3,3,4,4],[3,4,4,4],[4,4,4,4],[2,3,4,4,4],[3,3,4,4,4],[3,4,4,4,4]];
 return rows[n]
}
function finishStamp(b){
 return b.finish?(b.finish.startsWith(year+'-')?md(b.finish):b.finish.slice(0,4)):(b.unfinished?'未读完':'—');
}
function poster(words){
 const [a,b,...rest]=words, n=words.length;
 const books=sorted.filter(book=>a.ids.includes(book.id)), covers=books.slice(0,5).map(cover).join('');
 const mini=n>=2&&n<=5;
 const leadHt=n>60?198:n>21?253:n<=5?413:n>=19?327:365;
 const top='<div class="lead" style="--lead:'+leadHt+'px"><div class="eyeSun"></div><img src="'+d.art.eye+'" class="eye"><div class="emblem scrapItem" data-motif="'+a.name+'"><strong>'+a.name+'</strong><div class="tab"><b><i>'+a.n+'</i> 本</b>'+((mini||n===1)?'':'<span>'+covers+'</span>')+'</div></div>'+
 (b?'<div class="tape scrapItem" data-motif="'+b.name+'"><strong>'+b.name+'</strong>'+sup(b)+'</div>':'')+'</div>';
 let layers='';
 if(mini)layers='<div class="mini" style="--ht:'+(n==2?642:n<=4?362:297)+'px"><b>'+a.name+'书目</b>'+books.slice(0,5).map((v,i)=>cover(v).replace('<img','<img style="--angle:'+[-4,3,-2,4,-1][i]+'deg"')).join('')+'</div>';
 if(n<=2)layers=books.slice(0,5).map(v=>'<div class="ribbon">'+cover(v)+'<span>《'+v.name+'》</span><b>'+v.author+'</b><time>'+finishStamp(v)+'</time></div>').join('');
 let off=0;
 const rows=groups(rest), dense=n>21;
 for (const size of rows){
  layers+=stripe(rest.slice(off,off+size),off,dense?(off===0?1.18:1):[0,2,1.48,1.09,.91][size],dense);
  off+=size
 }
 const label='母题拼贴',head=mhead;
 return '<div class="page inside wordpage '+(dense?'packed'+(n>60?' tight':''):n>=19?'compact':'')+'">'+chapter(label,'INDEX')+head+'<div style="--unit:'+Math.min(30,Math.floor(190/Math.max(rows.length,1)))+'px" class="board '+(n===1?"solo":n===2?"duo":"")+'">'+top+layers+'</div><div class="stamp boardend">'+'<p>关联书籍最多的母题　<strong>'+a.name+'</strong></p>'+spark()+'<p>《'+most[0].name+'》涉及 <strong>'+most[1]+'</strong> 个母题</p></div></div>'
}
function fit(){
 for(const e of document.querySelectorAll('.slot,.tape,.emblem')){
  const s=e.querySelector('strong'),size=parseFloat(getComputedStyle(s).fontSize);
  const tiny=e.matches('.packed .slot');
  const mod=tiny?.96:e.classList.contains("tape")?.77:e.classList.contains('glow')?.73:e.classList.contains('sealcut')?.71:.91;
  const maxH=e.classList.contains('emblem')?(e.closest('.packed')?e.clientHeight-e.querySelector('.tab').offsetHeight-7: e.clientHeight-90):e.clientHeight*.90;
  const avail=e.clientWidth*mod-(e.querySelector('sup')?.offsetWidth||0)-(tiny?5:12);
  const hero=e.matches('.packed .emblem');
  const fs=Math.floor(size*Math.min((hero?e.clientWidth-178:avail)/s.offsetWidth,(hero?e.clientHeight*.77:maxH)/s.offsetHeight));
  s.style.fontSize=fs+'px';
  if(e.classList.contains('slot'))s.style.setProperty('--stretch',Math.min(1.28,maxH/s.offsetHeight))
 }
}

const colors=['#ac261b','#c84e2b','#006658','#163f68','#a22c31','#006658','#892c41','#a14622','#995332','#1d615e','#1f425e','#136b5c','#48375a','#ae2d24','#1b5d65'];
function matrix(){
 let result='';
 const panels=[];
 const cols=Math.ceil(words.length/17);
 for(let x=0;x<cols;x++){
  const batch=words.slice(Math.round(x*words.length/cols),Math.round((x+1)*words.length/cols));
  const relevant=related.filter(b=>batch.some(w=>w.ids.includes(b.id)));
  const rows=Math.ceil(relevant.length/16);
  for(let y=0;y<rows;y++){
   const list=relevant.slice(Math.round(y*relevant.length/rows),Math.round((y+1)*relevant.length/rows));
   panels.push({batch,list});
  }
 }
 for(const [page,{batch,list}] of panels.entries()){
  const height=Math.min(300,Math.floor(980/list.length));
  const heading=batch.map((w,j)=>'<div class="mname" style="--c:'+colors[j%colors.length]+'"><span>'+w.name+'</span><b>'+w.n+'</b></div>').join('');
  const body=list.map((b,i)=>{
   const cells=batch.map((w,j)=>{
    const hits=w.ids.map(id=>related.findIndex(v=>v.id===id)),first=Math.min(...hits),last=Math.max(...hits),r=related.indexOf(b);
    return '<div class="station '+(w.ids.includes(b.id)?'on':'')+'" style="--c:'+(r<first||r>last?'transparent':colors[j%colors.length])+';--t:'+(r===first?'50%':'-1px')+';--b:'+(r===last?'50%':'-1px')+'"></div>'
   }).join('');
   const stamp=finishStamp(b);
   return '<div class="bookline" style="height:'+height+'px"><div class="bk"><time class="'+(b.finish?'':'pending')+'">'+stamp+'</time>'+cover(b)+'<span class="bookname">'+b.name+'</span></div>'+cells+'</div>'
  }).join('');
  result+='<div class="page inside map">'+chapter('母题关系图','INDEX')+mhead+'<div class="table '+(list.length<6?'few':'')+'" style="--cols:'+batch.length+'"><div class="crosshead"><div class="caption"><span>读完日期　书名</span><br>每列数字为关联书籍数</div>'+heading+'</div>'+body+'</div><div class="stamp"><p>每个圆点对应一本书中的一个母题。</p>'+spark()+'<p>'+(panels.length>1?'索引 '+(page+1)+' / '+panels.length:'《'+most[0].name+'》关联了 <strong>'+most[1]+'</strong> 个母题。')+'</p></div></div>'
 }
 return result
}
function excerpt(r){
 return '<div class="quote">'+esc(r.quote)+'</div>'+(r.words?'<div class="remark"><label>我的批注</label><div>'+esc(r.words)+'</div></div>':'')
}
// Two small print illustrations built from ink shapes, dots and cut paper.
function printArt(scene){
 const ink='#182822';
 if(scene==='impact'){
  const pieces=Array.from({length:38},(_,i)=>{
   const a=2*Math.PI*i/38,r=76+(i*137%215),s=12+i*17%42;
   return '<path transform="translate('+(365+1.06*r*Math.cos(a))+' '+(170+.57*r*Math.sin(a))+') rotate('+(i*360/38)+')" fill="'+(i%4===2?'url(#screen)':i%5===0?'#ad261c':ink)+'" d="M0 0 L'+(s*1.7)+' -'+s+' L'+(s*2+8)+' -4 L'+s+' '+(s*.18)+'Z"/>'
  }).join('');
  return '<svg viewBox="0 0 700 350"><defs><pattern id="screen" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="2.6" fill="#191918"/></pattern></defs><circle cx="363" cy="180" r="147" fill="url(#screen)"/><path d="M67 340L322 147L294 228L629 0L389 194L427 116L126 346Z" fill="#f9eed9"/>'+pieces+'<path fill="#cb3221" d="M127 347L361 123L344 173L577 9L327 253L342 199Z"/></svg>';
 }
 let city='';
 for(let i=0;i<14;i++){
  const x=i*45,h=45+(i*71)%115;
  let lights='';
  for(let j=0;j<h/18-1;j++)for(let k=0;k<3;k++){
   if((i*5+j*3+k*11)%7<3)lights+='<rect x="'+(x+6+k*13)+'" y="'+(289-h+18*j)+'" width="7" height="10" fill="'+((i+k+j)%3?'#eddbc1':'#ebaf30')+'"/>'
  }
  city+='<path fill="'+(i%3?'#152f2d':'#284845')+'" d="M'+x+' 291v-'+h+'h47v'+h+'Z"/>'+lights
 }
 return '<svg viewBox="0 0 620 300"><defs><pattern id="mist" width="5" height="5" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.8" fill="#223e38"/></pattern></defs><path d="M0 241L0 108L124 75L156 88L213 53L304 42L324 50L475 20L495 26L624 0V285H0Z" fill="url(#mist)"/><circle cx="423" cy="130" r="95" fill="#eab532"/><path d="M0 198L220 86L310 130L389 121L520 68L620 139V280H0Z" fill="#749488"/><path d="M0 101 Q195 206 338 77T692 10M0 97Q201 194 340 75T665 14M140 80v176m-21-162h50" fill="none" stroke="#21211e" stroke-width="3"/>'+city+'</svg>'
}
function feature(f){
 const fate=f.name==='命运',label=esc(f.name),title=esc(f.title||({命运:'Fate.',善恶:'Good & Evil.'}[f.name]||'Motif.'));
 const gaze=f.name==='凝视',smash=f.name==='暴力';
 const artwork=smash?printArt('impact'):'<img src="'+(gaze?d.art.eye:fate?d.art.art:d.art.janus)+'">';
 const rows=f.rows.map(r=>{
  const b=lookup(r.book);
  return '<section class="source"><div class="credit"><span class="date">'+md(r.date)+'</span><b>《'+b.name+'》</b><span>'+b.author+'</span><span class="ch">'+esc(r.ch)+'</span></div>'+excerpt(r)+'</section>'
 }).join('');
 const extra=related.filter(b=>d.motifs[f.name].includes(b.id)&&!f.rows.some(r=>r.book===b.id));
 const more=extra.length?'<div class="related"><b>同一母题</b>'+extra.slice(0,3).map(b=>'<span>'+cover(b)+'《'+b.name+'》'+(extra.length<=2?'<em>'+b.author+'</em>':'')+'</span>').join('')+(extra.length>3?'等 '+extra.length+' 本':'')+'</div>':'';
 const quote=f.text?'<div class="epigraph"><span>'+esc(f.text)+'</span><cite>'+esc(f.credit)+'</cite></div>':'';
 return '<div class="page inside fate '+(fate?'destiny':'good')+(gaze?' watching':smash?' impact':'')+(quote?'':' plain')+'">'+chapter('年度母题','MOTIF')+'<div class="guide"></div><div class="sun"></div><div class="spot">'+artwork+'</div><h1>'+label+'</h1><div class="latin">'+title+'</div>'+quote+'<div class="sources">'+rows+more+'</div></div>'
}
function collection(m){
 const name=esc(m.name).replace(/^素材集·/,'').replace('·','<br>');
 const scene=m.name.includes('环境')||m.name.includes('氛围');
 const art=scene?printArt('city'):'<img src="'+d.art.art+'">';
 return '<div class="page inside gesture '+(scene?'city':'')+'">' +chapter('年度素材集','COLLECTION')+'<div class="hero"><h1>'+name+'</h1><div class="latin">Collected Details.</div><div class="strip"></div><div class="spot">'+art+'</div></div><div class="coda">'+m.rows.map((r,i)=>{
  const b=lookup(r.book);
  return '<section class="item"><div class="side"><div class="index"><i>'+pad(i+1)+'</i> / '+md(r.date)+'</div><b>《'+b.name+'》</b><div>'+b.author+'</div><div>'+esc(r.ch)+'</div></div><div>'+excerpt(r)+'</div></section>'
 }).join('')+'</div></div>'
}
function prizeArt(){
 return '<div class="inkDisc"></div><div class="trophyClip"><img class="prizeArt" src="'+d.art.trophy+'" alt=""></div>';
}
function awardsPage(){
 const grouped=new Map();
 for(const a of d.awards){
  if(!grouped.has(a.book))grouped.set(a.book,[]);
  grouped.get(a.book).push(a)
 }
 const rows=[...grouped].map(([id,prizes])=>{
  const b=lookup(id);
  const citations=prizes.map(a=>'<div class="citation"><strong>'+esc(a.label)+'</strong><span>'+esc(a.reason)+(a.tied>1?' · 并列':'')+'</span></div>').join('');
  return '<div class="winner"><div class="winningBook">'+cover(b)+'</div><div class="bookCredit"><b>《'+b.name+'》</b><small>'+b.author+'</small></div><div class="honors">'+citations+'</div></div>'
 }).join('');
 const bill='<div class="awardsList count'+grouped.size+'">'+(rows||'<div class="emptyAward">本届奖项空缺</div>')+'</div>';
 const wishes=['读完一本搁置的书','写完一篇惦记很久的文','用上攒了很久的素材','填完一个旧坑','开一个新坑','随缘，开心就好'];
 const next='<section class="ticket" aria-label="新年许愿券"><div class="stub">'+spark('currentColor')+'<b>'+String(year+1).slice(0,2)+'<br>'+String(year+1).slice(2)+'</b><i>WISH PASS</i>'+spark('currentColor')+'</div><div class="entry"><div class="wishTitle"><b>新年许愿券</b><i>Make a Wish!</i></div><div class="wishList">'+wishes.map(s=>'<label><input type="checkbox" autocomplete="off">'+s+'</label>').join('')+'</div><label class="wishLine">还想<input type="text" aria-label="自填愿望" maxlength="20" autocomplete="off"></label></div></section>';
 return '<div class="page inside awards">'+chapter('年度私人文学奖','FINALE')+'<div class="awardTitle">'+prizeArt()+'<h1>私人<br>文学奖</h1><div class="awardLatin">Literary<br>Awards.</div></div>'+bill+next+'</div>'
}
function layout(){
 fit();
 for(const e of target.querySelectorAll('.credit,.related,.epigraph,.spanbook,.stamp,.bk,.ribbon,.stat,.gesture h1,.fate h1,.latin,.mname span,.subcover,.side b,.bookCredit b,.bookCredit small')){
  const cap=e.matches('.fate h1,.fate .latin')?380:e.matches('.gesture h1')?550:e.matches('.mname span')?45:e.clientWidth;
  const maxH=e.matches('.mname span')?95:e.matches('.gesture h1')?250:e.clientHeight;
  for(let n=parseInt(getComputedStyle(e).fontSize);n>12&&(e.scrollWidth>cap+1||e.scrollHeight>maxH+1);){
   e.style.fontSize=(--n)+'px';
   for(const t of e.querySelectorAll('b,span,cite,em,p'))t.style.fontSize='inherit';
  }
 }
 for(const e of target.querySelectorAll('.sources,.coda')){
  const room=1508-e.offsetTop;
  if(e.offsetHeight<room*.72)e.classList.add('roomy');
  if(e.offsetHeight>room)e.style.zoom=room/e.offsetHeight;
 }
}
target.innerHTML=shelf()+calendarPage()+(d.showCollage?poster(words):'')+(words.length?matrix():'')+d.features.map(feature).join('')+d.materials.map(collection).join('')+awardsPage();
window.ready=(async()=>{
 await Promise.all([...document.images].map(i=>i.decode()));
 await document.fonts.ready;layout();
 const pages=[...target.children];
 function resize(){
  target.style.zoom=Math.min(1,window.innerWidth/1200);
 }
 if(location.hash!=='#print'){resize();window.addEventListener('resize',resize)}
 return pages.length;
})();
