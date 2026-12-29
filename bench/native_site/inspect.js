"use strict";
(() => {
  const get=id=>document.getElementById(id);
  const {edits,navigation:nav}=JSON.parse(get("data").textContent);
  const pretty=n=>n.toLocaleString("en-US");
  const signed=n=>n>0?"+"+n.toFixed(1):n.toFixed(1);
  const sec=n=>n.toFixed(3)+" s";
  const toggles=Array.from(get("checks").querySelectorAll("button"));
  const total=edits.counts.original;
  get("localCounts").textContent="On the same 32 functions, this rule made "+total.preview+" previews and held "+total.held+" originals. All passed "+pretty(edits.counts.original_unseen)+" withheld input checks in total. The allowed choices and trusted examples were known in advance.";
  let mask=15;
  function preview(){
    toggles.forEach(b=>b.setAttribute("aria-pressed",String(!!(Number(b.dataset.choice)&mask))));
    const choice=edits.variants[String(mask)+get("menu").value];
    const status=choice?.result.status;
    const missing=mask===4 && get("menu").value==="1";
    get("rivalWarning").hidden=!missing;
    get("rivalWarning").textContent=missing?"A menu-only check would accept age ≤ 18. It fits the single example and fails on all 1,152 unseen inputs. Turn on age 19 to expose the missing option.":"";
    const text={
      held:"The existing code passes every visible example. It still gets age 18 wrong.",
      ambiguous:"Two listed comparisons pass. Add an example on either side of 18 to separate them.",
      "no-match":"Both available comparisons failed. The host must expand the menu or ask for help.",
      "needs-check":"A rule outside the menu also fits. Get a trusted expected result for age "+choice?.result.input+" before proposing a change.",
      preview:"All rules that fit in the nine-operator grammar agree. Review the preview. An exception outside this grammar could still matter."
    };
    get("proposal").textContent=status==="preview"?"preview\n"+choice.result.source.trimEnd():(status||"no tests");
    get("proposalReason").textContent=text[status]||"The command rejects an empty test set. Turn on at least one example.";
  }
  toggles.forEach(b=>b.addEventListener("click",()=>{mask^=Number(b.dataset.choice);preview()}));
  get("menu").addEventListener("change",preview);
  get("trap").addEventListener("click",()=>{mask=4;get("menu").value="1";preview()});
  preview();
  const labels={index:"Full JSON index",text:"Full text index",literal:"Exact text lookup",installed:"Glyphwire lookup"};
  const metrics=get("navMetric"),against=get("navAgainst"),name=get("navName");
  for(const [key,q] of Object.entries(nav.tasks)){
    name.add(new Option(q.name+" · "+q.scope,key));
  }
  const scores=Object.entries(nav.summary);
  function draw(){
    const field=metrics.value;
    const isScore=["ok","delivered"].includes(field),isTail=["p50","p95","p99"].includes(field);
    const max=isScore?scores[0][1].n:Math.max(...scores.map(([,s])=>s[field]));
    const scale=gwD3.scaleLinear().domain([0,max]).range([0,1000]);
    get("navHint").textContent=isScore?"Higher is better. An exact delivery requires one tool call with the expected name, arguments and data.":isTail?"Shorter waits are better. The 99th percentile is the single slowest run in this sample.":"Lower totals indicate less work. Check for lost answers before interpreting the result.";
    get("navChart").replaceChildren();
    for(const [key,row] of scores){
      const value=row[field];
      const text=isScore?value+" / "+row.n:isTail?sec(value):field==="elapsed_seconds"?value.toFixed(2)+" s":pretty(value);
      const card=gwD3.select("#navChart").append("div").attr("data-view",key);
      const heading=card.append("div").attr("class","between");
      heading.append("strong").text(labels[key]);
      heading.append("span").text(text);
      const bar=card.append("svg").attr("viewBox","0 0 1000 19").attr("preserveAspectRatio","none").attr("role","img").attr("aria-label",labels[key]+" "+text);
      bar.append("rect").attr("width",1000).attr("height",19).attr("fill","#e0e6da");
      bar.append("rect").attr("width",scale(value)).attr("height",19).attr("fill",key==="installed"?"#096958":"#849e8c").append("title").text(text);
    }
  }
  function contrast(){
    const c=nav.groups[against.value+"-installed"],s=c.all;
    get("navScore").textContent=s.base.ok+" → "+s.candidate.ok+" correct out of "+s.base.n;
    get("navChanges").textContent=c.lost+" lost and "+c.gained+" gained. "+c.extra_turns+" pairs added turns at equal or better accuracy. "+c.new_unsafe+" added a wrong location or an unrecognized answer.";
    get("navLimits").textContent="Tokens saved "+signed(s.token_saving)+"%. Time saved "+signed(s.time_saving)+"% (95% interval "+signed(s.time_ci[0])+"% to "+signed(s.time_ci[1])+"%). Negative values mean an increase. The result is "+c.verdict+".";
  }
  function show(){
    const q=nav.tasks[name.value];
    get("navTarget").textContent="Expected  "+q.target;
    const body=get("navAnswers");
    body.replaceChildren();
    for(const [key,label] of Object.entries(labels)){
      const row=document.createElement("tr"),tool=document.createElement("td");
      tool.textContent=label;
      row.append(tool);
      for(const run of q.runs){
        const cell=document.createElement("td"),detail=document.createElement("small"),s=run[key];
        cell.textContent=s.reply??"Invalid reply";
        if(s.outcome!=="correct")cell.className="bad";
        detail.textContent=(s.delivered?(s.outcome==="correct"?"Correct":"Wrong"):"Delivery failed")+" · "+sec(s.time);
        cell.append(detail);
        row.append(cell);
      }
      body.append(row);
    }
  }
  const d=nav.direct;
  get("navDirect").textContent="A script can call glyphwire symbols directly. The installed CLI returned all "+d.verified+" expected records with zero model calls. A fresh process took "+sec(d.p50)+" at the median and "+sec(d.p95)+" at p95. This route needs the exact name and file list up front.";
  metrics.addEventListener("change",draw);
  against.addEventListener("change",contrast);
  name.addEventListener("change",show);
  draw();
  contrast();
  show();
})();
