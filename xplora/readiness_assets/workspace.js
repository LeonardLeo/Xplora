(()=>{"use strict";
const data=JSON.parse(document.getElementById("report-data").textContent);
const root=document.getElementById("workspace");
const readiness=true;root.dataset.product=readiness?"readiness":"eda";
let complete=null;
function reportData(){if(complete===null)complete=JSON.parse(document.getElementById("complete-report").textContent);return complete}function reportPairs(d){return d.pair_source==="correlations"?reportData().correlations:d.pairs??[]}
// Report-local state; never stored in browser storage.
const widgetStates=new WeakMap();
function saved(d,defaults){if(!widgetStates.has(d))widgetStates.set(d,defaults);return widgetStates.get(d)}
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=String(text);return n};
const btn=(text,fn)=>{const n=el("button","",text);n.type="button";n.addEventListener("click",fn);return n};
const ctrl=(label,node,cls="")=>{const wrap=el("label","control "+cls);wrap.append(el("span","",label),node);return wrap};
const searchBox=(placeholder)=>{const n=el("input");n.type="search";n.placeholder=placeholder;return n};
const select=(options,value)=>{const n=el("select");options.forEach(([v,t])=>{const o=el("option","",t);o.value=v;n.append(o)});n.value=value;return n};
const num=v=>typeof v==="number"?v.toLocaleString("en-GB"):String(v??"N/A");
const download=(name,content,type)=>{const url=URL.createObjectURL(new Blob([content],{type}));const a=el("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)};
const csvCell=v=>{let s=String(v??"");if(/^\s*[=+\-@\t\r]/.test(s)&&!/^[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?%?$/i.test(s.trim()))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'};
const frame=()=>{const x=el("div","table-frame");x.tabIndex=0;x.setAttribute("role","region");x.setAttribute("aria-label","Scrollable table");return x};
function pager(host,total,state,render){
 host.replaceChildren();
 const pages=Math.max(1,Math.ceil(total/state.size));state.page=Math.min(pages,Math.max(1,state.page));
 const start=(state.page-1)*state.size;
 const range=el("span","range",total?("Showing "+num(start+1)+"–"+num(Math.min(start+state.size,total))+" of "+num(total)):"No matching results");
 range.setAttribute("role","status");host.append(range);
 const go=(p,label)=>{state.page=p;render();const target=[...host.querySelectorAll("button")].find(n=>n.textContent===label&&!n.disabled);(target||host.querySelector("input"))?.focus({preventScroll:true})};
 const first=btn("First",()=>go(1,"First")),prev=btn("Previous",()=>go(state.page-1,"Previous")),next=btn("Next",()=>go(state.page+1,"Next")),last=btn("Last",()=>go(pages,"Last"));
 first.disabled=prev.disabled=state.page===1;next.disabled=last.disabled=state.page===pages;
 const jump=el("input");jump.type="number";jump.min=1;jump.max=pages;jump.value=state.page;jump.setAttribute("aria-label","Page number");jump.addEventListener("change",()=>{const p=Number(jump.value);if(Number.isInteger(p)&&p>=1&&p<=pages)go(p);else jump.value=state.page});
 host.append(first,prev,jump,el("span","hint","of "+num(pages)),next,last);
 return start;
}
function comparable(x){const s=x.trim().replace(/,/g,"");if(/^[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?%?$/i.test(s))return Number(s.replace("%",""))/(s.endsWith("%")?100:1);return null}
function smallEvidenceTable(host,d){
 const box=frame(),table=el("table"),head=el("thead"),hr=el("tr"),body=el("tbody");
 d.columns.forEach(name=>{const th=el("th","",name);th.scope="col";hr.append(th)});
 head.append(hr);table.append(head,body);
 for(const row of d.rows){const tr=el("tr");row.forEach((value,i)=>{const td=el("td","",value);if(d.columns[i]==="Outcome"){td.classList.add("outcome-cell");td.dataset.outcome=value.toLowerCase()}tr.append(td)});body.append(tr)}
 box.append(table);host.append(box);
 if(!d.rows.length){host.append(el("p","empty","No recorded rows."));return}
 const tools=el("div","compact-evidence-tools");
 tools.append(el("span","hint",num(d.rows.length)+" recorded "+(d.rows.length===1?"row":"rows")),btn("Export table CSV",()=>download("xplora-evidence.csv",[d.columns.map(csvCell).join(","),...d.rows.map(row=>row.map(csvCell).join(","))].join("\r\n"),"text/csv;charset=utf-8")));
 host.append(tools);
}
function tableWidget(host,d){
 if(d.rows.length<=5&&d.columns.length<=6&&!d.correlation_filters){smallEvidenceTable(host,d);return}

 const narrow=window.innerWidth<=760, state=saved(d,{page:1,size:narrow?5:10}), toolbar=el("div","toolbar"), box=frame(), foot=el("div","pager"), q=searchBox("Search all columns…");
 const sizes=select([5,10,25,50,100].map(n=>[n,n]),state.size);
 let sort=-1,dir=1,visible=new Set(d.columns.map((_,i)=>i).slice(0,6)),filtered=d.rows;
 const outcome=d.columns.indexOf("Outcome"),coefficient=d.columns.indexOf("Coefficient");
 if(narrow&&outcome>=0)visible=new Set([0,outcome,d.columns.indexOf("Observed"),d.columns.indexOf("Limit")].filter(i=>i>=0));
 else if(narrow&&d.correlation_filters)visible=new Set([0,1,coefficient,4]);
 else if(narrow)visible=new Set(d.columns.map((_,i)=>i).slice(0,4));
 let cards=narrow&&d.columns.length>2;
 if(state.visible){visible=new Set(state.visible);cards=state.cards;sort=state.sort;dir=state.dir;q.value=state.query}
 const picker=el("details","picker"), summary=el("summary","","Columns"), checks=el("div","picker-body");
 picker.append(summary,checks);
 d.columns.forEach((c,i)=>{const cb=el("input");cb.type="checkbox";cb.checked=visible.has(i);cb.disabled=i===0;cb.addEventListener("change",()=>{cb.checked?visible.add(i):visible.delete(i);render()});const l=el("label");l.append(cb,el("span","",c));checks.append(l)});
 const compact=d.columns.length<=2&&d.rows.length<=25&&!d.correlation_filters;
 const method=select([["","All methods"],...[...new Set(d.rows.map(r=>r[2]))].filter(Boolean).map(v=>[v,v])],"");
 const minStrength=el("input"),minSupport=el("input");
 minStrength.type="number";minStrength.min=0;minStrength.max=1;minStrength.step=.1;minStrength.value=0;
 minSupport.type="number";minSupport.min=0;minSupport.value=state.minSupport??0;
 method.value=state.method??"";minStrength.value=state.minStrength??0;
 const exportBtn=btn("Export filtered CSV",()=>{const cols=[...visible].sort((a,b)=>a-b);download("xplora-filtered.csv",[cols.map(i=>csvCell(d.columns[i])).join(","),...filtered.map(r=>cols.map(i=>csvCell(r[i])).join(","))].join("\r\n"),"text/csv;charset=utf-8")});
 const options=el("div","tool-options"),advanced=el("details","advanced-controls");
 const sortBy=select([["-1","Original order"],...d.columns.map((c,i)=>[String(i),c])],"-1"),direction=select([["1","Ascending"],["-1","Descending"]],"1");
 sortBy.addEventListener("change",()=>{sort=Number(sortBy.value);state.page=1;render()});direction.addEventListener("change",()=>{dir=Number(direction.value);state.page=1;render()});
 sortBy.value=String(sort);direction.value=String(dir);
 advanced.open=state.advanced??!narrow;advanced.addEventListener("toggle",()=>{state.advanced=advanced.open});picker.open=state.picker??false;picker.addEventListener("toggle",()=>{state.picker=picker.open});advanced.append(el("summary","","Filters & display"),options);
 if(!compact)toolbar.append(ctrl("Search",q,"search"));
 if(!compact)options.append(ctrl("Rows per page",sizes),ctrl("Sort by",sortBy),ctrl("Direction",direction));
 if(d.columns.length>2){options.append(picker);const view=btn(cards?"Table view":"Card view",()=>{cards=!cards;view.textContent=cards?"Table view":"Card view";render()});options.append(view)}
 if(d.correlation_filters)options.append(ctrl("Method filter",method),ctrl("Minimum |r|",minStrength),ctrl("Minimum paired rows",minSupport));
 options.append(exportBtn);
 if(compact)toolbar.append(exportBtn);else if(narrow)toolbar.append(advanced);else toolbar.append(...Array.from(options.children));
 const topPager=el("div","quick-pager");host.append(toolbar,topPager,box,foot);
 function render(){
  Object.assign(state,{query:q.value,visible:[...visible],cards,sort,dir,method:method.value,minStrength:minStrength.value,minSupport:minSupport.value});
  const query=q.value.trim().toLowerCase();filtered=query?d.rows.filter(r=>r.some(c=>c.toLowerCase().includes(query))):d.rows.slice();
  if(d.correlation_filters)filtered=filtered.filter(r=>(!method.value||r[2]===method.value)&&(r[3]==="N/A"?Number(minStrength.value)===0:Math.abs(Number(r[3]))>=Number(minStrength.value))&&Number(r[4])>=Number(minSupport.value));
  foot.hidden=filtered.length<=state.size;
  if(sort>=0)filtered.sort((a,b)=>{const x=comparable(a[sort]),y=comparable(b[sort]);return dir*(x!==null&&y!==null?x-y:a[sort].localeCompare(b[sort],undefined,{numeric:true}))});
  const start=pager(foot,filtered.length,state,render),cols=[...visible].sort((a,b)=>a-b);
  topPager.hidden=filtered.length<=state.size;topPager.replaceChildren(el("span","hint",filtered.length?num(start+1)+"–"+num(Math.min(start+state.size,filtered.length))+" of "+num(filtered.length):"No matches"));
  const prevTop=btn("‹ Previous page",()=>{state.page--;render()}),nextTop=btn("Next page ›",()=>{state.page++;render()});prevTop.disabled=state.page===1;nextTop.disabled=start+state.size>=filtered.length;topPager.append(prevTop,nextTop);
  if(cards){const cardsHost=el("div","card-results");filtered.slice(start,start+state.size).forEach(r=>{const card=el("article","result-card"),heading=el("h3","",r[cols[0]]);card.append(heading);const dl=el("dl");cols.slice(1).forEach(i=>{dl.append(el("dt","",d.columns[i]),el("dd","",r[i]))});card.append(dl);cardsHost.append(card)});box.replaceChildren(cardsHost);box.classList.add("card-frame");if(!filtered.length)box.append(el("p","empty","No rows match your search."));return}
  box.classList.remove("card-frame");const table=el("table"),head=el("thead"),tr=el("tr"),body=el("tbody");
  cols.forEach(i=>{const th=el("th");th.scope="col";if(sort===i)th.setAttribute("aria-sort",dir===1?"ascending":"descending");th.append(btn(d.columns[i]+(sort===i?(dir===1?" ↑":" ↓"):""),()=>{dir=sort===i?-dir:1;sort=i;sortBy.value=String(i);direction.value=String(dir);state.page=1;render()}));tr.append(th)});
  head.append(tr);table.append(head,body);
  filtered.slice(start,start+state.size).forEach(r=>{const row=el("tr");cols.forEach(i=>{const cell=el("td","",r[i]);cell.title=r[i];if(d.columns[i]==="Outcome"){cell.classList.add("outcome-cell");cell.dataset.outcome=r[i].toLowerCase()}row.append(cell)});body.append(row)});
  box.replaceChildren(table);if(!filtered.length)box.append(el("p","empty","No rows match your search."));
 }
 q.addEventListener("input",()=>{state.page=1;render()});sizes.addEventListener("change",()=>{state.size=Number(sizes.value);state.page=1;render()});[method,minStrength,minSupport].forEach(n=>n.addEventListener("change",()=>{state.page=1;render()}));render();
}
function compactNumber(v){return typeof v==="number"&&Number.isFinite(v)?Number(v.toPrecision(6)).toLocaleString("en-GB",{maximumSignificantDigits:6}):"N/A"}
function chartSvg(tag,attrs={},text){const n=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=text;return n}
function histogramView(name,info){const hist=info?.histogram;if(!hist?.counts?.length)return null;
 const counts=hist.counts,edges=hist.edges,max=Math.max(1,...counts),width=760,height=265,chart=chartSvg("svg",{viewBox:"0 0 760 265",role:"img","aria-label":"Histogram of "+name+" with "+counts.length+" bins"});
 chart.classList.add("histogram-svg");const x0=52,y0=215,w=680,h=178,bin=w/counts.length;
 const y=v=>y0-v/max*h;
 for(let i=0;i<=4;i++){const v=Math.round(max*i/4);chart.append(chartSvg("line",{x1:x0,y1:y(v),x2:x0+w,y2:y(v),class:"chart-grid"}),chartSvg("text",{x:x0-9,y:y(v)+4,"text-anchor":"end",class:"axis-label"},v))}
 chart.append(chartSvg("text",{x:x0,y:19,class:"axis-label"},"Observations"));
 counts.forEach((count,i)=>{const rect=chartSvg("rect",{x:x0+i*bin+1,y:y(count),width:Math.max(1,bin-2),height:Math.max(0,y0-y(count)),class:"histogram-bin"});rect.append(chartSvg("title",{},compactNumber(edges[i])+" to "+compactNumber(edges[i+1])+": "+num(count)));chart.append(rect);if(count)chart.append(chartSvg("text",{x:x0+(i+.5)*bin,y:y(count)-5,"text-anchor":"middle",class:"bin-label"},count))});
 [0,Math.floor(counts.length/2),counts.length].forEach(i=>chart.append(chartSvg("text",{x:x0+i*bin,y:236,"text-anchor":i===0?"start":i===counts.length?"end":"middle",class:"axis-label"},compactNumber(edges[i]))));chart.append(chartSvg("text",{x:x0+w/2,y:259,"text-anchor":"middle",class:"axis-label"},name));
 const wrap=el("div","histogram-wrap"),header=el("div","chart-header");header.append(el("h4","","Frequency distribution"),el("span","hint",num(counts.reduce((a,b)=>a+b,0))+" finite observations · "+counts.length+" bins"));wrap.append(header,chart);
 const details=el("details","chart-data");details.append(el("summary","","Exact bin counts"));const tab=el("table"),head=el("thead"),tr=el("tr");["Lower edge","Upper edge","Count"].forEach(label=>{const th=el("th","",label);th.scope="col";tr.append(th)});head.append(tr);tab.append(head);const body=el("tbody");counts.forEach((count,i)=>{const row=el("tr");[compactNumber(edges[i]),compactNumber(edges[i+1]),num(count)].forEach(v=>row.append(el("td","",v)));body.append(row)});tab.append(body);details.append(tab);wrap.append(details);return wrap}
function quartileView(groups,selected,field){const rows=[...selected].map(i=>{const g=groups[i],f=g.fields.find(x=>x.column===field);return {label:String(g.value??g.group),f}}).filter(r=>[r.f?.q1,r.f?.median,r.f?.q3].every(v=>typeof v==="number"&&Number.isFinite(v)));
 if(!rows.length)return null;const lo=Math.min(...rows.map(r=>r.f.q1)),hi=Math.max(...rows.map(r=>r.f.q3)),pad=(hi-lo)*.08||Math.max(1,Math.abs(lo)*.08),min=lo-pad,max=hi+pad;const chart=chartSvg("svg",{viewBox:"0 0 760 "+(65+rows.length*44),role:"img","aria-label":"Median and interquartile range of "+field+" by selected group"}),x=v=>154+(v-min)/(max-min)*550;
 chart.classList.add("quartile-svg");for(let i=0;i<=4;i++){const v=min+(max-min)*i/4;chart.append(chartSvg("line",{x1:x(v),x2:x(v),y1:9,y2:rows.length*44+10,class:"chart-grid"}),chartSvg("text",{x:x(v),y:rows.length*44+31,"text-anchor":"middle",class:"axis-label"},compactNumber(v)))}
 rows.forEach(({label,f},i)=>{const y=30+i*44;const name=chartSvg("text",{x:7,y:y+4,class:"axis-label"},label.length>19?label.slice(0,18)+"…":label);name.append(chartSvg("title",{},label));const range=chartSvg("line",{x1:x(f.q1),x2:x(f.q3),y1:y,y2:y,stroke:"#50649d","stroke-width":8,"stroke-linecap":"round"});range.append(chartSvg("title",{},label+": Q1 "+compactNumber(f.q1)+", Q3 "+compactNumber(f.q3)));const dot=chartSvg("circle",{cx:x(f.median),cy:y,r:6,fill:"#bd6537",stroke:"#fff","stroke-width":1.5});dot.append(chartSvg("title",{},"Median "+compactNumber(f.median)));chart.append(name,range,dot)});const panel=el("div","quartile-wrap");panel.append(el("h3","","Median and middle 50%"),el("p","hint","Line = first to third quartile; dot = median. Shared scale for selected groups."),chart);return panel}

function catalogue(host,d){
 const state=saved(d,{page:1,size:window.innerWidth<=760?5:10}),q=searchBox("Find a field or result…"),sizes=select([5,10,25,50,100].map(n=>[n,n]),state.size),toolbar=el("div","toolbar"),list=el("div","catalogue"),footer=el("div","pager"),detail=el("div","detailview");
 detail.hidden=true;let selected=state.selected??null;
 const isFields=d.items.some(v=>v.kind!==undefined),type=select([["","All types"],...[...new Set(d.items.map(v=>v.kind).filter(Boolean))].sort().map(v=>[v,v])],""),order=select([["original","Original order"],["name","Field name"],["missing","Missingness ↓"],["distinct","Distinct values ↓"]],"original");
 q.value=state.query??"";type.value=state.type??"";order.value=state.order??"original";
 toolbar.append(ctrl("Search",q,"search"));if(isFields)toolbar.append(ctrl("Data type",type),ctrl("Sort by",order));toolbar.append(ctrl("Items per page",sizes));host.append(toolbar,list,footer,detail);
 function render(){
  Object.assign(state,{query:q.value,type:type.value,order:order.value,selected});
  const query=q.value.trim().toLowerCase(),items=d.items.map((v,i)=>({v,i})).filter(x=>(x.v.label+" "+(x.v.meta||"")).toLowerCase().includes(query)&&(!isFields||!type.value||x.v.kind===type.value));
  if(isFields&&order.value==="name")items.sort((a,b)=>a.v.label.localeCompare(b.v.label,undefined,{numeric:true}));
  if(isFields&&order.value==="missing")items.sort((a,b)=>(b.v.missing??-1)-(a.v.missing??-1));
  if(isFields&&order.value==="distinct")items.sort((a,b)=>(b.v.distinct??-1)-(a.v.distinct??-1));
  const start=pager(footer,items.length,state,render);list.replaceChildren();
  items.slice(start,start+state.size).forEach(({v,i})=>{
   if(d.kind==="list"){const n=el("div");n.innerHTML=v.html;list.append(n);hydrate(n);return}
   const b=btn("",()=>{selected=selected===i?null:i;state.distribution=false;render();if(selected!==null){detail.querySelector("h3").focus({preventScroll:true});pane.scrollTop=0;if(window.innerWidth<=760)window.scrollTo(0,0)}});
   const label=el("span","item-label",v.label);if(v.meta)label.append(el("small","item-meta",v.meta));b.append(label);
   b.setAttribute("aria-expanded",String(selected===i));b.append(el("span","hint",selected===i?"Close":"Open ›"));list.append(b);
  });
  if(!items.length)list.append(el("p","empty","No matching results."));
  if(selected===null||!items.some(x=>x.i===selected)){detail.hidden=true;detail.replaceChildren();selected=null;state.selected=null;toolbar.hidden=list.hidden=footer.hidden=false}
  else{toolbar.hidden=list.hidden=footer.hidden=true;detail.hidden=false;const h=el("h3","",d.items[selected].label);h.tabIndex=-1;const body=el("div");body.innerHTML=d.items[selected].html;const back=btn("← Back to results",()=>{selected=null;render();list.querySelector("button")?.focus()});detail.replaceChildren(back,h);
   if(isFields){const inner=body.querySelector(".detail"),distribution=inner?.querySelector("h4");
    if(inner&&distribution){const stats=el("div"),dist=el("div"),bar=el("div","tabbar");let seen=false;
     [...inner.childNodes].forEach(n=>{if(n===distribution)seen=true;(seen?dist:stats).append(n)});
     const hist=histogramView(d.items[selected].label,reportData().fields?.[d.items[selected].label]);if(hist)dist.replaceChildren(hist);const b1=btn("Statistics",()=>switchTab(false)),b2=btn("Distribution",()=>switchTab(true));bar.append(b1,b2);detail.append(bar,stats,dist);
     function switchTab(showDist){state.distribution=showDist;stats.hidden=showDist;dist.hidden=!showDist;b1.setAttribute("aria-pressed",String(!showDist));b2.setAttribute("aria-pressed",String(showDist));hydrate(showDist?dist:stats)}switchTab(state.distribution??false);
    }else{detail.append(body);hydrate(body)}
   }else{detail.append(body);hydrate(body)}
  }
 }
 q.addEventListener("input",()=>{state.page=1;selected=null;render()});[type,order].forEach(n=>n.addEventListener("change",()=>{state.page=1;selected=null;render()}));sizes.addEventListener("change",()=>{state.size=Number(sizes.value);state.page=1;render()});render();
}
function treeWidget(host,d){
 const state=saved(d,{page:1,size:10,path:[]}),path=state.path;const bar=el("div","toolbar"),body=el("div","catalogue"),foot=el("div","pager");host.append(bar,body,foot);
 function render(){
  let value=d.value;path.forEach(k=>value=value[k]);bar.replaceChildren(btn("Back",()=>{path.pop();state.page=1;render()}),el("span","hint",["Root",...path].join(" / ")));bar.firstChild.disabled=!path.length;
  const rows=value!==null&&typeof value==="object"?Object.entries(value):[["Value",value]];
  const start=pager(foot,rows.length,state,render);body.replaceChildren();
  rows.slice(start,start+state.size).forEach(([key,v])=>{if(v!==null&&typeof v==="object")body.append(btn(key+" · "+(Array.isArray(v)?v.length+" items":Object.keys(v).length+" entries")+" ›",()=>{path.push(key);state.page=1;render()}));else{const p=el("p");p.append(el("strong","",key+": "),el("span","",String(v)));body.append(p)}});
 }render()
}
// Deterministic average linkage on 1-|r|, for display only. Missing or
// insufficiently supported coefficients disable ordering, not impute distances.
function clusteredOrder(names,lookup,method,minSupport){
 if(names.length<2)return {names,reason:"Select at least two variables."};
 const distances=new Map();
 for(let i=0;i<names.length;i++)for(let j=i+1;j<names.length;j++){
  const p=lookup.get(JSON.stringify([method,names[i],names[j]]));
  if(!p||!Number.isFinite(p.coefficient)||p.paired_rows<minSupport)
   return {names,reason:"Clustering unavailable: at least one selected pair is undefined or below minimum support."};
  const distance=1-Math.min(1,Math.abs(p.coefficient));
  distances.set(JSON.stringify([names[i],names[j]]),distance);
  distances.set(JSON.stringify([names[j],names[i]]),distance);
 }
 let clusters=names.map(n=>[n]);
 function distance(a,b){let sum=0;for(const x of a)for(const y of b)sum+=distances.get(JSON.stringify([x,y]));return sum/(a.length*b.length)}
 while(clusters.length>1){
  let best=Infinity,ai=0,bi=1;
  for(let i=0;i<clusters.length;i++)for(let j=i+1;j<clusters.length;j++){const v=distance(clusters[i],clusters[j]);if(v<best){best=v;ai=i;bi=j}}
  const merged=clusters[ai].concat(clusters[bi]);clusters=clusters.filter((_,i)=>i!==ai&&i!==bi);clusters.splice(ai,0,merged);
 }
 return {names:clusters[0],reason:"Average-linkage order using 1 − |r|. Sign remains visible in the cells; this is a descriptive ordering, not evidence of latent clusters."};
}

function heatmap(host,d){
 const methods=select(d.methods.map(m=>[m,m]),d.methods[0]),toolbar=el("div","toolbar"),picker=el("details","picker"),pickerBody=el("div","picker-body"),search=searchBox("Find variables…"),status=el("p","hint"),tableBox=frame();
 const state=saved(d,{}),selected=new Set(state.selected??d.columns.slice(0,window.innerWidth>=1200?7:window.innerWidth>=761?4:2)),minPairs=el("input"),strength=el("input");
 minPairs.type="number";minPairs.min=0;minPairs.value=state.minPairs??0;strength.type="number";strength.min=0;strength.max=1;strength.step=.1;strength.value=state.strength??0;methods.value=state.method??d.methods[0];search.value=state.search??"";picker.open=state.picker??false;picker.addEventListener("toggle",()=>state.picker=picker.open);
 const ordering=select([["original","Original order"],["cluster","Cluster by |r|"]],state.ordering??"original"),orderNote=el("p","hint");
 picker.append(el("summary","","Select variables"),pickerBody);toolbar.append(ctrl("Method",methods),ctrl("Minimum pairs",minPairs),ctrl("Minimum |r|",strength),ctrl("Variable order",ordering),picker);
 host.append(el("h2","","Focused correlation matrix"),el("p","hint","Choose up to 12 computed variables. Uncomputed or filtered pairs are labelled; complete results remain in the relationship table."),toolbar,status,orderNote,tableBox);
 const options=el("div");pickerBody.append(ctrl("Search variables",search),btn("Clear selection",()=>{selected.clear();optionsRender();render()}),options);
 const lookup=new Map();reportPairs(d).forEach(p=>{lookup.set(JSON.stringify([p.method,p.left,p.right]),p);lookup.set(JSON.stringify([p.method,p.right,p.left]),p)});
 function optionsRender(){state.search=search.value;options.replaceChildren();d.columns.filter(c=>c.toLowerCase().includes(search.value.toLowerCase())).forEach(c=>{const cb=el("input");cb.type="checkbox";cb.checked=selected.has(c);cb.disabled=!cb.checked&&selected.size>=12;cb.addEventListener("change",()=>{cb.checked?selected.add(c):selected.delete(c);optionsRender();render()});const label=el("label");label.append(cb,el("span","",c));options.append(label)})}
 function render(){Object.assign(state,{selected:[...selected],minPairs:minPairs.value,strength:strength.value,method:methods.value,ordering:ordering.value});let names=d.columns.filter(c=>selected.has(c));if(ordering.value==="cluster"){const result=clusteredOrder(names,lookup,methods.value,Number(minPairs.value));names=result.names;orderNote.textContent=result.reason}else orderNote.textContent="Variables follow the report order.";status.textContent=names.length+" of "+d.columns.length+" computed variables selected (maximum 12).";const table=el("table","heat-grid"),head=el("thead"),row=el("tr"),body=el("tbody");const first=el("th","","Field");first.scope="col";row.append(first);names.forEach(n=>{const h=el("th","",n);h.scope="col";row.append(h)});head.append(row);table.append(head,body);
 names.forEach(a=>{const tr=el("tr"),h=el("th","",a);h.scope="row";tr.append(h);names.forEach(b=>{const p=lookup.get(JSON.stringify([methods.value,a,b])),cell=el("td");if(a===b)cell.textContent="—";else if(!p||p.coefficient===null)cell.textContent="N/A";else if(p.paired_rows<Number(minPairs.value)||Math.abs(p.coefficient)<Number(strength.value))cell.textContent="Filtered";else{const v=p.coefficient;cell.style.background=v>=0?"rgba(31,105,151,"+(Math.abs(v)*.34)+")":"rgba(180,83,9,"+(Math.abs(v)*.34)+")";cell.append(el("strong","",v.toFixed(3)),el("small","",num(p.paired_rows)+" pairs"))}tr.append(cell)});body.append(tr)});tableBox.replaceChildren(table);if(!names.length)tableBox.append(el("p","empty","Select variables to inspect."))}
 search.addEventListener("input",optionsRender);[methods,minPairs,strength,ordering].forEach(n=>n.addEventListener("change",render));optionsRender();render()
}
function tabs(host,d){
 const state=saved(d,{active:0});
 const bar=el("div","tabbar"),view=el("div","tabview");host.append(bar,view);
 const buttons=d.tabs.map((t,i)=>btn(t.label,()=>show(i)));buttons.forEach(b=>bar.append(b));
 function show(i){state.active=i;buttons.forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));view.innerHTML=d.tabs[i].html;hydrate(view)}show(state.active);
}

function subgroup(host,d){
 const groups=d.data.groups,fields=[...new Set(groups.flatMap(g=>g.fields.map(f=>f.column)))];
 host.append(el("p","hint",d.data.interpretation),el("p","hint",num(d.data.covered_rows)+" of "+num(d.data.sample_rows)+" sampled rows covered; "+num(groups.length)+" reported groups."));
 if(!groups.length||!fields.length){host.append(el("p","empty","No groups meet the support requirements."));return}
 const state=saved(d,{page:1,size:10}),selected=new Set(state.selected??groups.slice(0,Math.min(3,groups.length)).map((_,i)=>i)),field=select(fields.map(x=>[x,x]),fields[0]),picker=el("details","picker"),body=el("div","picker-body"),q=searchBox("Search reported groups…"),options=el("div"),foot=el("div","pager"),toolbar=el("div","toolbar"),status=el("p","hint"),comparison=el("div");
 field.value=state.field??fields[0];q.value=state.query??"";picker.open=state.picker??false;picker.addEventListener("toggle",()=>state.picker=picker.open);
 picker.append(el("summary","","Select groups (up to 5)"),body);body.append(ctrl("Search groups",q),btn("Clear groups",()=>{selected.clear();renderOptions();renderComparison()}),options,foot);
 toolbar.append(ctrl("Measurement",field,"search"),picker);host.append(toolbar,status,comparison);
 function name(g){return g.value??g.group}
 function renderOptions(){
  state.query=q.value;
  const items=groups.map((g,i)=>({g,i})).filter(({g})=>String(name(g)).toLowerCase().includes(q.value.toLowerCase()));
  const start=pager(foot,items.length,state,renderOptions);options.replaceChildren();
  items.slice(start,start+state.size).forEach(({g,i})=>{const cb=el("input");cb.type="checkbox";cb.checked=selected.has(i);cb.disabled=!cb.checked&&selected.size>=5;cb.addEventListener("change",()=>{cb.checked?selected.add(i):selected.delete(i);renderOptions();renderComparison()});const label=el("label");label.append(cb,el("span","",name(g)+" · "+num(g.rows)+" rows"));options.append(label)});
 }
 function renderComparison(){
  state.selected=[...selected];state.field=field.value;
  const rows=[...selected].map(i=>{const g=groups[i],f=g.fields.find(f=>f.column===field.value)||{};return [String(name(g)),String(g.rows),f.missing_fraction==null?"N/A":(f.missing_fraction*100).toFixed(1)+"%",String(f.finite_rows??"N/A"),compactNumber(f.q1),compactNumber(f.median),compactNumber(f.q3)]});
  status.textContent=selected.size+" of "+groups.length+" reported groups selected.";
  comparison.replaceChildren();const quartiles=quartileView(groups,selected,field.value);if(quartiles)comparison.append(quartiles);const chart=el("div","group-chart");chart.append(el("h3","","Missingness comparison"));const chartRows=el("div");
 for(const i of selected){const g=groups[i],f=g.fields.find(f=>f.column===field.value);const line=el("div","insight-line"),label=el("div","insight-label");label.append(el("span","",name(g)),el("strong","",f?.missing_fraction==null?"Not assessed":(f.missing_fraction*100).toFixed(1)+"%"));line.append(label);if(f?.missing_fraction!=null){const track=el("div","insight-track"),bar=el("div","insight-bar");bar.style.width=(Math.max(0,Math.min(1,f.missing_fraction))*100)+"%";track.append(bar);line.append(track)}chartRows.append(line)}
 chart.append(chartRows);if(selected.size)comparison.append(chart);const results=el("div");comparison.append(results);tableWidget(results,{kind:"table",columns:["Group","Rows","Missing share","Finite rows","Q1","Median","Q3"],rows});
 }
 q.addEventListener("input",()=>{state.page=1;renderOptions()});field.addEventListener("change",renderComparison);renderOptions();renderComparison();
}

function missingPatterns(host,d){
 const source=d.data, patterns=source.patterns||[], fields=[...new Set(patterns.flatMap(p=>p.missing_columns))];
 const query=searchBox("Filter fields…"), limit=select([10,20,50].map(n=>[n,n]),10), output=el("div");
 host.append(el("h3","","Missingness pattern matrix"),el("p","hint","Aggregated patterns only, not individual records. Counts refer to the sampled rows; unlisted patterns or fields are not assumed complete."),ctrl("Filter missing fields",query),ctrl("Maximum patterns",limit),output);
 function render(){
  output.replaceChildren();const q=query.value.trim().toLowerCase(), names=fields.filter(c=>c.toLowerCase().includes(q)).slice(0,20);
  const selected=patterns.filter(p=>!q||p.missing_columns.some(c=>c.toLowerCase().includes(q))).slice(0,Number(limit.value));
  const table=el("table","heat-grid"),head=el("thead"),header=el("tr"),body=el("tbody"),wrap=frame();
  for(const name of ["Rows",...names]){const h=el("th","",name);h.scope="col";header.append(h)}head.append(header);
  for(const p of selected){const row=el("tr"),label=el("th","",num(p.rows));label.scope="row";row.append(label);
   for(const name of names){const missing=p.missing_columns.includes(name),cell=el("td","",missing?"Missing":"Observed");cell.style.background=missing?"#e4d5f2":"#edf1f5";cell.style.color="#29243b";row.append(cell)}body.append(row)}
  table.append(head,body);wrap.append(table);
  const count=selected.reduce((sum,p)=>sum+p.rows,0);
  output.append(el("p","hint",num(selected.length)+" of "+num(patterns.length)+" reported patterns · "+num(count)+" represented rows / "+num(source.sample_rows)+" sampled · "+num(names.length)+" of "+num(fields.length)+" fields with reported missingness."));
  if(selected.length)output.append(wrap);else output.append(el("p","","No matching patterns."));
 }
 query.addEventListener("input",render);limit.addEventListener("change",render);render();
}
function pcaExplorer(host,d){
 const p=d.data, components=p.components||[], pct=v=>(v*100).toFixed(1)+"%";
 host.append(el("h3","","Component variance and feature weights"),el("p","hint",num(p.complete_rows)+" complete rows / "+num(p.sample_rows)+" sampled rows. "+(p.warning||"No component estimates available.")));
 if(!components.length){host.append(el("p","","Insufficient data for PCA."));return}
 const chart=chartSvg("svg",{viewBox:"0 0 640 260",width:"100%",role:"img","aria-label":"Explained variance bars and cumulative variance line"});
 const left=48,top=20,bottom=210,width=560,step=width/components.length,y=v=>bottom-v*(bottom-top);
 for(const v of [0,.25,.5,.75,1]){chart.append(chartSvg("line",{x1:left,x2:left+width,y1:y(v),y2:y(v),stroke:"#d9dce3"}),chartSvg("text",{x:left-5,y:y(v)+4,"text-anchor":"end",class:"axis-label"},pct(v)))}
 const points=[];
 components.forEach((c,i)=>{const x=left+step*(i+.5),h=bottom-y(c.explained_variance_fraction);const bar=chartSvg("rect",{x:x-step*.28,y:bottom-h,width:step*.56,height:h,fill:"#50649d"});bar.append(chartSvg("title",{},"PC"+c.component+": "+pct(c.explained_variance_fraction)));chart.append(bar,chartSvg("text",{x,y:bottom+17,"text-anchor":"middle",class:"axis-label"},String(c.component)));points.push([x,y(c.cumulative_fraction)])});
 chart.append(chartSvg("polyline",{points:points.map(p=>p.join(",")).join(" "),fill:"none",stroke:"#ad562e","stroke-width":2.5}));
 points.forEach(([x,y],i)=>{const dot=chartSvg("circle",{cx:x,cy:y,r:4,fill:"#ad562e"});dot.append(chartSvg("title",{},"Cumulative "+pct(components[i].cumulative_fraction)));chart.append(dot)});
 host.append(chart,el("p","hint","Bars: explained variance. Line: cumulative variance. Component number on horizontal axis."));
 const pick=select(components.map(c=>[c.component,"PC "+c.component]),components[0].component), output=el("div");
 host.append(ctrl("Inspect component",pick),output);
 function render(){output.replaceChildren();const c=components.find(c=>String(c.component)===pick.value);if(!c)return;const rows=Object.entries(c.weights).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]));const wrap=frame(),table=el("table"),head=el("thead"),hr=el("tr"),body=el("tbody");for(const label of ["Feature","Signed eigenvector weight","Magnitude"]){const th=el("th","",label);th.scope="col";hr.append(th)}head.append(hr);for(const [name,value] of rows){const tr=el("tr"),th=el("th","",name),td=el("td","",value.toFixed(4)),vis=el("td"),track=el("div","insight-track"),bar=el("div","insight-bar");th.scope="row";bar.style.width=(Math.abs(value)*100)+"%";bar.style.background=value<0?"#ad562e":"#50649d";track.append(bar);vis.append(track);tr.append(th,td,vis);body.append(tr)}table.append(head,body);wrap.append(table);output.append(el("p","hint","Weights describe component directions, not causal effects or feature importance."),wrap)}
 pick.addEventListener("change",render);render();
}
function distributionExplorer(host,d){
 const fields=reportData().fields||{}, names=Object.keys(fields).filter(n=>fields[n].histogram||fields[n].top_counts);
 host.append(el("h3","","Distribution explorer"),el("p","hint","Explore computed bin counts or leading category frequencies. No raw records are used."));
 if(!names.length){host.append(el("p","","No numeric or categorical distributions available."));return}
 const q=searchBox("Find a field…"), pick=select(names.map((n,i)=>[i,n]),0), mode=select([["count","Count"],["share","Share of observed values"]],"count"), out=el("div");
 q.setAttribute("aria-label","Find field");pick.setAttribute("aria-label","Field");mode.setAttribute("aria-label","Measure");
 host.append(ctrl("Find field",q),ctrl("Field",pick),ctrl("Measure",mode),out);
 function render(){
  out.replaceChildren();if(pick.value===""){out.append(el("p","","No matching fields."));return}
  const name=names[Number(pick.value)], f=fields[name], h=f.histogram, counts=h?h.counts:f.top_counts||[], observed=h?f.numeric.finite_count:reportData().rows-f.missing;
  const labels=h?counts.map((_,i)=>compactNumber(h.edges[i])+" to "+compactNumber(h.edges[i+1])):counts.map((_,i)=>f.top_values?.[i]?.value??"Category "+(i+1));
  out.append(el("h4","",name),el("p","hint",num(observed)+" "+(h?"finite":"non-missing")+" values; "+num(counts.reduce((a,b)=>a+b,0))+" represented in chart."));
  if(!counts.length){out.append(el("p","","No observed values to chart."));return}
  const chart=chartSvg("svg",{viewBox:"0 0 640 "+(counts.length*30+40),width:"100%",role:"img","aria-label":"Distribution of "+name});
  const values=counts.map(c=>mode.value==="share"?(observed?c/observed:0):c), max=mode.value==="share"?1:Math.max(1,...values);
  values.forEach((v,i)=>{const y=15+i*30,label=labels[i], shown=label.length>28?label.slice(0,27)+"…":label;const t=chartSvg("text",{x:5,y:y+13,class:"axis-label"},shown);t.append(chartSvg("title",{},label));const bar=chartSvg("rect",{x:215,y,width:Math.max(0,340*v/max),height:18,fill:"#50649d"});bar.append(chartSvg("title",{},label+": "+num(counts[i])));chart.append(t,bar,chartSvg("text",{x:Math.min(565,220+340*v/max),y:y+13,class:"axis-label"},mode.value==="share"?(v*100).toFixed(1)+"%":num(v)))});
  out.append(chart);
  if(f.numeric){const stats=f.numeric, table=el("table"),body=el("tbody");for(const [label,key] of [["Minimum","min"],["First quartile","q1"],["Median","median"],["Third quartile","q3"],["Maximum","max"],["Mean","mean"],["Standard deviation","std"],["IQR flagged values","iqr_outliers"]]){const row=el("tr"),th=el("th","",label);th.scope="row";row.append(th,el("td","",stats[key]==null?"Not assessed":num(stats[key])));body.append(row)}table.append(body);out.append(table,el("p","hint","IQR flags identify unusual values, not necessarily errors."))}
  else out.append(el("p","hint","Only leading categories are shown. Their shares use all observed values as the denominator."));
 }
 q.addEventListener("input",()=>{const old=pick.value;pick.replaceChildren();names.forEach((n,i)=>{if(n.toLowerCase().includes(q.value.trim().toLowerCase())){const o=el("option","",n);o.value=i;pick.append(o)}});if([...pick.options].some(o=>o.value===old))pick.value=old;render()});pick.addEventListener("change",render);mode.addEventListener("change",render);render();
}
function temporalExplorer(host,d){
 const t=d.data, lags=t.lag_associations||[], trends=t.trends||[], names=[...new Set([...lags,...trends].map(x=>x.column))];
 host.append(el("h3","","Time structure"),el("p","hint",t.time_column+" | "+(t.start||"No start")+" to "+(t.end||"No end")+" | "+(t.frequency||"Frequency not specified")));
 const metrics=el("div","metrics");
 for(const [name,value] of [["Distinct timestamps",t.distinct_timestamps],["Missing timestamps",t.missing_timestamps],["Repeated timestamp rows",t.duplicate_timestamp_rows],["Long intervals",t.intervals_longer_than_frequency],["Off-grid intervals",t.intervals_off_grid],["Out of order",t.out_of_order?"Yes":"No"]]){const card=el("div","metric",name);card.append(el("strong","",value==null?"Not assessed":num(value)));metrics.append(card)}host.append(metrics);
 for(const warning of t.warnings||[])host.append(el("p","hint",warning));
 if(!names.length){host.append(el("p","","No elapsed-time associations or trends were computed."));return}
 const pick=select(names.map((n,i)=>[i,n]),0),out=el("div");pick.setAttribute("aria-label","Temporal measurement");host.append(ctrl("Temporal measurement",pick),out);
 function render(){
  out.replaceChildren();const name=names[Number(pick.value)],rows=lags.filter(x=>x.column===name),trend=trends.find(x=>x.column===name);
  out.append(el("h3","","Elapsed-time lag associations"),el("p","hint","Each lag is an exact multiple of the configured duration. Gaps do not become adjacent observations."));
  const wrap=frame(),table=el("table"),head=el("thead"),hr=el("tr"),body=el("tbody");
  for(const label of ["Lag steps","Pearson r","Direction and strength","Paired rows","Seasonal candidate"]){const h=el("th","",label);h.scope="col";hr.append(h)}head.append(hr);
  for(const v of rows){const tr=el("tr"),h=el("th","",v.lag),visual=el("td"),svg=chartSvg("svg",{viewBox:"0 0 200 20",width:"100%","aria-hidden":"true"});h.scope="row";svg.append(chartSvg("line",{x1:100,x2:100,y1:0,y2:20,stroke:"#737987"}));if(v.pearson!=null){const end=100+95*v.pearson;svg.append(chartSvg("rect",{x:Math.min(100,end),y:4,width:Math.abs(end-100),height:12,fill:v.pearson<0?"#ad562e":"#50649d"}))}visual.append(svg);tr.append(h,el("td","",v.pearson==null?"Not assessed":v.pearson.toFixed(3)),visual,el("td","",num(v.paired_rows)),el("td","",v.seasonal_candidate?"Yes":"No"));body.append(tr)}table.append(head,body);wrap.append(table);if(rows.length)out.append(wrap);else out.append(el("p","","No lag estimates."));
  if(!trend)return;
  out.append(el("h3","","Robust trend"),el("p","", "Theil-Sen slope per step: "+(trend.slope_per_step==null?"Not assessed":num(trend.slope_per_step))),el("p","hint",num(trend.trend_rows)+" fitted observations / "+num(trend.observed_rows)+" finite observations."));
  for(const warning of trend.warnings||[])out.append(el("p","hint",warning));
  const profiles=trend.seasonal_profiles||[];if(!profiles.length)return;
  const phase=select(profiles.map((p,i)=>[i,"Period "+p.period+" steps"]),0),chartHost=el("div");phase.setAttribute("aria-label","Seasonal period");out.append(ctrl("Seasonal period",phase),chartHost);
  function draw(){chartHost.replaceChildren();const p=profiles[Number(phase.value)],values=p.phase_medians||[];chartHost.append(el("h3","","Detrended phase medians"),el("p","hint",p.observed_phases+" / "+p.period+" phases observed; minimum "+p.minimum_phase_count+" observations per phase. "+p.status.replaceAll("_"," ")));if(!values.some(Number.isFinite)){chartHost.append(el("p","","No usable phase medians."));return}
   const scale=Math.max(...values.filter(Number.isFinite).map(Math.abs))||1,svg=chartSvg("svg",{viewBox:"0 0 640 220",width:"100%",role:"img","aria-label":"Detrended phase medians for period "+p.period});
   svg.append(chartSvg("line",{x1:40,x2:620,y1:105,y2:105,stroke:"#737987"}));const step=580/values.length;values.forEach((v,i)=>{if(!Number.isFinite(v))return;const height=85*Math.abs(v)/scale,bar=chartSvg("rect",{x:40+i*step,y:v>=0?105-height:105,width:Math.max(.25,step*.8),height,fill:v<0?"#ad562e":"#50649d"});bar.append(chartSvg("title",{},"Phase "+i+": "+num(v)));svg.append(bar)});chartHost.append(svg,el("p","hint","Positive and negative deviations from the fitted trend. Maximum absolute scale: "+num(scale)+". Phase index starts at zero. These are descriptive, not forecasts."));
   const details=el("details"),summary=el("summary","","Exact phase medians"),list=el("ol");list.start=0;values.forEach(v=>list.append(el("li","",v==null?"Not assessed":num(v))));details.append(summary,list);chartHost.append(details)
  }phase.addEventListener("change",draw);draw()
 }pick.addEventListener("change",render);render()
}
function hydrate(host){host.querySelectorAll("[data-widget]").forEach(n=>{if(n.dataset.ready)return;n.dataset.ready="1";const d=data.widgets[Number(n.dataset.widget)];if(d.kind==="table")tableWidget(n,d);else if(d.kind==="catalogue"||d.kind==="list")catalogue(n,d);else if(d.kind==="temporal-explorer")temporalExplorer(n,d);else if(d.kind==="distribution-explorer")distributionExplorer(n,d);else if(d.kind==="pca-explorer")pcaExplorer(n,d);else if(d.kind==="missing-patterns")missingPatterns(n,d);else if(d.kind==="tree")treeWidget(n,d);else if(d.kind==="heatmap")heatmap(n,d);else if(d.kind==="tabs")tabs(n,d);else if(d.kind==="subgroup")subgroup(n,d);else if(d.kind==="pairs"){const pairs=reportPairs(data.widgets[d.source_widget]);const state=saved(d,{});if(!state.table)state.table={kind:"table",columns:["First","Second","Method","Coefficient","Paired rows"],rows:pairs.map(p=>[p.left,p.right,p.method,p.coefficient===null?"N/A":String(p.coefficient),String(p.paired_rows)]),correlation_filters:true};tableWidget(n,state.table)}})}
const top=el("header","topbar"),brand=el("div","brand",data.title),actions=el("div","actions"),shell=el("div","shell"),side=el("aside","sidebar"),nav=el("nav"),pane=el("main","pane"),mobile=el("div","mobile-nav");
nav.setAttribute("aria-label","Workspace sections");side.append(el("p","navtitle","DECISION REGISTER"),nav);
const all=[{id:"overview",label:"Overview"},...data.panels],mobileSelect=select(all.map(p=>[p.id,p.label]),"overview");mobile.append(ctrl("Section",mobileSelect));
const focus=btn("Focus view",()=>{const on=shell.classList.toggle("focus");focus.textContent=on?"Exit focus":"Focus view";focus.setAttribute("aria-pressed",String(on))});focus.className="focus-btn";focus.setAttribute("aria-pressed","false");
actions.append(focus,btn("Export JSON",()=>download("xplora-report.json",document.getElementById("complete-report").textContent,"application/json")));
top.append(brand,el("span","topnote","Offline assurance record"),actions);shell.append(side,pane);root.append(top,mobile,shell);
const buttons=new Map();
const groups=readiness?[["Assurance",["overview","rules","priorities","impact"]],["Treatment decisions",["lifecycle","comparison","proposals","treatments","approvals"]],["Evidence and history",["evidence","audit"]],["Reference",[]]]:[["Inspect",["overview","quality","columns","relationships"]],["Investigate",["target","subgroups","missingness","pca","subgroup","principal-components","missing-investigation","subgroup-exploration"]],["Reference",[]]];
const used=new Set();
for(const [label,ids] of groups){const items=label==="Reference"?all.filter(p=>!used.has(p.id)):all.filter(p=>(ids.includes(p.id)||(label==="Investigate"&&/subgroup|principal component|missingness investigation|multivariate|time series/i.test(p.label)))&&!used.has(p.id));if(!items.length)continue;nav.append(el("div","nav-group",label));for(const p of items){used.add(p.id);const b=btn(p.label,()=>show(p.id));buttons.set(p.id,b);nav.append(b)}}
function insightCard(item){const card=el("section","insight-card");card.append(el("h2","",item.title),el("p","hint",item.description));const rows=item.rows||[];if(item.panel==="quality"&&!rows.length){const good=el("div","clean-profile");good.append(el("strong","","No missing cells"),el("p","hint","All profiled cells are populated. This does not establish data validity."));card.append(good)}
if(rows.length&&((readiness&&item.panel==="rules")||(!readiness&&item.panel==="columns"))){const band=el("div","composition-band");band.setAttribute("aria-hidden","true");rows.forEach((r,i)=>{const segment=el("span","segment segment-"+i);segment.style.flexBasis=(Math.max(0,Math.min(1,r.fraction||0))*100)+"%";band.append(segment)});card.append(band)}
for(const [i,r] of rows.entries()){const line=el("div","insight-line"),label=el("div","insight-label");label.append(el("span","",r.label),el("strong","",r.value));line.append(label);if(r.fraction!==null&&r.fraction!==undefined){const track=el("div","insight-track"),bar=el("div","insight-bar");bar.style.width=(Math.min(1,Math.max(0,r.fraction))*100)+"%";if(readiness&&item.panel==="rules")bar.classList.add("outcome-"+i);track.append(bar);line.append(track)}if(r.direction)line.dataset.direction=r.direction;card.append(line)}
if(item.panel&&all.some(p=>p.id===item.panel))card.append(btn("Inspect results ›",()=>show(item.panel)));return card}
function overviewPane(){const hero=el("div","overview-intro"),copy=el("div","intro-copy");copy.append(el("p","eyebrow",readiness?"DATA ASSURANCE / DECISION RECORD":"DATA INVESTIGATION / PROFILE"),el("p","purpose",data.subtitle));hero.append(copy);const metrics=el("div","metrics");for(const [i,m] of data.metrics.entries()){const n=el("div","metric",m.label);n.append(el("strong","",num(m.value)));if(readiness&&i===0){n.classList.add("status-metric");n.dataset.status=String(m.value).toLowerCase().replaceAll(" ","-")}metrics.append(n)}hero.append(metrics);pane.append(hero);if(readiness){const record=reportData(),gate=el("section","decision-gate"),text=el("div","gate-copy");gate.dataset.current=String(record.verification_current===true&&!record.pending_plan);text.append(el("h2","","Verification gate"),el("p","",record.pending_plan?"A treatment plan is pending. Review the recorded alternatives before approval.":record.verification_current?"The current snapshot has a recorded policy assessment. Review its outcomes before relying on it.":"The current snapshot requires verification."));gate.append(text,btn(record.pending_plan?"Review treatment decisions":"Review policy outcomes",()=>show(record.pending_plan?"comparison":"rules")));pane.append(gate);const events=reportData().events||[],stages=["discover","diagnose","decide","prepare","verify","document"],trail=el("section","stage-trail");trail.append(el("h2","","Recorded workflow stages"));const band=el("div","stage-grid");for(const [i,stage] of stages.entries()){const count=events.filter(e=>e.stage===stage).length;const part=el("div","stage-step");part.dataset.recorded=String(count>0||stage==="document");part.append(el("span","stage-no",String(i+1).padStart(2,"0")),el("strong","",stage[0].toUpperCase()+stage.slice(1)),el("span","hint",stage==="document"?"Report exported":count?num(count)+" recorded":"Not recorded"));band.append(part)}trail.append(band,el("p","hint","The document is this exported report, not an additional decision event. Recorded events do not guarantee readiness."));pane.append(trail)}
if(data.overview?.length){const insights=el("div","overview-insights");data.overview.forEach(item=>insights.append(insightCard(item)));pane.append(insights)}
const panel=el("section","overview-directory");panel.append(el("h2","","Decision record index"),el("p","hint","Review the evidence supporting each recorded decision."));const grid=el("div","shortcut-grid");data.panels.forEach((x,i)=>{const b=btn("",()=>show(x.id));b.append(el("span","section-index",String(i+1).padStart(2,"0")),el("span","section-label",x.label+" ›"));grid.append(b)});panel.append(grid);pane.append(panel)}

function show(id){const p=all.find(x=>x.id===id)||all[0];mobileSelect.value=p.id;buttons.forEach((b,k)=>{if(k===p.id)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current")});pane.replaceChildren(el("div","crumb","Decision record / "+p.label));const heading=el("h1","",p.label);heading.tabIndex=-1;pane.append(heading);
 if(p.id==="overview"){overviewPane()}
 else{const panel=el("div","panel");panel.innerHTML=p.html;pane.append(panel);hydrate(panel)}
 pane.scrollTop=0;if(window.innerWidth<=760)window.scrollTo(0,0);heading.focus({preventScroll:true});
}
mobileSelect.addEventListener("change",()=>show(mobileSelect.value));root.hidden=false;show("overview");
})();