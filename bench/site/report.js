"use strict";
const $ = id => document.getElementById(id);
const archive = JSON.parse($("archive").textContent);
const {runs, totals} = archive;
const byId = Object.fromEntries(runs.map(run => [run.id, run]));
const wins=runs.filter(r=>r.main.verdict==="positive").length;
$("mainCount").textContent=wins+" of "+runs.length;
$("experimentCount").textContent=runs.length;
$("briefCount").textContent=runs.length+" tests, "+wins+" clear wins.";
const nf = new Intl.NumberFormat("en-US");
const num = value => nf.format(value);
const formatTime = seconds => seconds == null ? "—" : seconds.toFixed(2) + " s";
const signed = (value, suffix="%", places=1) => value == null ? "—" : (value>0?"+":value<0?"−":"")+Math.abs(value).toFixed(places)+suffix;
const formatSavings = (value, unit="tokens") => value == null ? "No pairs" : value === 0 ? "No change" :
  Math.abs(value).toFixed(1)+"% "+(value<0?"more":unit==="tokens"?"fewer":"less");
const interval = values => values ? signed(values[0])+" to "+signed(values[1]) : "not available";
const sequence = idx => String(idx+1).padStart(2,"0");
const capitalize = text => text[0].toUpperCase()+text.slice(1);
const familyNames = {unit:"Unit checks",roundtrip:"Round trips",encoding:"Encoding API",adapters:"Adapters",formats:"Tool formats",analysis:"Analysis code",builds:"CI builds",delivery:"Rollbacks",staff:"Team offices",metrics:"HTTP status",incident:"Error events",routine:"Routine events",repeats:"Test bursts",sequence:"Last retry",issues:"Issue pages",catalog:"Inventory",events:"JSON Lines",logs:"Worker logs",search:"Search hits",tiny:"Tiny control",edit:"Supported edits",unsupported:"Unsupported edits",route:"File routing",lookup:"Travel lookup",repair:"Code repair",handoff:"Agent handoff",source:"Source files",help:"Help articles",absent:"No matching item",checks:"Test results",offices:"Offices",navigate:"Project files",unlisted:"Unlisted feature"};
const familyName = key=>familyNames[key] || key;
const armNames = {tsv:"TSV",text:"Short text",wide:"All rows",lines:"Log rows",keyed:"ID vectors",template:"JSON template",trim:"Caveman trim-2",engine:"Caveman Engine",toon:"TOON",rtk:"RTK OSS log",csv:"CSV",runs:"Exact repeats",alltools:"Filter all tools",brief:"Terse commands",bare:"Bare ID",json:"Minified JSON",english:"English",alpha:"Letter operators",code:"Expression",skill:"Codes + full skill",plain:"Original menu",fixed:"Alphabetical codes",columns:"Direct columns",letters:"Fixed codes only",brief_table:"Terse + tables"};
function armName(run,key){
  if(key==="wire")return run.candidate;
  if(key==="brief"){
    if(["host","guarded","logclient","lookclient","symbols","coder-logs","coder-lookup","coder-git"].includes(run.id))return "Direct MCP";
    if(run.id==="records")return "JSON rows";
    if(["transfer","selective"].includes(run.id))return "Original result";
    if(["grids","rowgrids"].includes(run.id))return "Minified JSON";
    if(["journal","rowlogs","labellogs","workflow"].includes(run.id))return "Original log";
    if(run.group==="edit")return "Terse patch";
  }
  return armNames[key] || key;
}
const node=(tag,txt,cls)=>{
  const n=document.createElement(tag);
  if(txt!=null)n.textContent=txt;
  if(cls)n.className=cls;
  return n;
};
function options(id,items,selected){
  const el=$(id);
  el.replaceChildren(...items.map(([key,label])=>new Option(label,key)));
  if(items.some(([key])=>key===selected)) el.value=selected;
}
function choose(group,field,value){
  $(group).querySelectorAll("button").forEach(button=>button.setAttribute("aria-pressed",String(button.dataset[field]===value)));
}
function listen(group,field,fn){
  $(group).querySelectorAll("button").forEach(b=>b.addEventListener("click",()=>fn(b.dataset[field])));
}
function go(id){
  $(id).scrollIntoView({block:"start"});
}
const inventory = [[totals.experiments,"Experiments"],[num(totals.attempts),"Scored attempts"],[num(totals.turns),"Model calls"],[num(totals.input+totals.output),"Tokens logged"]];
for(const [amount,title] of inventory){
  const cell=node("div");
  cell.append(node("b",amount),node("small",title));
  $("inventory").append(cell);
}
let heroKey="logclient";
function hero(id){
  heroKey=id;
  const r=byId[id], m=r.main.all, a=m.base, b=m.candidate;
  choose("featureTabs","key",id);
  const less=m.token_saving>=0;
  $("heroRate").textContent=Math.abs(m.token_saving).toFixed(1)+"%";
  $("heroRate").style.color=less?"var(--glow)":"var(--peach)";
  $("heroMetric").textContent=less?"fewer tokens":"more tokens";
  $("heroBars").replaceChildren();
  [[armName(r,"brief"),a.tokens],[r.candidate,b.tokens]].forEach(([label,n],i)=>{
    const desc=node("div",null,"between");
    desc.append(node("span",label),node("b",num(n)));
    const bar=node("div",null,i?"cells after":"cells");
    const mark=node("i");
    mark.style.width=100*n/Math.max(a.tokens,b.tokens)+"%";
    if(i&&!less)mark.style.background="var(--peach)";
    bar.append(mark);
    $("heroBars").append(desc,bar);
  });
  const time=formatSavings(m.time_saving,"time")+" time";
  $("heroCaption").textContent=id==="logclient" ?
    `${time}. Both formats scored ${a.ok} of ${a.n}. Includes the tool call and conversion.` :
    id==="workflow" ?
    time+". The model chose and called a CI tool. Both formats scored "+a.ok+" of "+a.n+"." :
    id==="records" ?
    `${time} with ${a.n} of ${a.n} correct in both formats. The filter always chose column JSON.` :
    id==="selection" ? `${time}. Codes passed ${b.ok} of ${a.n} attempts. Terse commands passed ${a.ok}.` :
    `Both passed ${b.ok} of ${a.n}. The compact agent lost ${r.main.lost} earlier successes and used ${b.turns-a.turns} more turns.`;
}
listen("featureTabs","key",hero);
$("heroExplore").onclick=()=>openComparison(heroKey);
hero("logclient");

