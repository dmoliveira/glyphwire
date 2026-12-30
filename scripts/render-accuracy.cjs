// Offline presentation derived from the same validated figures as the report.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const preview=process.argv.includes("--preview");
const dest=preview?".local/accuracy/":"docs/accuracy/";
const art=".local/accuracy-check";
fs.mkdirSync(art,{recursive:true});
const html=fs.readFileSync(dest+"index.html","utf8");
const data=JSON.parse(html.match(/<script type="application\/json" id="data">(.+?)<\/script>/s)[1]);
const logo=html.match(/<svg [^>]*>.*?<\/svg>/s)[0];
const css=fs.readFileSync("bench/accuracy_site/slides.css","utf8");
const url="https://dmoliveira.github.io/glyphwire/accuracy/";
const label="dmoliveira.github.io/glyphwire/accuracy";
const repo="https://github.com/dmoliveira/glyphwire";
const n=x=>x.toLocaleString("en-US");
const percent=x=>x.toFixed(1)+"%";
const models=["coder","smol"];
const display={coder:"Qwen2.5 Coder 1.5B",smol:"SmolLM2 1.7B"};
const fmt=(x)=>String(x).padStart(2,"0");
const top=tag=>`<div class="top"><a href="${repo}" class="brand">${logo}Glyphwire</a><span>${tag}</span></div>`;
const flow=(middle,signal,value,bad=false)=>`<div class="flow"><div><small>Tool value</small><strong>N</strong></div><span>→</span><div><small>${middle}</small><strong class="${bad?'fail':''}">${signal}</strong></div><span>→</span><div><small>Displayed</small><strong class="${bad?'fail':'fix'}">${value}</strong></div></div>`;
const numbers=items=>`<div class="numbers">${items.map(([num,desc])=>`<div><div class="value sm">${num}</div><small>${desc}</small></div>`).join('')}</div>`;
const score=(lines,columns=["Method","Correct","Wrong","Held"])=>`<div class="table">${[columns,...lines].map((line,i)=>`<div class="row ${i===lines.length?'focus':''}">${line.map(v=>`<span>${v}</span>`).join('')}</div>`).join('')}</div>`;
const stats=(label,row)=>[label,n(row.ok),n(row.errors.wrong||0),n(row.errors.held||0)];
const band=parts=>`<div class="band">${parts.filter(([v])=>v).map(([v,c])=>`<div style="flex:${v};background:${c}"></div>`).join('')}</div><div class="legend">${parts.map(([v,c,d])=>`<span><i style="background:${c}"></i><strong>${n(v)}</strong> ${d}</span>`).join('')}</div>`;
const q0=data.models.coder.sets.regression.arms;
const s1=data.models.smol.sets.new;
const s2=data.models.smol.sets.echo;
const ci=data.jobs.all;
const external=data.intents.scores.checked;
assert.equal(q0.copy.ok,798);
assert.equal(s1.arms.reference.errors.held,12);
assert.equal(s2.arms.echo.ok,1200);
assert.equal(s2.arms.copy.errors.wrong,92);
assert.equal(ci.id+ci.positive_count+ci.zero_count+ci.missing,1076);
assert.equal(ci.necessary,124);
assert.equal(ci.observed_jobs,1609);
assert.equal(data.models.coder.sets.echo.arms.echo.errors.held,1072);
assert.equal(data.models.coder.sets.profile.comparisons.copy.lost,46);
assert.equal(data.workflows.coder.groups.available.arms.literal.ok,0);
assert.equal(data.workflows.coder.groups.available.arms.pointer.ok,0);
assert.equal(data.transfer.coder.groups.available.arms.pointer.ok,1050);
assert.equal(data.transfer.coder.groups.available.arms.literal.ok,0);
assert.equal(external.correct,53);
assert.equal(external.wrong,0);
if(!preview){
  assert(models.every(k=>data.models[k].sets.echo));
  assert(models.every(k=>data.workflows[k] && data.transfer[k] && data.models[k].sets.profile));
}
const cover=`<section class="cover dark">
  ${top("Agent experiments &nbsp; / &nbsp; 05")}
  <h1>The model saw <em>N.</em><br>It answered <span class="warm">STOP.</span></h1>
  <p class="small">When a tool knows the answer, should an AI agent copy it?<br>Two local models, 1,609 public CI jobs and the cases that failed.</p>
</section>`;
const slides=[];
const page=(theme,section,content)=>slides.push({theme,section,content});
page("dark","The one-letter error",`
<div class="eyebrow">One ID · Two different outcomes</div>
<h1>The model saw <em>N.</em><br>It answered <span class="warm">STOP.</span></h1>
<p>A coding agent had the right job ID. By the time it replied, the match was gone.</p>
<div class="panel">${flow("Model copies","STOP","∅",true)}${flow("Model signals","A","N")}</div>
<p class="small">In this test STOP meant “no match”. With A, the application displays its own verified value.</p>`);
page("","01 &nbsp; / &nbsp; Reproduce",`
<div class="eyebrow">Qwen2.5 Coder 1.5B · Local Codex MCP</div>
<h2>One case failed<br><em>in both orders.</em></h2>
<p>We ran 400 synthetic lookups in two orders. In one case the model changed N to STOP each time. An exact copy check caught both errors.</p>
<div class="panel">${score([stats("Copy the ID",q0.copy),stats("Check copy",q0.checked),stats("Status word",q0.reference),stats("Direct display",q0.direct)])}</div>
<p class="small">The check replayed the same generated copies. An incorrect copy became a hold, which is safer but still leaves a question unanswered.</p>`);
page("","02 &nbsp; / &nbsp; Test a second model",`
<div class="eyebrow">SmolLM2 1.7B · 600 more lookups × 2</div>
<h2>A shorter prompt<br>cost <em>12 answers.</em></h2>
<p>We sent the status word “answer” or “missing” and asked the model to choose A, M or H. The host held any disagreement.</p>
<div class="panel">${numbers([[percent(s1.comparisons.copy.tokens),"fewer tokens"],[percent(s1.comparisons.copy.time),"less total time"]])}<div class="rule"></div>
${score([stats("Copy the ID",s1.arms.copy),stats("Status word",s1.arms.reference)])}</div>
<div class="capsule warn">Reliability test failed <strong>12 correct replies lost</strong></div>
<p class="small">A hold prevents a wrong answer. It still counts as a loss whenever the baseline got that request right.</p>`);
page("dark","03 &nbsp; / &nbsp; Simplify the reply",`
<div class="eyebrow">Same model · 600 new phrasings × 2</div>
<h2>What if the tool<br>sends the <em>letter?</em></h2>
<p>The host keeps the value. A means answer, M means verified absence and H means hold. The model only has to repeat the letter.</p>
<div class="panel">${score([stats("Copy the ID",s2.arms.copy),stats("Status word",s2.arms.reference),stats("Exact letter",s2.arms.echo),stats("Direct display",s2.arms.direct)])}</div>
<p class="small">The 92 wrong copies came from 46 distinct lookups. These generated phrasings cover four templates. This comparison changed both instructions and tool text.</p>`);
const q2=data.models.coder.sets.echo;
const smolChange=s2.comparisons.copy;
page("dual","04 &nbsp; / &nbsp; Change the model",`
<div class="eyebrow">Same letter test · 1,200 attempts each</div>
<h2>The same prompt.<br><em>Two very different results.</em></h2>
<div class="panel"><h3>SmolLM2 1.7B</h3>
${numbers([[n(s2.arms.echo.ok),"correct"],[percent(smolChange.tokens),"fewer tokens"],[percent(smolChange.time),"less time"]])}
${band([[smolChange.faster,"#176b57","faster"],[smolChange.slower,"#ef996c","slower"]])}</div>
<div class="panel"><h3>Qwen2.5 Coder 1.5B</h3>
${numbers([[n(q2.arms.echo.ok),"correct"],[n(q2.arms.echo.errors.held),"held"],[0,"wrong"]])}
<p class="small">Qwen replied H on all 1,072 holds. With the status word it answered all 1,200 correctly.</p></div>
<p class="small">SmolLM2 totals compare with copying the ID. Timing includes one local tool call and generation. The 95% interval for time saved was ${percent(smolChange.ci[0])} to ${percent(smolChange.ci[1])}.</p>`);
const profiles=models.filter(k=>data.models[k].sets.profile).map(k=>{
  const t=data.models[k].sets.profile, c=t.comparisons.copy;
  const choice=t.head==="reference"?"word":"letter";
  return [k==="coder"?"Qwen · "+choice:"Smol · "+choice,n(t.arms.copy.ok),n(t.arms[t.head].ok),n(c.lost)];
});
page("","05 &nbsp; / &nbsp; Screen early",`
<div class="eyebrow">600 new, balanced lookups × 2</div>
<h2>Can 64 examples<br><em>pick a safe format?</em></h2>
<p>We tried each format on 64 earlier questions and required a perfect score. On a tie we chose the one that used fewer tokens.</p>
<div class="panel">
${score(profiles,["Chosen format","Copy","Chosen","Lost"])}
<p class="small">Correct replies out of 1,200. “Lost” counts answers the copy method got right and the chosen format missed.</p>
</div>
<p>Qwen passed every probe with the status word. On the next set it recovered 16 earlier mistakes but lost 46 correct answers.</p>
<p class="small">The probe set costs 128 extra turns per model. A perfect screen did not guarantee a safe choice.</p>`);
page("","06 &nbsp; / &nbsp; Public workflow data",`
<div class="eyebrow">Six projects · Two samples of 60 runs</div>
<h2>When is “none”<br><em>a real answer?</em></h2>
<p>We asked ten fixed questions per GitHub Actions run. The app checked 1,609 jobs and answered directly, without a final model turn.</p>
<div class="panel">
${numbers([[n(ci.correct),"correct"],[ci.necessary,"held"],[ci.wrong,"wrong"]])}
<div class="rule"></div>
${band([[ci.id+ci.positive_count,"#166653","IDs or positive counts"],[ci.zero_count,"#5dc6a3","zero counts"],[ci.missing,"#bbdf76","no IDs"],[ci.necessary,"#f29e73","held"]])}
</div>
<p class="small">84 questions asked for a single ID when several jobs matched. Another 40 concerned runs with no job rows. In both situations, an answer would require more information.</p>`);
const jobTable=source=>models.filter(k=>source[k]).map(k=>{
  const m=source[k].groups.available.arms;
  return [k==="coder"?"Qwen 1.5B":"Smol 1.7B",n(m.literal.ok),n(m.pointer.ok),n(m.direct.ok)];
});
page("dark","07 &nbsp; / &nbsp; Shorter baseline",`
<div class="eyebrow">Flask · Requests · pytest</div>
<h2>What if both<br>prompts are <em>short?</em></h2>
<p>Same instruction each time. Repeat a number or repeat A. Both use M for a confirmed absence and allow H to hold.</p>
<div class="panel">
${score(jobTable(data.workflows),["Model","Number","Letter","Direct"])}
<p class="small">Correct replies out of 1,102 per method. We ran each of 551 answerable questions twice.</p>
</div>
<p>Qwen held every attempt with both prompts. Zero wrong answers can hide zero useful answers.</p>
<p class="small">The application checked each model reply against the verified result. A mismatch became a hold.</p>`);
page("","08 &nbsp; / &nbsp; Three new projects",`
<div class="eyebrow">pip · Black · Werkzeug</div>
<h2>Keep the choice.<br><em>Change the data.</em></h2>
<p>We kept the short number prompt and tested the formats chosen earlier. Qwen received the status word. SmolLM2 received the letter.</p>
<div class="panel">
${score(jobTable(data.transfer),["Model","Number","Chosen","Direct"])}
<p class="small">Correct replies out of 1,050 per method. We ran each of 525 answerable questions twice.</p>
</div>
<p>Qwen answered all 1,050 with the word. It used ${percent(-data.transfer.coder.paired.tokens)} more tokens than the number prompt, which held all 1,050.</p>
<p class="small">The source data and candidate instruction both changed between samples. This test measures the last step of a lookup.</p>`);
const idChart=slides.length;
const impact=data.parts.filter(x=>x.study==="control"&&x.model===display.smol);
assert.equal(impact.length,4);
const idRows=impact.find(x=>x.kind==="id");
const total=key=>impact.reduce((n,x)=>n+x[key],0);
assert.equal(idRows.pairs,64);
assert.equal(idRows.saved_tokens,1404);
assert.equal(total("saved_tokens"),1572);
assert(impact.every(x=>x.candidate_ok===x.pairs&&x.literal_ok===x.pairs));
const share=key=>percent(100*idRows[key]/total(key));
const codeBar=(key,label)=>`<div class="panel">
<div class="flex"><h3>${label}</h3><em class="value sm">${share(key)}</em></div>
<div class="band"><div style="flex:${idRows[key]};background:#176b57"></div><div style="flex:${total(key)-idRows[key]};background:#d9e8dc"></div></div>
<small>${n(idRows[key])} ${key==='pairs'?'ID lookups':'tokens from ID lookups'} out of ${n(total(key))}</small></div>`;
page("dual","09 &nbsp; / &nbsp; The cost of copying",`
<div class="eyebrow">SmolLM2 1.7B · First 60 workflows</div>
<h2>A few long job IDs.<br><em>Most of the savings.</em></h2>
<p>The app kept the verified result. We compared repeating the number with returning one letter, under the same short instruction.</p>
${codeBar("pairs","Share of all attempts")}
${codeBar("saved_tokens","Share of tokens saved")}
<p class="small">Both formats got all 1,102 eligible attempts right. The letter saved 3.1% of total tokens. Zero counts and confirmed absences saved none. Each question ran twice.</p>`);
page("","10 &nbsp; / &nbsp; Limits",`
<div class="eyebrow">Independent repository questions</div>
<h2>Our language test<br><em>missed its target.</em></h2>
<p>For unfamiliar wording we tried suggesting a category. We required zero wrong suggestions and at least 50% coverage.</p>
<div class="panel">
<div class="flex"><h3>43.8% covered</h3><span class="label">Target 50%</span></div>
<div class="bar"><div style="width:${100*external.correct/data.intents.n}%"></div><i class="target"></i></div>
${numbers([[external.correct,"correct"],[external.held,"held"],[external.wrong,"wrong"]])}
</div>
<p class="small">The rule rejected all ${n(data.intents.negatives.n)} unsupported controls. It left too many valid requests unanswered. The router stays experimental.</p>
<a class="small" href="https://zenodo.org/records/11121853">Source · MSRBot Repository test split ↗</a>`);
page("splash","11 &nbsp; / &nbsp; Put it to work",`
<div class="eyebrow">Glyphwire · Public source · MIT</div>
<h2>Keep the answer<br>in the app.</h2>
<p class="punch">Check the exact question and data first. If your host can display the result, skip the last model turn.</p>
<div class="panel"><div class="label" style="color:var(--lime)">With the CLI installed</div>
<div class="code" style="margin-top:20px">glyphwire read --demo</div></div>
<p>The report includes the prompts, failed cases, raw observations and a one-command demo.</p>
<a class="punch" href="${url}">Explore the study ↗</a>`);
const deck=slides.map(({section,theme,content},i)=>`<section class="slide ${theme}">
  ${top(section.replace(/^\d+ &nbsp; \/ &nbsp; /,""))}
  <div class="body">${content}</div>
  <div class="foot"><a href="${url}">${label} ↗</a><span>${fmt(i+1)} / ${fmt(slides.length)}</span></div>
</section>`).join("");
const doc=body=>`<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Glyphwire · The one-letter error</title><style>${css}</style></head><body>${body}</body></html>`;
function post(){
  const fresh=data.holdout.all;
  const lists=fresh.attempts*5;
  const known=data.lists.all;
  assert.equal(data.holdout.passes,false);
  assert.equal(fresh.list_held,fresh.incomplete*5);
  assert.equal(known.multiple,ci.ambiguous);
  return `The job ID was N. My coding agent said there was no match.

The tool found the right answer. Twice, the model tried to copy one letter and replied STOP.

I built Glyphwire to test a different approach. The app keeps the verified value. A model can signal “answer”, “missing” or “hold”. If the signal disagrees with the evidence, the app holds the reply.

Would a one-letter signal also save tokens?

I ran 600 synthetic lookups twice, in opposite orders, through a local Codex MCP client.

• SmolLM2 1.7B went from 1,108 correct replies to 1,200. Total tokens fell ${percent(smolChange.tokens)} and elapsed time fell ${percent(smolChange.time)}. ${smolChange.slower} attempts still took longer.
• Qwen2.5 Coder 1.5B went from 1,176 correct to just 128. It asked to hold the other 1,072.

With a short prompt and real job values, SmolLM2’s token savings fell to 3.1%.

The most useful letter turned out to be an “s”.

“Which job failed?” asks for one ID.
“Which jobs failed?” allows a list.

Across ${n(ci.observed_jobs)} public GitHub Actions jobs, direct display gave ${n(ci.correct)} correct replies and held ${n(ci.necessary)} requests. ${n(ci.ambiguous)} asked for one ID when several matched. Asking separately for a list returned all the IDs in each of those cases.

Then I froze the rules and tested ${n(fresh.attempts)} more workflows from Cargo, ESLint and GitHub CLI.

${n(fresh.n)} fixed questions. ${n(fresh.correct)} correct replies. ${n(fresh.held)} holds. ${n(fresh.wrong)} wrong answers observed.

List coverage missed my 90% target at ${percent(100*fresh.list_correct/lists)}. Eight attempts had no job records. The app couldn’t tell whether a match existed, so it held all ${n(fresh.list_held)} list questions on those attempts.

My rule now is simple. When a tool can verify the exact answer, let the app display it directly.

These tests cover specific reads. I haven’t measured the speed of a full coding session.

Open-source code, charts, failures and instructions to reproduce the results 👇
${url}

Where does your agent repeat something a tool already knows?

#CodingAgents #OpenSource #LLM
`;
}
async function main(){
  if(process.argv.includes("--post-only")){
    fs.writeFileSync(dest+"linkedin.txt",post());
    return;
  }
  const {chromium}=require("playwright");
  const browser=await chromium.launch({headless:true,timeout:120000});
  try{
    const p=await browser.newPage({viewport:{width:1200,height:630},deviceScaleFactor:1});
    p.setDefaultTimeout(90000);
    await p.route(/^https?:/,r=>r.abort());
    await p.setContent(doc(cover));
    await p.evaluate(()=>document.fonts.ready);
    assert.equal(await p.evaluate(()=>document.body.scrollHeight),630);
    await p.screenshot({path:dest+"cover.png"});
    await p.setViewportSize({width:1080,height:1350});
    await p.setContent(doc(deck));
    await p.evaluate(()=>document.fonts.ready);
    const checks=await p.evaluate(()=>[...document.querySelectorAll(".slide")].map((slide,i)=>{
      const box=slide.querySelector(".body"), dims=box.getBoundingClientRect(), kid=[...box.children];
      return [i+1,Math.round(kid[0].getBoundingClientRect().y-dims.y),Math.round(dims.bottom-kid.at(-1).getBoundingClientRect().bottom),slide.scrollWidth-1080,slide.scrollHeight-1350];
    }));
    console.log("slide margins and overflow",checks);
    const figure=p.locator(".slide").nth(idChart);
    const footer=figure.locator(".foot span");
    const pageIndex=await footer.textContent();
    await footer.evaluate((el,v)=>el.textContent="v"+v,data.version);
    await figure.screenshot({path:dest+"job-ids.png"});
    await footer.evaluate((el,v)=>el.textContent=v,pageIndex);
    if(process.argv.includes("--capture")){
      for(let i=0;i<slides.length;i++)await p.locator(".slide").nth(i).screenshot({path:art+"/page-"+(i+1)+".png"});
    }
    assert(checks.every(([,top,bottom,x,y])=>top>=12 && bottom>=12 && x===0 && y===0),"adjust slide spacing");
    await p.pdf({path:dest+"glyphwire-accuracy.pdf",printBackground:true,preferCSSPageSize:true,tagged:true,outline:true});
    if(!preview)fs.writeFileSync(dest+"linkedin.txt",post());
    console.log("rendered",slides.length,"slides",dest);
  }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1});
