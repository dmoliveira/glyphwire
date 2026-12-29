"use strict";
(() => {
  const id=key=>document.getElementById(key);
  const {lint}=JSON.parse(id("data").textContent);
  const labels={raw:"Original JSON",minified:"Minified JSON",json:"Column table",fields:"Field table",concise:"Ruff concise"};
  const count=x=>x.toLocaleString("en-US");
  const sec=x=>x.toFixed(2)+" s";
  const percent=x=>x.toFixed(1)+"%";
  function row(values){
    const line=document.createElement("tr");
    for(const v of values){
      const cell=document.createElement("td");
      cell.textContent=v;
      line.append(cell);
    }
    id("lintInventory").append(line);
  }
  for(const [arm,label] of Object.entries(labels)){
    const s=lint.summary[arm];
    row([label,s.ok+" / "+s.n,s.delivered,count(s.tokens),sec(s.elapsed_seconds),sec(s.p50),sec(s.p95),sec(s.p99)]);
    id("lintFormat").add(new Option(label,arm));
  }
  for(const [key,ex] of Object.entries(lint.examples)){
    id("lintExample").add(new Option(key+" · "+ex.count,key));
  }
  function chart(){
    const a=id("lintBase").value,size=id("lintSize").value;
    const c=lint.groups[size][a+"-fields"], s=c[id("lintScope").value];
    id("lintScore").textContent=c.all.base.ok+" → "+c.all.candidate.ok+" of "+c.all.base.n;
    id("lintChange").textContent=c.lost+" lost and "+c.gained+" gained. "+c.extra_turns+" pairs took extra turns at equal or better accuracy. "+c.new_unsafe+" added a wrong location or an unrecognized reply.";
    const plot=gwD3.select("#lintBars");
    id("lintBars").replaceChildren();
    if(!s.base.n){id("lintTime").textContent="No shared successes in this split.";return}
    const ci=s.time_ci?" The 95% interval for time saved is "+percent(s.time_ci[0])+" to "+percent(s.time_ci[1])+".":" Too few tasks for a timing interval.";
    id("lintTime").textContent="Over "+s.base.n+" pairs the field table saved "+percent(s.token_saving)+" of tokens and "+percent(s.time_saving)+" of time."+ci+" Negative savings indicate an increase. "+(size==="all"?"The full comparison is "+c.verdict+".":"Size splits are descriptive.");
    for(const [key,title,format] of [["tokens","Total tokens",count],["elapsed_seconds","Elapsed time",sec]]){
      const max=Math.max(s.base[key],s.candidate[key]);
      const scale=gwD3.scaleLinear().domain([0,max]).range([0,1000]);
      plot.append("div").attr("class","cap").text(title);
      for(const [label,group,color] of [[labels[a],s.base,"#879b89"],[labels.fields,s.candidate,"#096958"]]){
        const heading=plot.append("div").attr("class","between");
        heading.append("strong").text(label);
        heading.append("span").text(format(group[key]));
        const bar=plot.append("svg").attr("viewBox","0 0 1000 19").attr("preserveAspectRatio","none").attr("role","img").attr("aria-label",label+" "+format(group[key]));
        bar.append("rect").attr("width",scale(group[key])).attr("height",19).attr("fill",color).append("title").text(label+" · "+format(group[key]));
      }
    }
  }
  function example(){
    const ex=lint.examples[id("lintExample").value],arm=id("lintFormat").value;
    const key=id("lintExample").value;
    for(const button of document.querySelectorAll("#duplicates button"))
      button.setAttribute("aria-pressed",String(button.dataset.file===key));
    const hits=ex.lines;
    id("lintExplanation").textContent=key+" · "+ex.name+(hits.length>1?" appears on lines "+hits.join(" and ")+". A single line is incorrect.":hits.length?" appears on line "+hits[0]+".":" has no exact match.")+" Both sweeps used the same file.";
    id("lintTarget").textContent="Find "+ex.name+" · Expected "+ex.answer;
    const table=id("lintReplies");
    table.replaceChildren();
    for(const [key,label] of Object.entries(labels)){
      const tr=table.insertRow();
      tr.insertCell().textContent=label;
      if(key===arm) tr.className="selected";
      for(const attempt of ex.sweeps[key]){
        const cell=tr.insertCell();
        const failed=attempt.outcome!=="correct";
        cell.textContent=(failed?"× ":"")+(attempt.reply??"Invalid reply");
        if(failed)cell.className="bad";
        cell.title=attempt.outcome+" · "+sec(attempt.elapsed_seconds)+" · position "+(attempt.pos+1);
      }
    }
    id("lintCode").textContent=ex.source;
    id("lintCode").scrollTo(0,0);
    id("lintSample").textContent=ex.outputs[arm];
    id("lintSample").scrollTo(0,0);
    id("lintAnswers").textContent=ex.sweeps[arm].map((r,i)=>"Sweep "+(i+1)+" returned "+(r.reply??"an invalid reply")+" ("+r.outcome+", "+sec(r.elapsed_seconds)+")."+(r.delivered?"":" Exact delivery was unconfirmed.")).join(" ");
  }
  for(const key of ["lintBase","lintSize","lintScope"])id(key).addEventListener("change",chart);
  for(const key of ["lintExample","lintFormat"])id(key).addEventListener("change",example);
  for(const button of document.querySelectorAll("#duplicates button")){
    button.addEventListener("click",()=>{
      id("lintExample").value=button.dataset.file;
      example();
    });
  }
  id("lintExample").value="lint-10";
  id("lintFormat").value="fields";
  chart();example();
})();
