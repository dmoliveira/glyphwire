"use strict";
// The same matched attempts drive the plot, the outcome tiles and the export.
let plotMetric="seconds", toolMetric="tokens";
const toolOrder=["logs","events","issues","search","catalog","tiny"];
const colors={both:"#147863",miss:"#858f8a",won:"#6165ad",lost:"#cc4c28"};
function setupCharts(){
  setupLab();
  setupClient();
  setupWorkflow();
  listen("plotTabs","plot",key=>{
    plotMetric=key;
    choose("plotTabs","plot",key);
    drawPairs();
    markPoint();
  });
  listen("toolTabs","tool",key=>{
    toolMetric=key;
    drawTools();
  });
  $("encoding").onchange=drawTools;
  const m=byId.transfer.main, s=m.all;
  $("toolConclusion").textContent="Across six settings the filter used "+formatSavings(s.token_saving)+
    " tokens and "+formatSavings(s.time_saving,"time")+" elapsed time. Correct answers went from "+
    s.base.ok+" to "+s.candidate.ok+" out of "+s.base.n+". It lost "+m.lost+" earlier successes and gained "+m.gained+".";
  drawTools();
  let width=0, frame=null;
  new ResizeObserver(([entry])=>{
    if(entry.contentRect.width<=0 || width===entry.contentRect.width)return;
    width=entry.contentRect.width;
    // Changing the SVG height here would resize the observed container in WebKit.
    if(frame!==null)return;
    frame=requestAnimationFrame(()=>{
      frame=null;
      drawPairs();
      markPoint();
    });
  }).observe($("scatter").parentElement);
}
function drawTools(){
  const payload=toolMetric==="payload", timing=toolMetric==="time", encoding=$("encoding").value;
  choose("toolTabs","tool",toolMetric);
  $("encoding").hidden=!payload;
  $("toolLabel").textContent=payload?"Payload saved":(timing?"Time saved · 95% interval":"Tokens saved")+"  /  Correct out of 32";
  const data=toolOrder.map(key=>{
    const s=byId.transfer.summary[key].brief.all;
    const p=archive.probes[encoding][key];
    const value=payload?100*(1-p.after/p.before):timing?s.time_saving:s.token_saving;
    const actual=payload?num(p.before)+" → "+num(p.after):s.base.ok+" → "+s.candidate.ok;
    return {key,value,actual,ci:timing?s.time_ci:null};
  });
  const limits=data.flatMap(row=>[row.value,...(row.ci||[])]);
  const lo=Math.min(0,gwD3.min(limits)),hi=Math.max(1,gwD3.max(limits));
  const scale=gwD3.scaleLinear().domain([lo,hi]).nice().range([3,97]);
  const rows=gwD3.select("#toolRows").selectAll("button").data(data,d=>d.key)
    .join("button").attr("class","tool-row").attr("data-family",d=>d.key)
    .on("click",(event,d)=>openComparison("transfer","brief",d.key));
  rows.each(function(d){
    const line=gwD3.select(this);
    const title=familyName(d.key);
    line.selectAll("*").remove();
    line.attr("title",title+" · "+signed(d.value)+(d.ci?" · 95% interval "+interval(d.ci):"")+" · "+d.actual);
    line.append("span").text(title);
    const svg=line.append("svg").attr("aria-hidden","true").attr("width","100%").attr("height","28");
    const x=v=>scale(v)+"%", ink=d.value<0?"#b44529":"#0c725f";
    svg.append("line").attr("x1","3%").attr("x2","97%").attr("y1",14).attr("y2",14).attr("stroke","#ccd7ce");
    svg.append("line").attr("x1",x(0)).attr("x2",x(0)).attr("y1",1).attr("y2",27).attr("stroke","#87998e");
    if(d.ci){
      svg.append("line").attr("x1",x(d.ci[0])).attr("x2",x(d.ci[1])).attr("y1",14).attr("y2",14)
        .attr("stroke",ink).attr("stroke-width",3).attr("stroke-linecap","round").attr("opacity",.57);
      svg.append("circle").attr("cx",x(d.value)).attr("cy",14).attr("r",5).attr("fill",ink);
    }else{
      svg.append("rect").attr("x",x(Math.min(0,d.value))).attr("width",Math.abs(scale(d.value)-scale(0))+"%")
        .attr("y",7).attr("height",14).attr("rx",2).attr("fill",ink);
    }
    line.append("b").style("color",ink).text(signed(d.value));
    line.append("span").attr("class","actual").text(d.actual+" ↗");
  });
  $("toolNote").textContent=payload?
    "Before → after counts only the tool text, once per case. These tokenizer probes exclude the question, tool call and answer. All tested payloads round-tripped.":
    (timing?"Dots show savings in summed time. Lines show 95% intervals. An interval crossing zero leaves the direction uncertain.":
    "Input plus output measured by Qwen3 4B. Correct answers show original → filtered. Positive values mean savings. Logs in this test contain runs of identical lines.");
}
function pointText(pair){
  const fmt=plotMetric==="seconds"?v=>v.toFixed(3)+" s":v=>num(v)+" tokens";
  return pair.r.task+", sweep "+(pair.r.rep+1)+" · "+fmt(pair.a[plotMetric])+" → "+fmt(pair.b[plotMetric])+" · "+explain[pair.flag];
}
function drawPairs(){
  const el=$("scatter"), svg=gwD3.select(el), timing=plotMetric==="seconds";
  svg.selectAll("*").remove();
  $("plotLegend").replaceChildren();
  $("plotReadout").textContent="";
  const view=visible, n=view.length;
  $("pairPlot").hidden=!n;
  if(!n)return;
  const dist=p=>p.a[plotMetric]-p.b[plotMetric];
  const wins=view.filter(p=>dist(p)>0).length, losses=view.filter(p=>dist(p)<0).length;
  $("plotHeadline").textContent=wins+" of "+n+(timing?" ran faster.":" used fewer tokens.");
  const change=timing?x=>Math.round(x*1000).toLocaleString("en-US")+" ms":x=>num(x)+" tokens";
  const mid=gwD3.median(view,dist);
  $("plotNote").textContent=losses+(timing?" ran slower":" used more")+", "+(n-wins-losses)+" tied. "+
    "Median paired change was "+(mid===0?"zero":change(Math.abs(mid))+(mid>0?" less":" more"))+". Coincident points can overlap.";
  const width=Math.max(200,Math.floor(el.parentNode.clientWidth)),small=width<500;
  const height=small?300:345;
  const l=small?47:61,t=15,w=width-20,b=height-49;
  const max=gwD3.max(view,p=>Math.max(p.a[plotMetric],p.b[plotMetric]));
  const ticks=small?4:6;
  const x=gwD3.scaleLinear().domain([0,max||1]).nice(ticks).range([l,w]);
  const y=x.copy().range([b,t]);
  svg.attr("viewBox","0 0 "+width+" "+height).attr("height",height);
  const axis=(gen,transform,extent)=>svg.append("g").attr("transform",transform).attr("class","plot-axis")
    .call(gen.ticks(ticks).tickSize(-extent).tickPadding(8).tickFormat(gwD3.format(timing?"~g":"~s")));
  axis(gwD3.axisBottom(x),"translate(0,"+b+")",b-t);
  axis(gwD3.axisLeft(y),"translate("+l+",0)",w-l);
  svg.append("path").attr("d","M"+l+","+b+"L"+w+","+t).attr("stroke","#69756c").attr("stroke-width",1.2).attr("stroke-dasharray","5 4");
  const unit=timing?" (s)":" (tokens)";
  const label=(pos,str)=>svg.append("text").attr("transform",pos).attr("class","plot-title").attr("text-anchor","middle").text(str);
  label("translate("+(l+w)/2+","+(height-5)+")","Baseline"+unit);
  label("translate(10,"+(b+t)/2+") rotate(-90)","Candidate"+unit);
  const points=svg.append("g").selectAll("circle").data(view).join("circle")
    .attr("cx",d=>x(d.a[plotMetric])).attr("cy",d=>y(d.b[plotMetric]))
    .attr("class","mark").attr("fill",d=>colors[d.flag]).attr("r",5).attr("aria-label",pointText)
    .attr("role","button").attr("tabindex",-1).attr("data-index",(_,i)=>i)
    .on("click",function(){showPair(Number(this.dataset.index))})
    .on("keydown",function(ev){
      if(!["Enter"," ","ArrowLeft","ArrowRight"].includes(ev.key))return;
      ev.preventDefault();
      showPair(Number(this.dataset.index)+(ev.key==="ArrowLeft"?-1:ev.key==="ArrowRight"?1:0));
      el.querySelector('[tabindex="0"]').focus({preventScroll:true});
    });
  points.append("title").text(pointText);
  svg.append("circle").attr("class","picked").attr("r",9).attr("fill","none").attr("stroke","#082c28").attr("stroke-width",2).attr("pointer-events","none");
  for(const [flag,label] of Object.entries(explain)){
    if(!view.some(p=>p.flag===flag)) continue;
    const key=node("span",label), dot=node("i",null,"dot");
    dot.style.background=colors[flag];key.prepend(dot);$("plotLegend").append(key);
  }
}
function markPoint(){
  if(!visible.length)return;
  const selected=$("scatter").querySelector('[data-index="'+cursor+'"]');
  if(!selected)return;
  const old=$("scatter").querySelector('[tabindex="0"]');
  if(old)old.setAttribute("tabindex","-1");
  selected.setAttribute("tabindex","0");
  const ring=$("scatter").querySelector(".picked");
  for(const key of ["cx","cy"])ring.setAttribute(key,selected.getAttribute(key));
  $("plotReadout").textContent=pointText(visible[cursor]);
}

