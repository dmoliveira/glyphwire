"use strict";
(() => {
  const byId=id=>document.getElementById(id);
  const data=JSON.parse(byId("data").textContent);
  const pretty=n=>n.toLocaleString("en-US");
  const sign=v=>v>0?"+"+v.toFixed(1):v.toFixed(1);
  const colors=["#096958","#d37739","#98aa91"];
  const states={pass:["✓","Both right"],lost:["−","Lost"],gain:["+","Gained"],miss:["×","Both wrong"]};
  const trans={correct:"Correct",unchanged:"No change",unnecessary:"Unneeded edit",missed:"Missed fix",incorrect:"Wrong edit",invalid:"Invalid reply",tool:"Tool failed",client:"Client error"};
  const node=(tag,text="",cls="")=>{
    const n=document.createElement(tag);
    n.textContent=text;
    if(cls)n.className=cls;
    return n;
  };
  const select=byId("pair"),size=byId("size"),scope=byId("subset");
  let pairs=[],focus=0;
  const key=()=>select.value.split("-");
  const contrast=()=>data.groups[size.value][select.value];
  for(const name of Object.keys(data.groups.all)){
    const label=name.split("-").map(v=>data.labels[v]).join(" → ");
    select.add(new Option(label,name));
  }
  function renderCase(i){
    focus=i;
    const [a,b]=key(),p=pairs[i],task=data.tasks[p.task];
    for(const [j,el] of Array.from(byId("marks").children).entries())el.setAttribute("aria-pressed",i===j?"true":"false");
    byId("caseId").textContent=p.task+" · Sweep "+(p.rep+1);
    byId("source").textContent=task.source.trimEnd();
    byId("target").textContent=(task.target==="STOP"?"All tests pass. Leave the function unchanged.":"Correct operator  "+task.target+"  ·  "+task.failed+" of "+task.size+" tests fail.")+" "+data.labels[p.runs[a].pos<p.runs[b].pos?a:b]+" ran first.";
    byId("responses").replaceChildren();
    byId("samples").replaceChildren();
    for(const arm of [a,b]){
      const r=p.runs[arm],card=node("div","","reply"),head=node("div","","between");
      head.append(node("span",data.labels[arm]),node("span",trans[r.outcome],r.outcome==="correct"?"status ok":"status"));
      card.append(head,node("code",r.reply===null?"Outside vocabulary":r.reply),
        node("p",pretty(r.tokens)+" tokens · "+r.time.toFixed(3)+" s · "+r.turns+" turn"+(r.turns===1?"":"s")));
      byId("responses").append(card);
      const pre=node("pre",r.delivered?task.logs[["raw","tsv"].includes(arm)?arm:"labels"]:"Exact delivery unconfirmed");
      pre.tabIndex=0;
      pre.setAttribute("aria-label",data.labels[arm]+" tool data");
      byId("samples").append(node("div",data.labels[arm],"cap"),pre);
    }
  }
  byId("next").addEventListener("click",()=>renderCase((focus+1)%pairs.length));
  function compare(){
    const [a,b]=key(),c=contrast();
    pairs=data.rows.filter(r=>size.value==="all"||String(data.tasks[r.task].size)===size.value);
    const counts={pass:0,lost:0,gain:0,miss:0};
    byId("marks").replaceChildren();
    byId("legend").replaceChildren();
    for(const [i,p] of pairs.entries()){
      const before=p.runs[a].outcome==="correct",after=p.runs[b].outcome==="correct";
      const k=before?(after?"pass":"lost"):(after?"gain":"miss");
      counts[k]++;
      const mark=node("button",states[k][0],k);
      mark.title=p.task+" · sweep "+(p.rep+1)+" · "+states[k][1];
      mark.setAttribute("aria-label",mark.title);
      mark.addEventListener("click",()=>renderCase(i));
      byId("marks").append(mark);
    }
    for(const [k,n] of Object.entries(counts)){
      const chip=node("span");
      chip.append(node("b",states[k][0],"symbol "+k),node("span",n+" "+states[k][1].toLowerCase()));
      byId("legend").append(chip);
    }
    byId("totalPairs").textContent=pairs.length+" pairs · "+pairs.length/2+" functions";
    byId("conclusion").textContent="Correct answers went from "+c.all.base.ok+" to "+c.all.candidate.ok+" of "+pairs.length+". "+c.extra_turns+" pairs added turns at equal or better accuracy. "+c.new_unsafe+" introduced an unnecessary edit. "+(size.value==="all"?"Verdict for this comparison is "+c.verdict+".":"This size split is descriptive.");
    renderCase(0);
    timing();
  }
  function timing(){
    const [a,b]=key(),s=contrast()[scope.value],x=s.base,y=s.candidate;
    byId("left").textContent=data.labels[a];
    byId("right").textContent=data.labels[b];
    const bars=byId("bars"),metrics=byId("metrics");
    bars.replaceChildren();
    metrics.replaceChildren();
    if(!x.n){
      byId("comparison").textContent="No pairs passed in both formats.";
      byId("interval").textContent="";
      return;
    }
    const scale=gwD3.scaleLinear().domain([0,Math.max(x.elapsed_seconds,y.elapsed_seconds)]).range([0,1000]);
    byId("comparison").textContent=x.n+" pairs · "+s.faster+" faster with "+data.labels[b]+".";
    function plot(name,run){
      const line=node("div","","bar");
      const title=node("div","","between");
      title.append(node("strong",data.labels[name]),node("span",run.elapsed_seconds.toFixed(2)+" s"));
      line.append(title);
      bars.append(line);
      const svg=gwD3.select(line).append("svg").attr("viewBox","0 0 1000 27").attr("preserveAspectRatio","none").attr("role","img");
      const first=run.prefill_ms/1000,second=run.decode_ms/1000;
      const parts=[first,second,Math.max(0,run.elapsed_seconds-first-second)];
      const labels=["Input processing","Generation","Other time"];
      const text=parts.map((p,i)=>labels[i]+" "+p.toFixed(2)+" seconds");
      svg.attr("aria-label",text.join(", "));
      let offset=0;
      for(const [i,d] of parts.entries()){
        svg.append("rect").attr("x",scale(offset)).attr("width",scale(d)).attr("height",27)
          .attr("fill",colors[i]).append("title").text(text[i]);
        offset+=d;
      }
    }
    plot(a,x);plot(b,y);
    const rows=[
      ["Attempts",r=>pretty(r.n)],
      ["Total tokens",r=>pretty(r.tokens)],
      ["Input tokens",r=>pretty(r.prompt_tokens)],
      ["Generated tokens",r=>pretty(r.completion_tokens)],
      ["Tool calls",r=>pretty(r.tool_calls)],
      ["Model turns",r=>pretty(r.turns)],
      ["Median wait",r=>r.p50.toFixed(3)+" s"],
      ["95th percentile",r=>r.p95.toFixed(3)+" s"],
      ["99th percentile",r=>r.p99.toFixed(3)+" s"]
    ];
    for(const [label,get] of rows){
      const tr=node("tr");
      tr.append(node("td",label),node("td",get(x)),node("td",get(y)));
      metrics.append(tr);
    }
    const ci=s.time_ci?" The 95% interval for time saved spans "+sign(s.time_ci[0])+"% to "+sign(s.time_ci[1])+"%.":" Too few distinct tasks for an interval.";
    byId("interval").textContent="Savings were "+sign(s.token_saving)+"% for tokens and "+sign(s.time_saving)+"% for time. Negative values mean an increase."+ci+" Each resample keeps both sweeps of a function together when available. With this sample size, p99 is the slowest observation.";
  }
  select.addEventListener("change",compare);
  size.addEventListener("change",compare);
  scope.addEventListener("change",timing);
  compare();
})();
