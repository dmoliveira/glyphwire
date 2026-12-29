"use strict";
const byId=id=>document.getElementById(id);
const D=JSON.parse(byId("data").textContent);
const number=x=>Number(x).toLocaleString("en-US");
const pct=(x,n=1)=>x==null?"—":x.toFixed(n)+"%";
const delta=(x,n=1)=>x==null?"—":(x>0?"−":x<0?"+":"")+pct(Math.abs(x),n);
const interval=(a,b)=>a==null?"unavailable":pct(a)+" to "+pct(b);
const setText=(id,s)=>{byId(id).textContent=s};
const tabs=(id,initial,change)=>{
  const root=byId(id);
  const choose=value=>{
    for(const b of root.querySelectorAll("button")) b.setAttribute("aria-pressed",String(b.dataset.value===value));
    change(value);
  };
  for(const b of root.querySelectorAll("button"))b.addEventListener("click",()=>choose(b.dataset.value));
  choose(initial);
};
function fill(id,records){
  const target=byId(id).tBodies[0];
  target.replaceChildren();
  for(const row of records){
    const line=target.insertRow();
    for(const [index,item] of row.entries()){
      const cell=line.insertCell();
      cell.textContent=item;
      if(index===2 && id==="vocab" || index===1 && ["methods","changes","histories","literal"].includes(id)) cell.className="good";
      if((index===3 && ["vocab","histories","literal"].includes(id) || index===2 && ["methods","changes"].includes(id)) && Number(item)!==0)cell.className="bad";
    }
  }
}
function demo(k){
  const trials={
    again:["Which job failed?","Linux","Failed","Failed","All attempts → linux   ·   Latest → linux","Both readings identify Linux. The host can safely return that ID under this contract."],
    retry:["Which job timed out?","Mac","Timeout","Passed","All attempts → mac   ·   Latest → none","The original timeout and the latest attempt disagree. Ask which attempts count."],
    absent:["Which job was skipped?","All jobs","No skip","No skip","All attempts → none   ·   Latest → none","Nothing matched in the complete history. The caller can report that result."],
    incomplete:["Which job failed?","Evidence","Page 1","Unknown","The host has not finished collecting the run.","The unseen page could change the answer. Finish collecting the data first."],
    changed:["Which job failed?","Windows","Passed","Skipped","The same event ID now has a different status.","An independently stored reference detected a change. Fetch the trusted version again."]
  };
  const [title,name,a,b,interpret,reason]=trials[k];
  const step=(id,label,status)=>{
    const el=byId(id);
    const caption=document.createElement("span"),value=document.createElement("b");
    caption.textContent=label; value.textContent=status;
    if(["Failed","Timeout","Unknown","Skipped"].includes(status))value.className="failed";
    if(status==="Passed")value.className="passed";
    el.replaceChildren(caption,value);
  };
  const milestones=k==="changed"?["Original","Received"]:k==="incomplete"?["Received","Next page"]:["First","Latest"];
  step("before",milestones[0],a);step("after",milestones[1],b);
  setText("simTitle",title+"  /  "+name);
  setText("interpret",interpret);
  setText("output",JSON.stringify(D.demo[k],null,2));
  byId("output").className=D.demo[k].status;
  setText("reason",reason);
}
tabs("scenario","again",demo);
const names={familiar:"Familiar forms",shift:"Mixed requests",challenge:"Hand-written"};
fill("vocab",Object.entries(D.vocabulary).map(([k,d])=>{
  const r=d.book;
  return [names[k],number(r.n),number(r.correct),number(r.wrong),number(r.deferred),number(r.correct)+" / "+number(r.answerable),pct(D.bounds[k]?.risk_upper_pct,3)];
}));
const mixed=D.vocabulary.shift;
setText("reuse","Reusing complete example questions answered "+number(mixed.whole.correct)+" mixed requests correctly. Recombining the approved words added "+number(mixed.book.correct-mixed.whole.correct)+" correct answers with no observed error.");
setText("novel","The exact vocabulary answered none of the "+number(D.new_phrase.answerable)+" answerable requests with new wording. A looser rule that looked for phrase cues released "+number(mixed.anchor.wrong)+" wrong answers across the mixed test.");
setText("limits","The lower bounds on useful answers are "+pct(D.bounds.familiar.useful_lower_pct,2)+" for familiar forms and "+pct(D.bounds.shift.useful_lower_pct,2)+" for mixed requests. Both lower bounds exceeded 75%. Both upper error bounds were below 0.25%.");
let current="smol",phase="primary";
function chart(){
  const trial=D.models[current], data=trial[phase], simple=data.top, calibrated=data.route;
  const keys=["top","route","mixed","anchor","aliases"];
  const shades=["correct","wrong","deferred"];
  const rows=gwD3.select("#bars").selectAll("div.plotrow").data(keys,k=>k).join("div").attr("class","plotrow");
  rows.each(function(k){
    const r=data[k];
    const line=gwD3.select(this),scale=gwD3.scaleLinear().domain([0,r.n]).range([0,100]);
    line.selectAll("*").remove();
    line.append("b").text(D.labels[k]);
    const bar=line.append("div").attr("class","bar").attr("aria-hidden","true");
    const values=line.append("div").attr("class","digits");
    for(const tag of shades){
      bar.append("span").attr("class",tag).style("width",scale(r[tag])+"%").attr("title",number(r[tag])+" "+tag);
      values.append("span").attr("aria-label",r[tag]+" "+tag).text(number(r[tag]));
    }
  });
  const clause=phase==="primary"
    ?" Its one-sided 95% upper error bound was "+pct(calibrated.wrong_upper95_pct,2)+". "+(calibrated.target_met?"Both targets were met.":"It missed the two-part target.")
    :" These hand-written examples have no population error bound.";
  setText("modelNote","On "+calibrated.answerable+" answerable requests, calibration returned "+calibrated.correct+" correct answers versus "+simple.correct+" for the top choice. Wrong replies across all "+calibrated.n+" requests went from "+simple.wrong+" to "+calibrated.wrong+"."+clause);
  fill("methods",D.order.filter(k=>data[k]).map(k=>{
    const r=data[k];
    return [D.labels[k],number(r.correct),number(r.wrong),number(r.deferred),pct(r.useful_pct),pct(r.risk_pct),pct(r.wrong_upper95_pct,2)];
  }));
  setText("reversal","The reverse-order pass changed "+trial.changed.route+" of the 600 calibrated decisions. Calibration took "+trial.calibration.seconds.toFixed(1)+" seconds and "+number(trial.calibration.tokens)+" tokens across "+trial.calibration.n+" additional labeled questions. These costs are separate from the reported test times.");
}
tabs("model","smol",k=>{current=k;chart()});
tabs("split","primary",k=>{phase=k;chart()});
function fault(obj,title,description,names){
  const root=gwD3.select("#faults").append("div").attr("class","fault");
  const info=root.append("article");
  info.append("h3").text(title);
  info.append("p").text(description);
  const data=root.append("div");
  for(const [i,k] of (obj===D.inventory ? ["declared","bound"]:["bound","pinned"]).entries()){
    const r=obj.detectable[k];
    const row=data.append("div").attr("class","failrow");
    const text=row.append("div");
    text.append("span").text(names[i]);
    text.append("b").attr("class",r.released?"":"clean").text(number(r.released)+" / "+number(r.n)+" released");
    row.append("div").attr("class","rail").append("i").style("width",100*r.released/r.n+"%");
  }
}
fault(D.inventory,"A page or constraint goes missing","Eight types of delivery faults. The independent inventory stopped all of them and preserved all 2,400 valid presentations. It could still miss a changed value behind a valid ID.",["Caller declaration","Independent inventory"]);
fault(D.receipts,"A value changes after collection","Ten types of changes on new snapshots. The separately stored reference caught even changes to unrelated fields. All 4,800 equivalent presentations still worked.",["Inventory alone","Inventory + reference"]);
tabs("copyMode","verified",key=>{
  const example=D.copied,metric=D.paired.fresh.first[key];
  const values={
    verified:["Tool → "+example.source+"    /    Model → "+example.model,"The model reported no match for a present ID. This was a lost success in each order, so the comparison failed our zero-loss rule."],
    agreement:["Tool → "+example.source+"    /    Decision → defer","The application compares the final reply with the tool. They disagree, so it withholds the answer. This costs one useful reply."],
    local_verified:["Tool → "+example.source+"    /    Display → "+example.source,"The application already has a verified value for this exact request. It can display that result directly. Simple local lookup was also correct on all 400."]
  };
  setText("copyTitle",values[key][0]);setText("copyWhy",values[key][1]);
  setText("copyCorrect",metric.correct+" correct");setText("copyOther",metric.wrong+" wrong   ·   "+metric.deferred+" deferred");
});
fill("changes",Object.entries(D.git.stages).map(([key,v])=>[
  {prototype:"One mixed menu",literal:"Separate menus",indexed:"Indexed paths"}[key],
  v.correct,v.wrong,v.necessary,v.avoidable
]));
const releaseTags={"psf/requests":"Requests 2.32.5","pallets/flask":"Flask 3.1.2","pytest-dev/pytest":"pytest 8.4.2"};
for(const [id,method] of [["histories","indexed"],["literal","literal"]]){
  const trials=D.projects.filter(x=>x.method===method);
  fill(id,trials.map(x=>[
    releaseTags[x.repository],x.correct,x.nonempty,x.wrong,x.necessary+x.avoidable,
    pct(x.coverage_pct),x.mutations_rejected+" / "+(x.mutations_rejected+x.mutations_accepted)
  ]));
  trials.forEach((x,i)=>{
    const cell=byId(id).tBodies[0].rows[i].cells[0];
    const a=document.createElement("a");
    a.href="https://github.com/"+x.repository+"/tree/"+x.last;
    a.textContent=cell.textContent;cell.replaceChildren(a);
  });
}
const repos=D.projects.filter(x=>x.method==="indexed");
setText("historyNote",repos.filter(x=>x.passed).length+" of 3 projects met all three goals. Each project needed at least 95% of answerable requests answered correctly, no wrong replies and no accepted alterations. Nonempty is a subset of correct. Related commits do not give independent estimates of a future error rate.");
let cohort="fresh",timingScope="all";
function metric(parent,title,figure,detail){
  const cell=document.createElement("div");
  for(const [kind,text] of [["span",title],["b",figure],["small",detail]]){
    const label=document.createElement(kind);label.textContent=text;cell.appendChild(label);
  }
  parent.appendChild(cell);
}
const formatTime=t=>t.toFixed(1)+" s";
const ms=t=>(1000*t).toFixed(2)+" ms";
function paragraph(parent,words){
  const p=document.createElement("p");p.textContent=words;parent.appendChild(p);
}
function cards(parent){
  const m=document.createElement("div");m.className="metrics";parent.appendChild(m);return m;
}
function times(){
  const d=D.paired[cohort],sel=D.timing.find(x=>x.study==="mcp-"+cohort && x.scope===timingScope);
  const root=byId("timing");root.replaceChildren();
  const group=cards(root);
  metric(group,"Correct answers",sel.before_ok+" → "+sel.after_ok,"Out of "+sel.pairs+" matched attempts");
  metric(group,"Total token change",delta(sel.token_saving_pct),number(sel.before_tokens)+" → "+number(sel.after_tokens));
  metric(group,"Elapsed time change",delta(sel.time_saving_pct),formatTime(sel.before_seconds)+" → "+formatTime(sel.after_seconds));
  paragraph(root,"The 95% interval for time saved is "+interval(sel.low95_pct,sel.high95_pct)+". Across both sweeps, "+sel.gained_all+" answers became correct and "+sel.lost_all+" became incorrect. The model needed an extra turn at equal or better accuracy in "+sel.extra_turns_all+" cases.");
  const local=byId("local");local.replaceChildren();
  const first=d.first;
  const raw=d.latency.local_lookup.seconds,v=d.latency.local_verified.seconds;
  const direct=cards(local);
  metric(direct,"Full table + local lookup",ms(raw.p50),"Median per request");
  metric(direct,"Verify at the source",ms(v.p50),"Median per request");
  metric(direct,"Direct time change",delta(d.direct.time_saving),formatTime(raw.total)+" → "+formatTime(v.total));
  paragraph(local,"On the first pass, simple lookup got "+first.local_lookup.correct+" of "+first.local_lookup.n+" correct. The verified path got "+first.local_verified.correct+". Neither needed a model. In the model path, requiring the final ID to match the verified data would have released "+first.agreement.released+" replies and withheld "+first.agreement.deferred+".");
  paragraph(local,"The paired 95% interval for direct time saved was "+interval(...d.direct.time_ci)+". "+(d.direct.time_ci[0]<=0?"There is no clear timing advantage between these two direct paths.":""));
  const total=(key)=>D.sessions.reduce((sum,item)=>sum+item[key],0).toFixed(2)+" s";
  paragraph(local,"Separate setup costs across the two cohorts were "+total("producer_seconds")+" for preparing the trusted inputs, "+total("startup_seconds")+" for starting the client and servers, and "+total("warmup_seconds")+" for warm-up. Verification ran again in each timed call.");
}
tabs("cohort","fresh",k=>{cohort=k;times()});
tabs("timingScope","all",k=>{timingScope=k;times()});
for(const [key,name] of Object.entries({codex:"Codex CLI",claude:"Claude Code",dsh:"DeepSeek Harness",gemini:"Gemini CLI",opencode:"OpenCode",copilot:"GitHub Copilot CLI"})){
  const row=D.clients.find(r=>r.host===key);
  const version=row.version.match(/\d+\.\d+\.\d+(?:-[a-z0-9.]+)?/i);
  const tag=document.createElement("div");
  const h=document.createElement("b"),sub=document.createElement("span");
  h.textContent=name;sub.textContent=(version?version[0]:row.version)+"  ·  3 / 3 delivered";
  tag.append(h,sub);byId("hosts").appendChild(tag);
}
byId("copy").addEventListener("click",async ()=>{
  const cmd=byId("cmd");
  try{
    await navigator.clipboard.writeText(cmd.textContent);setText("copy","Copied");
  }catch{
    const range=document.createRange();range.selectNodeContents(cmd);const selection=window.getSelection();
    selection.removeAllRanges();selection.addRange(range);setText("copy","Text selected");
  }
});