function setupLab(){
  let dataset="tables",revision="new";
  const names={tables:{first:"grids",new:"rowgrids"},logs:{first:"journal",new:"rowlogs",labels:"labellogs"}};
  function render(){
    document.querySelector('[data-round="labels"]').hidden=dataset!=="logs";
    choose("datasetTabs","set",dataset);choose("revisionTabs","round",revision);
    const run=byId[names[dataset][revision]],comparisons=run.summary["All tasks"];
    const base=run.main.all.base, candidate=run.main.all.candidate;
    const rows=run.arms.map(key=>({key,stats:key==="wire"?candidate:comparisons[key].all.base})).sort((a,b)=>a.stats.tokens-b.stats.tokens);
    const scale=gwD3.scaleLinear().domain([0,gwD3.max(rows,d=>d.stats.tokens)]).range([0,100]);
    const table=gwD3.select("#labRows").selectAll("button").data(rows,d=>d.key).join("button")
      .attr("class",d=>"lab-row"+(d.key==="wire"?" selected":""))
      .attr("data-ref",d=>d.key)
      .attr("title",d=>armName(run,d.key)+". Compare with "+(d.key==="wire"?armName(run,"brief"):run.candidate))
      .on("click",(e,d)=>openComparison(run.id,d.key==="wire"?"brief":d.key));
    table.each(function({key,stats}){
      const el=gwD3.select(this);
      el.selectAll("*").remove();
      el.append("span").text(armName(run,key));
      const rail=el.append("span").attr("class","lab-chart");
      rail.append("span").attr("class","lab-meter").append("i").style("width",scale(stats.tokens)+"%");
      rail.append("b").text(num(stats.tokens));
      el.append("span").attr("class",stats.ok<base.ok?"red":"").text(stats.ok+"/"+stats.n);
      el.append("span").text(formatTime(stats.elapsed_seconds));
    });
    $("labTag").textContent="Study "+sequence(runs.indexOf(run))+"  /  "+run.phase;
    $("labHeadline").textContent=run.candidate+" · "+candidate.ok+" of "+candidate.n;
    $("labCopy").textContent=run.result;
    $("labDetail").textContent=dataset==="logs"?
      "RTK OSS 1.4.0 used its log command. Caveman 5.1.0 supplied two separate components. This measures a single response with no retrieval. It does not rank complete assistants.":
      "TOON 4.4.0 used its default SDK. CSV and JSON are compact. The tables are regular and synthetic. All models saw the same question and could reply STOP.";
  }
  listen("datasetTabs","set",value=>{dataset=value;revision=dataset==="logs"?"labels":"new";render()});
  listen("revisionTabs","round",value=>{revision=value;render()});
  render();
}