for(const [title,first,second] of [["Structured logs","logclient","coder-logs"],["Typed lookup","lookclient","coder-lookup"],["Git navigation","symbols","coder-git"]]){
  const card=node("article",null,"replay-card");
  card.append(node("h4",title));
  for(const [id,label] of [[first,"Qwen3 4B"],[second,"Qwen2.5 Coder 1.5B"]]){
    const {all:m,lost,gained}=byId[id].main;
    const btn=node("button",null,"replay-row");
    btn.dataset.replay=id;
    btn.append(node("span",label),node("b",m.base.ok+" → "+m.candidate.ok),
      node("small",formatSavings(m.token_saving)+" tokens"),node("small",lost+" lost · "+gained+" gained", lost?"regressed":"retained"));
    btn.onclick=()=>openComparison(id);
    card.append(btn);
  }
  $("replayGrid").append(card);
}

let phase=runs.findIndex(r=>r.id==="records"), metric="time";
function drawHistory(){
  choose("graphTabs","metric",metric);
  const values=runs.map(run=>{
    const m=run.main.all;
    const value=metric==="time"?m.time_saving:metric==="tokens"?m.token_saving:m.candidate.ok-m.base.ok;
    return {value,bounds:metric==="time"?m.time_ci:null};
  });
  const limit=10*Math.ceil(Math.max(1,...values.flatMap(v=>[v.value,...(v.bounds || [])]).map(Math.abs))/10);
  const pos=x=>50+50*x/limit;
  $("comparisonRange").textContent="−"+limit+"  ·  0  ·  +"+limit;
  $("valueTitle").textContent=metric==="passes"?"Change":"Saved";
  $("chartHint").textContent={
    time:"Dots show elapsed time saved. Lines show 95% intervals. Right of zero means less time. Shorter failed runs can look faster.",
    tokens:"Right of zero means fewer total tokens. The count includes retries and cached input. A token reduction alone does not pass the test.",
    passes:"Change in correct attempts, candidate minus baseline. A zero can conceal different mistakes. Runs have different sample sizes."
  }[metric];
  $("historyRows").replaceChildren();
  runs.forEach((run,i)=>{
    const {value,bounds}=values[i];
    const row=node("button",null,"history-row");
    const text=metric==="passes"?signed(value,"",0):signed(value);
    row.dataset.run=run.id;
    const status=run.main.verdict==="positive";
    row.setAttribute("aria-pressed",String(i===phase));
    row.setAttribute("aria-label",run.name+" "+text+", "+(status?"met all checks":"missed a check"));
    const name=node("span");
    name.append(node("span",sequence(i),"step"),node("i",null,"dot "+(status?"gooddot":"no")),node("span",run.name));
    const track=node("span",null,"axis");
    if(bounds){
      const whisker=node("i",null,"line");
      whisker.style.left=pos(bounds[0])+"%";
      whisker.style.width=(pos(bounds[1])-pos(bounds[0]))+"%";
      track.append(whisker);
      row.title="95% interval from "+interval(bounds);
    }
    const mark=node("i",null,(bounds || value===0?"point":"bar")+(value<0?" negative":""));
    mark.style.left=(bounds?pos(value):Math.min(50,pos(value)))+"%";
    if(!bounds && value!==0)mark.style.width=Math.abs(50-pos(value))+"%";
    track.append(mark);
    row.append(name,track,node("span",text));
    row.onclick=()=>{showStory(i);if(matchMedia("(max-width:910px)").matches)go("story")};
    $("historyRows").append(row);
  });
}
function showStory(i){
  phase=(i+runs.length)%runs.length;
  const r=runs[phase],s=r.main.all,a=s.base,b=s.candidate;
  $("historyRows").querySelectorAll(".history-row").forEach((el,k)=>el.setAttribute("aria-pressed",String(phase===k)));
  $("runPhase").textContent=sequence(phase)+" / "+runs.length+"  ·  "+r.phase;
  $("storyTitle").replaceChildren(node("h3",r.name),node("code",r.example));
  const group=r.group!=="All tasks"?" · "+familyName(r.group).toLowerCase():"";
  const body=$("storyBody");
  const grid=node("div",null,"story-metrics");
  for(const [k,v] of [["Correct / "+a.n,a.ok+" → "+b.ok],["Turns",a.turns+" → "+b.turns],["Tokens saved",signed(s.token_saving)],["Time saved",signed(s.time_saving)]]){
    const cell=node("div");cell.append(node("small",k),node("strong",v));grid.append(cell);
  }
  const stamp=new Intl.DateTimeFormat("en-GB",{day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit",timeZone:"UTC"}).format(new Date(r.started))+" UTC";
  const names=node("p",armName(r,"brief")+" → "+r.candidate,"format-line");
  const metadata=node("p",stamp+" · "+r.attempts+" attempts"+group,"fine");
  body.replaceChildren(node("p",r.goal,"goal"),node("p",r.result),names,grid,node("p",r.decision,"next-step"),metadata);
}
$("prevRun").onclick=()=>showStory(phase-1);
$("nextRun").onclick=()=>showStory(phase+1);
$("storyLink").onclick=()=>openComparison(runs[phase].id);
listen("graphTabs","metric",m=>{metric=m;drawHistory()});
drawHistory();showStory(phase);

let scope="all", inScope=[], visible=[], cursor=0;
const study=()=>byId[$("study").value];
const family=()=>$("family").value;
const base=()=>$("control").value;
const result=()=>study().summary[family()][base()];
const outcome = (a,b) => a.ok ? (b.ok?"both":"lost") : (b.ok?"won":"miss");
const explain={both:"Both passed",miss:"Both failed",lost:"Lost a success",won:"Gained a success"};
function pairs(){
  return study().records.filter(r=>(family()==="All tasks"||family()===r.family)&&r.runs[base()]&&r.runs.wire)
    .map(r=>{
      const a=r.runs[base()],b=r.runs.wire;
      return {r,a,b,flag:outcome(a,b)};
    });
}
function openComparison(id,baseline="brief",group){
  $("study").value=id;
  setStudy(baseline,group);
  go("evidence");
}
function setStudy(preferred="brief",group){
  const r=study();
  options("family",Object.keys(r.summary).map(key=>[key,familyName(key)]),group||r.group);
  setFamily(preferred);
}
function setFamily(preferred){
  const r=study();
  const keys=Object.keys(r.summary[family()]);
  options("control",keys.map(key=>[key,armName(r,key)]),keys.includes(preferred)?preferred:"brief");
  setScope("all");
}
function setScope(next){
  scope=next;
  $("outcomeFilter").value="all";
  choose("scope","scope",next);
  compare();
}
function card(title,big,note,first,second){
  const c=node("article",null,"score");
  c.append(node("div",title,"cap"),node("strong",big),node("div",first+" → "+second,"pair-count"),node("p",note,"fine"));
  $("scorecards").append(c);
}
function diagnosis(cmp,m,names){
  const {all,same}=cmp;
  const reduced=k=>[all,same].every(group=>group[k]>0);
  const criteria=[
    [!cmp.lost, "Keep every baseline success ("+cmp.lost+" lost)."],
    [!cmp.new_unsafe, "Avoid new unsafe proposals ("+cmp.new_unsafe+" added)."],
    [!cmp.extra, "Avoid extra turns on equal or better outcomes ("+cmp.extra+" flagged)."],
    [reduced("token_saving"), "Use fewer tokens overall and on paired successes."],
    [reduced("time_saving"), "Use less time overall and on paired successes."],
    [[all,same].every(x=>x.time_ci && x.time_ci[0]>0), "Keep both 95% intervals for time saved above zero."]
  ];
  const checks=$("checks");
  checks.replaceChildren();
  for(const [ok,label] of criteria) checks.append(node("li",label,ok?"pass":"fail"));
  if(criteria.every(([ok])=>ok)!==(cmp.verdict==="positive"))throw Error("Inconsistent verdict");
  const chart=$("phases");
  chart.replaceChildren();
  const rows=[m.base,m.candidate];
  if(!m.base.n){
    chart.append(node("p","No matched successes to time.","fine"));
    return;
  }
  const max=Math.max(...rows.map(r=>r.prefill_ms+r.decode_ms));
  rows.forEach((r,index)=>{
    const line=node("div",null,"phase"),title=node("div",null,"between"),bar=node("div",null,"phase-track");
    const label=formatTime(r.prefill_ms/1000)+" + "+formatTime(r.decode_ms/1000);
    title.append(node("b",names[index]),node("span",label));
    for(const ms of [r.prefill_ms,r.decode_ms]){
      const seg=node("i");seg.style.width=max?99.5*ms/max+"%":"0";bar.append(seg);
    }
    line.append(title,bar);chart.append(line);
  });
  const legend=node("div",null,"phase-legend");
  legend.append(node("span","Reading input"),node("span","Generating output"));
  chart.append(legend);
}
function compare(){
  const r=study(),cmp=result(),m=cmp[scope],a=m.base,b=m.candidate;
  $("decision").className="tag "+(cmp.verdict==="positive"?"good":cmp.verdict==="failed"?"caution":"");
  $("decision").textContent=({positive:"Met all checks",failed:"Missed a check",inconclusive:"Time uncertain"})[cmp.verdict];
  const names=[armName(r,base()),r.candidate];
  diagnosis(cmp,m,names);
  $("whatChanged").textContent=names.join(" → ")+"  ·  "+a.n+" pairs";
  $("evidenceNote").textContent=r.description+" "+(scope==="same"?"The verdict covers all pairs, including failures.":"All attempts include retries and early exits.");
  $("scorecards").replaceChildren();
  const delta=b.ok-a.ok;
  if(a.n){
    card("Correct attempts",delta===0?"Same total":Math.abs(delta)+(delta>0?" more":" fewer"),
      scope==="same"?"Both formats were correct in this subset.":`${cmp.lost} lost successes and ${cmp.gained} new successes.`,a.ok+" / "+a.n,b.ok+" / "+b.n);
    card("Total tokens",formatSavings(m.token_saving),"All input and generated tokens.",num(a.tokens),num(b.tokens));
    card("Elapsed time",formatSavings(m.time_saving,"time"),"95% interval for time saved, "+interval(m.time_ci)+".",formatTime(a.elapsed_seconds),formatTime(b.elapsed_seconds));
  }else $("scorecards").append(node("p","Neither format succeeded on the same attempt."));
  $("metrics").replaceChildren();
  for(const [i,row] of [a,b].entries()){
    const tr=node("tr");
    [names[i],num(row.prompt_tokens),num(row.cached_prompt_tokens),num(row.completion_tokens),row.turns,row.tool_calls,row.invalid,row.unsafe,...["p50","p95","p99"].map(k=>row[k]===null?"—":row[k].toFixed(3))]
      .forEach(v=>tr.append(node("td",v)));
    $("metrics").append(tr);
  }
  $("changes").textContent=`Faster on ${m.faster} of ${a.n} pairs shown. Across all pairs, ${cmp.extra} had extra turns at equal or better outcomes.`;
  inScope=pairs().filter(p=>scope==="all"||p.flag==="both");
  if(inScope.length!==a.n)throw Error("Pair count and report disagree");
  filterPairs();
}
function filterPairs(){
  const filter=$("outcomeFilter").value;
  visible=inScope.filter(p=>filter==="all"||p.flag===filter||(filter==="retry"&&(p.a.retry||p.b.retry))||(filter==="invalid"&&(p.a.invalid||p.b.invalid)));
  const map=$("pairMap");map.replaceChildren();
  visible.forEach(({r,flag},i)=>{
    const tile=node("button",null,"tile "+flag);
    tile.title=r.task+", sweep "+(r.rep+1)+", "+explain[flag];
    tile.setAttribute("aria-label",tile.title);
    tile.onclick=()=>{
      // Keep arrow navigation available after a pointer selection in WebKit.
      tile.focus({preventScroll:true});
      showPair(i);
    };
    tile.onkeydown=e=>{
      if(!["ArrowLeft","ArrowRight"].includes(e.key))return;
      e.preventDefault();showPair(i+(e.key==="ArrowRight"?1:-1));map.children[cursor].focus();
    };
    map.append(tile);
  });
  if(!visible.length)map.append(node("p","No matching pair. Try all outcomes or all pairs.","fine"));
  $("pairLegend").replaceChildren();
  for(const flag of ["both","miss","won","lost"]){
    const item=node("div",null,"legend-item");
    item.append(node("i",null,flag),node("span",explain[flag]),node("b",inScope.filter(p=>p.flag===flag).length));
    $("pairLegend").append(item);
  }
  $("pairsShown").textContent=filter==="all" ? "" : "Showing "+visible.length+" of "+inScope.length+" pairs. The totals above cover all outcomes in this comparison.";
  $("exportPairs").disabled=!visible.length;
  $("exportPairs").textContent="Export "+visible.length+(visible.length===1?" pair":" pairs")+" ↓";
  const loss=visible.findIndex(p=>p.flag==="lost");
  drawPairs();
  showPair(Math.max(0,loss));
}
function showPair(idx){
  cursor=visible.length?(idx+visible.length)%visible.length:0;
  markPoint();
  $("pairMap").querySelectorAll("button").forEach((n,k)=>n.setAttribute("aria-pressed",String(k===cursor)));
  $("previous").disabled=$("next").disabled=visible.length<=1;
  $("pairDetail").replaceChildren();
  if(!visible.length){$("pairTitle").textContent="No pair to inspect";return}
  const {a,b,r,flag}=visible[cursor],run=study();
  $("pairTitle").textContent=r.task+"  /  Sweep "+(r.rep+1)+"  ·  "+(cursor+1)+" of "+visible.length;
  const detail=$("pairDetail");
  detail.append(node("p",run.questions[r.task]));
  if(run.where) detail.append(node("pre","All arms · where="+JSON.stringify(run.where[r.task])));
  for(const [key,item] of [[base(),a],["wire",b]]){
    const section=node("div",null,"response"),line=node("div",null,"between");
    line.append(node("b",armName(run,key)+" · "+item.outcome.replaceAll("_"," "),item.ok?"ok":"err"),
       node("span",num(item.tokens)+" tokens · "+formatTime(item.seconds),"fine"));
    section.append(line,node("pre",item.responses.map((v,j)=>item.responses.length>1?(j+1)+"  "+v:v).join("\n")));
    if(item.mcp_ms!=null) section.append(node("p","MCP transport · "+item.mcp_ms.toFixed(2)+" ms","fine"));
    const source=item.tool_text||run.packets?.[r.task]?.[key];
    if(source){
      const details=node("details",null,"packet");
      details.append(node("summary","Read the tool text"),node("pre",source));
      section.append(details);
    }
    detail.append(section);
  }
  detail.append(node("p",explain[flag]+". "+armName(run,a.pos<b.pos?base():"wire")+" ran first in this pair.","fine"));
}
options("study",runs.map((r,i)=>[r.id,sequence(i)+" · "+r.name]),"holdout");
$("study").onchange=()=>setStudy();
$("family").onchange=()=>setFamily(base());
$("control").onchange=()=>setScope("all");
listen("scope","scope",setScope);
$("outcomeFilter").onchange=filterPairs;
$("previous").onclick=()=>showPair(cursor-1);
$("next").onclick=()=>showPair(cursor+1);
document.querySelectorAll("[data-open]").forEach(button=>button.onclick=()=>openComparison(button.dataset.open,button.dataset.base));
setStudy();
setupCharts();

let letter="J";
options("operation",Object.keys(archive.heads).map(k=>[k,capitalize(k)]),"read");
function vocabulary(focus=false){
  const key=$("operation").value, tokens=Object.entries(archive.tokenizers);
  const letterCost=ref=>tokens.every(([,probe])=>probe[key].includes(ref));
  const prefix=archive.heads[key],letters=Array.from("ABCDEFGHIJKLMNOPQRSTUVWXYZ");
  const pad=$("keypad");
  pad.replaceChildren();
  letters.forEach(ref=>{
    const text=prefix+ref, valid=letterCost(ref);
    const button=node("button",text,valid?"single":"split");
    button.setAttribute("aria-label",text+(valid?", one token on all three":", splits on at least one"));
    button.setAttribute("aria-pressed",String(letter===ref));
    button.onclick=()=>{letter=ref;vocabulary(true)};
    pad.append(button);
  });
  if(focus)pad.querySelector("[aria-pressed=true]").focus({preventScroll:true});
  $("activeCode").textContent=prefix+letter;
  $("codeCost").replaceChildren();
  tokens.forEach(([name,probe])=>{
    const one=probe[key].includes(letter),row=node("div");
    row.append(node("span",name.startsWith("Qwen")?"Qwen3 4B":name),node("b",one?"1 token":"Split",one?"bright":"amber"));
    $("codeCost").append(row);
  });
  const meaning={read:"Read file",search:"Search file",test:"Run suite",finding:"Report a finding in",choose:"Choose item",patch:"Replace a line in"};
  const extra={search:" Add a quoted search string.",finding:" Add a line number.",patch:" Add a line number and replacement."};
  $("codeExplanation").textContent=meaning[key]+" "+letter+"."+(extra[key]||"")+" "+letters.filter(letterCost).length+" of 26 codes fit one token across all three probes. Bind handles before sending the menu.";
}
$("operation").onchange=()=>vocabulary();vocabulary();

function instructions(id){
  choose("promptTabs","instruction",id);
  const r=byId[id], plain=id==="guided"?"plain":"wire";
  const rows=$("instructionRows");rows.replaceChildren();
  const original = plain==="plain" ? r.summary["All tasks"].plain.all.base : r.main.all.candidate;
  const entries=[["Original menu",original]];
  if(plain==="plain"){
    entries.push(["Menu + short cue",r.main.all.candidate]);
  }
  entries.push(["Menu + full skill",r.summary["All tasks"].skill.all.base]);
  entries.forEach(([name,stats])=>{
    const tr=node("tr");
    [name,stats.ok+" / "+stats.n,stats.invalid,num(stats.tokens),formatTime(stats.elapsed_seconds)]
      .forEach(x=>tr.append(node("td",x)));
    rows.append(tr);
  });
  $("instructionText").textContent=id==="instructions"?
    "The full skill reduced format retries by 38. It also lost eight earlier successes and cost 28% more total tokens.":
    "The questions stayed the same. The order and distractors changed. A short formatting cue helped, but the full skill still achieved the most correct replies.";
  const d=r.echo[plain];
  $("echoText").textContent=`On the original code menu, ${d.echoes.length} first replies matched a whole row exactly. Accepting those copies projects ${d.projected_correct} of ${d.n} correct instead of ${d.correct}, with ${num(d.projected_tokens)} retained tokens instead of ${num(d.tokens)}.`;
}
listen("promptTabs","instruction",instructions);instructions("instructions");
$("machine").textContent=`Qwen3 4B Instruct 2507 and Qwen2.5 Coder 1.5B Instruct · Q4_K_M · llama.cpp ${runs[0].build}. One local slot, temperature zero, two reversed sweeps per case.`;

function saveFile(name,mime,content){
  const link=document.createElement("a");
  const url=URL.createObjectURL(new Blob([content],{type:mime}));
  link.href=url;link.download=name;
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1500);
}
function csv(filename,data){
  // Export bounded identifiers, outcomes and numeric measurements only.
  const quote=v=>'"'+String(v).replaceAll('"','""')+'"';
  saveFile(filename,"text/csv;charset=utf-8",data.map(row=>row.map(quote).join(",")).join("\r\n")+"\r\n");
}
const header=["study","family","task","sweep","arm","order","passed","outcome","input","cached","output","total","turns","tools","retried","invalid","unsafe","seconds"];
function csvRow(s,r,k,v){
  return [s.id,r.family,r.task,r.rep+1,k,v.pos+1,v.ok,v.outcome,v.input,v.cached,v.output,v.tokens,v.turns,v.tools,v.retry,v.invalid,v.unsafe,v.seconds];
}
$("csv").onclick=()=>{
  const data=[header];
  for(const r of runs)for(const rec of r.records)for(const [name,value] of Object.entries(rec.runs))data.push(csvRow(r,rec,name,value));
  if(data.length!==totals.attempts+1)throw Error("unexpected attempt count");
  csv("glyphwire-attempts.csv",data);
};
$("exportPairs").onclick=()=>{
  const data=[header];
  for(const {r,a,b} of visible)data.push(csvRow(study(),r,base(),a),csvRow(study(),r,"wire",b));
  csv("glyphwire-"+study().id+"-"+base()+"-"+scope+"-"+$("outcomeFilter").value+".csv",data);
};
$("exportSummary").onclick=()=>{
  const data=runs.map(({records,questions,packets,...rest})=>rest);
  saveFile("glyphwire-comparisons.json","application/json",JSON.stringify({totals,runs:data},null,2)+"\n");
};
const elapsedLabel=us=>us<1000?Math.round(us)+" µs":(us/1000).toFixed(us<10000?3:2)+" ms";
for(const [arm,label] of [["raw","JSON rows"],["direct","Direct columns"],["auto","Auto filter"]]){
  const item=archive.prep[arm],row=node("tr");
  [label,...[item.cpu_us.p50,item.wall_us.p50,item.wall_us.p95].map(elapsedLabel)].forEach(v=>row.append(node("td",v)));
  $("prepRows").append(row);
}
const navLinks=Array.from(document.querySelectorAll('nav a[href^="#"]'));
const anchors=navLinks.map(a=>document.querySelector(a.hash));
function trackNav(){
  let active=-1;
  anchors.forEach((target,i)=>{if(target.getBoundingClientRect().top<innerHeight*0.35)active=i});
  if(innerHeight+scrollY>=document.documentElement.scrollHeight-2)active=anchors.length-1;
  navLinks.forEach((a,i)=>a.classList.toggle("current",i===active));
}
addEventListener("scroll",trackNav,{passive:true});
addEventListener("resize",trackNav);
trackNav();

// The print view always uses the reference comparisons, independent of screen filters.
function briefStat(el,label,value){
  const field=node("div",null,"brief-stat");
  field.append(node("b",value),node("span",label));
  el.append(field);
}
for(const [amount,label] of inventory)briefStat($("briefStats"),label,amount);
function briefBand(id,run){
  const m=run.main.all,a=m.base,b=m.candidate;
  const bar=node("div",null,"brief-band");
  briefStat(bar,"Correct per format",a.ok+" → "+b.ok+" / "+a.n);
  briefStat(bar,"Total tokens",num(a.tokens)+" → "+num(b.tokens));
  briefStat(bar,"Tokens saved",m.token_saving.toFixed(1)+"%");
  briefStat(bar,"Time saved",m.time_saving.toFixed(1)+"%");
  $(id).append(bar);
}
briefBand("briefData",byId.logclient);
briefBand("briefRoute",byId.selection);
runs.forEach((r,i)=>{
  const pass=r.main.verdict==="positive",m=r.main.all;
  const row=node("tr",null,pass?"clear":"");
  const percent=v=>(v>0?"+":"")+v.toFixed(1)+"%";
  row.append(node("td",sequence(i)+"    "+r.name),node("td",m.base.n),
    node("td",m.base.ok+" → "+m.candidate.ok),
    node("td",percent(m.token_saving),m.token_saving<0?"bad":""),
    node("td",percent(m.time_saving),m.time_saving<0?"bad":""),
    node("td",pass?"Pass":"No"));
  $("briefRows").append(row);
});
document.querySelectorAll(".print-brief").forEach(button=>button.onclick=()=>window.print());