function setupClient(){
  function render(key){
    choose("hostTabs","host",key);
    const run=byId[key];
    const rows=run.arms.map(arm=>{
      const measurements=run.records.map(r=>r.runs[arm].mcp_ms);
      const stats=arm==="wire"?run.main.all.candidate:run.summary[run.group][arm].all.base;
      const p50=measurements.slice().sort((a,b)=>a-b)[Math.ceil(measurements.length*.5)-1];
      return {arm,stats,p50,mcp:measurements.reduce((a,b)=>a+b,0)/1000};
    });
    const scale=gwD3.scaleLinear().domain([0,gwD3.max(rows,d=>d.stats.elapsed_seconds)]).range([0,100]);
    const selection=gwD3.select("#clientRows").selectAll("button").data(rows,d=>d.arm).join("button")
      .attr("class",d=>"client-row"+(d.arm==="wire"?" highlighted":"")).attr("data-arm",d=>d.arm)
      .on("click",(e,d)=>openComparison(key,d.arm==="wire"?"brief":d.arm));
    selection.each(function(d){
      const row=gwD3.select(this),name=armName(run,d.arm),total=d.stats.elapsed_seconds;
      row.selectAll("*").remove();
      row.attr("title",name+" · MCP "+formatTime(d.mcp)+" · Decision & checks "+formatTime(total-d.mcp));
      row.append("span").text(name);
      const time=row.append("div").attr("class","client-rail");
      const svg=time.append("svg").attr("width","100%").attr("height","18").attr("aria-hidden","true");
      svg.append("rect").attr("width",scale(d.mcp)+"%").attr("height",18).attr("fill","#d17544");
      svg.append("rect").attr("x",scale(d.mcp)+"%").attr("width",scale(total-d.mcp)+"%").attr("height",18).attr("fill","#197965");
      time.append("span").text(formatTime(total));
      row.append("span").text(num(d.stats.tokens));
      row.append("span").text(d.stats.ok+"/"+d.stats.n);
    });
    const first=rows[0],last=rows.at(-1);
    $("clientState").textContent=run.main.verdict==="positive"?"Passed all checks":(run.main.lost?"Lost a correct answer":"Inconclusive");
    $("clientScore").textContent=formatSavings(run.main.all.time_saving,"time")+" total time";
    $("clientConclusion").textContent=run.result;
    $("clientLatency").textContent=first.p50.toFixed(1)+" → "+last.p50.toFixed(1)+" ms";
    $("clientCost").textContent="Median call duration, direct → "+run.candidate.toLowerCase()+". MCP accounted for "+formatTime(first.mcp)+" and "+formatTime(last.mcp)+" of the totals above. "+run.client+".";
  }
  listen("hostTabs","host",render);
  render("logclient");
}

function setupWorkflow(){
  const run=byId.workflow;
  const rows=run.arms.map(arm=>{
    const data=run.records.map(r=>r.runs[arm]);
    const stats=arm==="wire"?run.main.all.candidate:run.summary["All tasks"][arm].all.base;
    return {arm,stats,plan:data.reduce((sum,r)=>sum+r.planning,0),
      mcp:data.reduce((sum,r)=>sum+r.mcp_ms,0)/1000};
  });
  function render(metric){
    const tokens=metric==="tokens";
    const amount=d=>tokens?d.stats.tokens:d.stats.elapsed_seconds;
    const scale=gwD3.scaleLinear().domain([0,gwD3.max(rows,amount)]).range([0,100]);
    const format=tokens?num:formatTime;
    $("ciMetric").textContent=tokens?"Total tokens":"Total time";
    $("ciFirst").textContent=tokens?"First model turn":"MCP call";
    $("ciRest").textContent=tokens?"All later turns":"Model, SDK & checks";
    choose("ciTabs","ci",metric);
    gwD3.select("#ciRows").selectAll("button").data(rows,d=>d.arm).join("button")
      .attr("class",d=>"client-row"+(d.arm==="wire"?" highlighted":"")).attr("data-arm",d=>d.arm)
      .on("click",(e,d)=>openComparison("workflow",d.arm==="wire"?"brief":d.arm))
      .each(function(d){
        const row=gwD3.select(this),total=amount(d),first=tokens?d.plan:d.mcp;
        row.selectAll("*").remove();
        const title=armName(run,d.arm)+" · "+$("ciFirst").textContent+" "+format(first)+" · "+$("ciRest").textContent+" "+format(total-first);
        row.attr("title",title).attr("aria-label",title+" · "+d.stats.turns+" model turns · "+d.stats.ok+" correct of "+d.stats.n);
        row.append("span").text(armName(run,d.arm));
        const rail=row.append("div").attr("class","client-rail");
        const svg=rail.append("svg").attr("width","100%").attr("height","18").attr("aria-hidden","true");
        svg.append("rect").attr("width",scale(first)+"%").attr("height",18).attr("fill","#d17544");
        svg.append("rect").attr("x",scale(first)+"%").attr("width",scale(total-first)+"%").attr("height",18).attr("fill","#197965");
        rail.append("span").text(format(total));
        row.append("span").text(num(d.stats.turns));
        row.append("span").text(d.stats.ok+"/"+d.stats.n);
      });
    $("ciSaving").textContent=tokens?formatSavings(run.main.all.token_saving)+" tokens":formatSavings(run.main.all.time_saving,"time")+" time";
  }
  $("ciConclusion").textContent=run.result;
  $("ciControl").textContent=run.decision;
  listen("ciTabs","ci",render);
  render("tokens");
}
