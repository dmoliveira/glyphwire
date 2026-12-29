// Build the print brief, document carousel, link preview and unsent social draft.
const fs = require("node:fs"), assert = require("node:assert/strict");
const { chromium } = require("playwright");
const dir = "docs/reads/";
const html = fs.readFileSync(dir+"index.html","utf8");
const data = JSON.parse(html.match(/<script id="data" type="application\/json">(.+?)<\/script>/s)[1]);
const css = fs.readFileSync("bench/read_site/print.css","utf8");
const logo = html.match(/<svg .+?<\/svg>/s)[0];
const url = "https://dmoliveira.github.io/glyphwire/reads/";
const repo = "https://github.com/dmoliveira/glyphwire";
const docs = repo+"/blob/v0.4.0/docs/";
const n = x=>x.toLocaleString("en-US");
const pc = (x,d=1)=>x.toFixed(d)+"%";
const s = (x,d=2)=>x.toFixed(d)+" s";
const F = data.paired.fresh;
const A = F.first;
const t = data.timing.find(t=>t.study==="mcp-fresh"&&t.scope==="all");
const both = data.timing.find(t=>t.study==="mcp-fresh"&&t.scope==="same");
const full = F.latency.local_lookup, direct = F.latency.local_verified;
const mixed = data.vocabulary.shift.book;
const known = data.vocabulary.familiar.book;
const challenge = data.vocabulary.challenge.book;
const git = data.git.stages.indexed;
const outside = data.projects.filter(row=>row.method==="indexed");
const sum = key=>outside.reduce((value,row)=>value+row[key],0);
assert.deepEqual([sum("correct"),sum("nonempty"),sum("wrong"),sum("necessary"),sum("avoidable"),sum("mutations_rejected")],[1194,464,0,6,0,1200]);
const projectRow = (i,name)=>legend(name, outside[i].correct+" correct · "+outside[i].necessary+" held");
assert.deepEqual([data.copied.source,data.copied.model,A.verified.wrong,A.agreement.wrong],["N","STOP",1,0]);
assert.deepEqual([t.gained_all,t.lost_all,t.verdict,t.extra_turns_all],[440,2,"failed",0]);
assert.deepEqual([mixed.correct,mixed.deferred,mixed.answerable,known.correct,challenge.deferred],[2829,4671,3376,5690,80]);
assert.deepEqual([git.correct,git.necessary,data.worlds],[219,37,493934]);
const tag = title=>`<div class="tag">${title}</div>`;
const header = label=>`<header><div class="brand">${logo}Glyphwire</div><span>${label}</span></header>`;
const line = (value,total,alt=false)=>`<div class="line" aria-hidden="true"><i class="${alt?"alt":""}" style="width:${100*value/total}%"></i></div>`;
const legend = (left,right)=>`<div class="legend"><span>${left}</span><b>${right}</b></div>`;
const table = (labels,rows)=>`<table><thead><tr>${labels.map(a=>"<th>"+a+"</th>").join("")}</tr></thead><tbody>${rows.map(row=>"<tr>"+row.map(a=>"<td>"+a+"</td>").join("")+"</tr>").join("")}</tbody></table>`;
const sheet = (title, body, index, total, dark=false)=>`<section class="sheet ${dark?"dark":""}">${header(title)}<main>${body}</main><footer><a href="${url}">dmoliveira.github.io/glyphwire/reads/</a><span>${String(index+1).padStart(2,"0")} &nbsp; / &nbsp; ${String(total).padStart(2,"0")}</span></footer></section>`;
const pages=items=>items.map(([title,body,dark],i)=>sheet(title,body,i,items.length,dark)).join("");
const lastRow = (key,label)=>{
  const r=A[key];
  return [label,r.correct,r.wrong,r.deferred,pc(r.wrong_upper95_pct,3)];
};
const modelRow = (model,policy,label)=>{
  const r=data.models[model].primary[policy], shift=data.models[model].challenge[policy];
  return [label,r.correct,r.wrong,r.deferred,pc(r.useful_pct),shift.wrong];
};
const step = (num,title,message)=>`<div class="step"><div class="num">${num}</div><div><h3>${title}</h3><p>${message}</p></div></div>`;
const item = (key,label,body)=>`<div class="row"><span>${key}</span><div><b>${label}</b><p>${body}</p></div></div>`;
const brief=pages([
  ["Verified reads &nbsp; / &nbsp; 0.4.0",`
    <h1>The last letter <em>still matters.</em></h1>
    <p class="intro">A lookup tool returned the correct ID, <b>N</b>. The model replied <b>STOP</b>, meaning no match. Both runs made the same mistake. A final check caught it. The host could have displayed the original value directly.</p>
    <div class="pair dark">
      <div>${tag("Fewer model tokens")}<b class="lime">${pc(t.token_saving_pct)}</b><p>${n(t.before_tokens)} → ${n(t.after_tokens)} tokens</p></div>
      <div>${tag("Less elapsed time")}<b class="lime">${pc(t.time_saving_pct)}</b><p>${s(t.before_seconds)} → ${s(t.after_seconds)}</p></div>
    </div>
    <p class="detail">We compared the full table with a verified reply in a real Codex MCP client. The harness supplied the exact filter. Local Qwen2.5 Coder 1.5B produced the final ID. The totals cover 400 fresh synthetic lookups in both orders, 800 attempts per path.</p>
    <h2>Where an error can still enter</h2>
    ${table(["First pass · 400 lookups","Correct","Wrong","Held","Upper error"],[
      lastRow("original","Full table → model"), lastRow("verified","Verified → model"),
      lastRow("agreement","Verified → model → compare"), lastRow("local_lookup","Table → local lookup"),
      lastRow("local_verified","Verified → direct display")
    ])}
    <p class="detail">The upper limits are one-sided 95% bounds among replies for this generator. The comparison after generation is a replay of the same responses. One disagreement becomes a hold. The 93 genuine absences count as correct when reported as missing.</p>
    <h2>Why the paired test failed</h2>
    <p>The model improved from ${t.before_ok} to ${t.after_ok} correct across both sweeps. It gained ${t.gained_all} successes and lost ${t.lost_all}, both on lookup 144. There were no extra turns. The paired 95% interval for time saved was ${pc(t.low95_pct)} to ${pc(t.high95_pct)}. On the ${both.pairs} attempts both paths got right, time fell ${pc(both.time_saving_pct)}.</p>
    <div class="tint"><b>Start with the simple baseline.</b> The two direct paths each got 800/800 right with zero model calls. They took ${s(full.seconds.total)} and ${s(direct.seconds.total)}. The interval for the time difference included zero. Verification reduced the delivered payload from ${n(full.payload_bytes)} to ${n(direct.payload_bytes)} bytes.</div>
    <p class="source">Timing includes calls, transport and any generation on a shared local machine. Setup is separate. Hosted models, billing and autonomous coding were outside this test. <a href="${url}#time">View timing and controls</a></p>
  `],
  ["Language &nbsp; / &nbsp; Error and coverage",`
    <h1>What the vocabulary <em>missed.</em></h1>
    <p class="intro">From 499 labeled examples, we combined 44 job descriptions with seven approved forms. The application checks the build and any exclusion before matching the remaining sentence exactly.</p>
    <div class="dark">${tag("Mixed wording · 7,500 controlled requests")}
      <div class="herofig lime">${n(mixed.correct)} <span>correct answers</span></div>
      ${line(mixed.correct,mixed.n)}
      ${legend("37.7% answered · 0 wrong",n(mixed.deferred)+" deferred")}
    </div>
    <p class="detail">Of ${n(mixed.answerable)} answerable questions, ${pc(mixed.useful_pct)} got a correct answer. Every one of the ${data.new_phrase.answerable} answerable requests with new wording went unanswered. Whole-question reuse answered ${n(data.vocabulary.shift.whole.correct)} correctly, 304 fewer.</p>
    <h2>A small error rate needs a denominator</h2>
    ${table(["Exact phrases","Correct","Wrong","Held","Useful","Upper error"],[
      ["Familiar forms",n(known.correct),0,n(known.deferred),"100%",pc(data.bounds.familiar.risk_upper_pct,3)],
      ["Mixed wording",n(mixed.correct),0,n(mixed.deferred),pc(mixed.useful_pct),pc(data.bounds.shift.risk_upper_pct,3)],
      ["Hand-written probes",0,0,80,"0 / 32","Unestimated"]
    ])}
    <p class="detail">Useful coverage divides correct replies by answerable cases. Four one-sided exact limits give 95% joint coverage for the two specified generators and this fixed vocabulary. The lower limits on usefulness were 99.92% and 82.32%. The questions share templates. Results do not extend to open conversation.</p>
    <h2>Would a model handle unfamiliar questions?</h2>
    ${table(["Policy","Right","Wrong","Held","Useful","Errors on 80*"],[
       modelRow("smol","top","SmolLM2 · top word"),modelRow("smol","route","SmolLM2 · calibrated"),
       modelRow("coder","top","Qwen · top word"),modelRow("coder","route","Qwen · calibrated")
    ])}
    <p class="detail">Every model faced the same 600 generated questions, 447 answerable. The calibrated policy kept plausible words and checked agreement. Neither model reached both targets. *The final column uses a separate set of 80 deliberately hard requests, including negation, wrong scope and actions.</p>
    <p class="source"><a href="${url}#language">Compare the models</a> &nbsp; · &nbsp; <a href="${url}read-results.csv">Download decisions</a> &nbsp; · &nbsp; <a href="${docs}read-protocol.md">Read the statistical assumptions</a></p>
  `],
  ["Field guide &nbsp; / &nbsp; Read-only data",`
    <h1>What can the host <em>verify?</em></h1>
    <p class="intro">A job failed and later passed. “Which job failed?” could mean any attempt or the latest attempt. When the answers differ, ask which scope the caller wants.</p>
    <div class="steps">
      ${step("01","Bind the exact question","Use an application-supplied query or the user’s complete, approved sentence. A model paraphrasing an unknown question can drop a negation. Ask for an explicit choice when unsure.")}
      ${step("02","Check the source","Require a complete snapshot, typed values, the right run and an independently supplied list of event IDs. If available, keep a separate reference to the original contents.")}
      ${step("03","Compare possible interpretations","For optional equality filters on a fixed table, every valid ID set lies between the strictest and broadest sets. If those sets agree, all combinations agree. For a single-ID answer, multiple matches still require clarification.")}
      ${step("04","Return a value, a genuine absence or a hold","Keep these three outcomes distinct. Display the verified value directly when possible. If a model must repeat it, compare the final reply against the original before release.")}
    </div>
    <h2>What we checked</h2>
    ${table(["Test","Result"],[
      ["12,000 generated tables","Matched 493,934 explicit interpretations"],
      ["Source reference","12,000 changed deliveries held · 4,800 valid kept"],
      ["False originals","All 2,400 wrong originals still accepted"],
      ["Own Git history · 64 comparisons","219 right · 0 wrong · 37 held"],
      ["Three other projects · 300 comparisons","1,194 right · 0 wrong · 6 held · 464 nonempty"],
      ["Six CLI clients","21/21 scripted deliveries over seven configurations"]
    ])}
    <p class="detail">A reference cannot validate a false original. After fixing our Git reader we froze it before testing <a href="${url}#projects">Requests, Flask and pytest</a>. CLI tests cover transport. No reply authorizes an action.</p>
    <div class="dark">${tag("After installing Glyphwire · Python 3.11+")}<pre>glyphwire read --demo</pre></div>
    <p class="source"><a href="${docs}reads/README.md">Integration guide</a> &nbsp; · &nbsp; <a href="${docs}reads/reproduce.md">Reproduce the tests</a> &nbsp; · &nbsp; <a href="${docs}read-protocol.md">Protocol and research sources</a> &nbsp; · &nbsp; <a href="${repo}">Source code · MIT</a></p>
  `]
]);
const deck=pages([
  ["Coding agents &nbsp; / &nbsp; 0.4",`
    <h1 class="big">The answer<br>was one <em>letter.</em></h1>
    <p class="lead dim">The tool supplied the correct ID.<br>Then we asked the model to copy it.</p>
    <div class="illustration">
      <div>${tag("Tool result")}<b class="token lime">N</b></div>
      <span class="arrow">→</span>
      <div><div class="tag peach" style="color:var(--orange)">Model reply</div><b class="token peach">STOP</b></div>
    </div>
    <p><b>STOP meant “no match.”</b> The same lookup failed twice, even when we reversed the test order.</p>
    <p class="note dim">400 new synthetic lookups · Codex MCP client<br>Local Qwen2.5 Coder 1.5B · Host supplied the filter</p>
  `,true],
  ["01 &nbsp; / &nbsp; The experiment",`
    <h1>How much should<br>a model <em>read?</em></h1>
    <p class="lead dim">The application knew the exact question. We changed what the tool sent back.</p>
    <div class="top">
      ${item("01","Send the whole table","The model looks for the matching ID and reports it.")}
      ${item("02","Send a checked answer","The host verifies the request and source. The model repeats one ID or reports absence.")}
      ${item("03","Keep the host in control","Compare the copied reply with the verified value, or display the value directly.")}
    </div>
    <p class="note dim">The benchmark initiated the tool call. It tested lookup and reporting within a real client.</p>
  `],
  ["02 &nbsp; / &nbsp; First pass",`
    <h1>One wrong reply<br>still <em>matters.</em></h1>
    <p class="lead dim">On 400 questions, returning the checked result made the model far more accurate.</p>
    <div class="box tint">
      ${legend("Full table → model","180 / 400")}
      ${line(A.original.correct,400,true)}
      <div style="height:24px"></div>
      ${legend("Checked value → model","399 / 400")}
      ${line(A.verified.correct,400)}
    </div>
    <div class="points">
      <div class="point">${tag("Compare the copy")}<b>399 / 400</b><p>0 wrong · 1 held<br>Replayed check</p></div>
      <div class="point">${tag("Direct display")}<b>400 / 400</b><p>0 wrong · 0 held<br>No model call</p></div>
    </div>
    <p class="note dim">Simple local lookup also scored 400/400. Start there.</p>
  `],
  ["03 &nbsp; / &nbsp; Two orders",`
    <h1>What did the<br>model <em>save?</em></h1>
    <p class="lead dim">Same model. Each lookup ran in both orders.</p>
    <div class="box" style="border:2px solid #53756c">
      <div class="huge lime">${pc(t.token_saving_pct)} <span>fewer tokens</span></div>
      <p class="caption dim">${n(t.before_tokens)} → ${n(t.after_tokens)} total model tokens</p>
      <div class="rule"></div>
      <div class="huge lime">${pc(t.time_saving_pct)} <span>less time</span></div>
      <p class="caption dim">${s(t.before_seconds,1)} → ${s(t.after_seconds,1)} including tool transport</p>
    </div>
    <div class="verdict"><b>Failed our zero-loss test.</b> The checked path gained 440 correct replies but lost two, both on the same question. No extra turns.</div>
    <p class="note dim">800 pairs · 95% interval for time saved, 55.1% to 59.8%. Setup and hosted costs are outside this test.</p>
  `,true],
  ["04 &nbsp; / &nbsp; Language coverage",`
    <h1>What if the words<br>are <em>unfamiliar?</em></h1>
    <p class="lead dim">We tried exact matching on 7,500 generated requests with mixed wording.</p>
    <div class="box dark">${tag("Approved phrases · exact match")}
      <div class="huge lime">${n(mixed.correct)} <span>correct</span></div>
      ${line(mixed.correct,mixed.n)}
      ${legend("0 wrong",n(mixed.deferred)+" held")}
    </div>
    <p class="top"><b>83.8% of answerable questions</b> got a correct reply. All 547 answerable requests with new wording went unanswered.</p>
    <div class="verdict">In a separate set of 80 hand-written challenges, it declined every one, including 32 it could have answered.</div>
  `],
  ["05 &nbsp; / &nbsp; Repository test",`
    <h1>A real test on<br><em>Git history.</em></h1>
    <p class="lead dim">Across 64 comparisons in our own project, we asked four fixed questions per comparison. We checked Git’s change list against both trees.</p>
    <div class="points">
      <div class="point">${tag("Of 256 questions")}<b>219</b><p>correct answers</p></div>
      <div class="point">${tag("Scope unclear")}<b>37</b><p>held for clarification</p></div>
    </div>
    <div class="box dark">
      ${tag("Why hold a result?")}
      <p class="lead">“Which Python files changed?”</p>
      <p class="note dim">Does that include additions and deletions? If the two lists differ, ask which one the caller means.</p>
    </div>
    <p class="note dim">Indexing file paths recovered 13 answers on this same history. No model was involved.</p>
  `],
  ["06 &nbsp; / &nbsp; Three more projects",`
    <h1>Would the fix<br><em>hold up?</em></h1>
    <p class="lead dim">We froze the code and tried the same four questions on 100 commit comparisons per project.</p>
    <div class="box dark">
      ${tag("400 questions per project")}
      <div style="height:31px"></div>
      ${projectRow(0,"Requests")}
      <div class="rule"></div>
      ${projectRow(1,"Flask")}
      <div class="rule"></div>
      ${projectRow(2,"pytest")}
    </div>
    <p class="top"><b>1,194 correct. Zero wrong. Six held.</b><br>Of those correct answers, 464 were nonempty. The other 730 were valid zeros or empty lists.</p>
    <p class="note dim">All 1,200 altered deliveries were rejected. These were fixed Git questions on related commits. They don’t estimate the error rate for everyday prompts.</p>
  `],
  ["07 &nbsp; / &nbsp; Try the rule",`
    <h1>Let the host<br><em>finish the read.</em></h1>
    <p class="lead dim">Keep the original question. Check the source. If every supported reading agrees, return the checked value directly.</p>
    <div class="box" style="border:2px solid #53756c">
      ${tag("Three different outcomes")}
      <p class="sample"><span class="lime">answer</span> &nbsp; A verified value<br><span class="lime">missing</span> &nbsp;No match in complete data<br><span class="peach">defer</span> &nbsp;&nbsp; Clarify or inspect</p>
    </div>
    <p class="top">This is for exact, read-only tasks. A false original can still pass an integrity check.</p>
    <p class="note dim"><b class="lime">Glyphwire · MIT</b><br>Interactive results, raw observations and five offline examples are available at the link below.</p>
  `,true]
]);
const preview = `<div class="og dark">${header("Research &nbsp; / &nbsp; Verified reads")}
  <div class="content">
    <div><h1>When should an<br>agent <em>answer?</em></h1><p>What a one-letter mistake taught us about checking the final reply.</p></div>
    <div class="graph">${tag("Mixed wording · 7,500 requests")}<b class="lime">${n(mixed.correct)} <span>correct</span></b>
      ${line(mixed.correct,mixed.n)}${legend("0 wrong","4,671 deferred")}
      <p>83.8% of answerable requests got a correct reply. Unfamiliar wording stopped the system.</p>
    </div>
  </div>
</div>`;
const draft = `The right answer was N. The model said STOP.

I was trying to make coding agents spend fewer tokens on routine work. One small lookup changed how I think about the problem.

We used a real Codex MCP client, a local Qwen2.5 Coder 1.5B model and 400 new synthetic lookups. The host already knew the exact filter. STOP meant there was no match.

• Read the full table → 180/400 correct.
• Read the checked result → 399/400 correct.
• Check the last reply against the tool → 399 correct, 0 wrong, 1 withheld in replay.
• Display the checked result directly → 400/400 correct, no model call.

Simple local lookup also got 400/400. That’s the baseline I’d start with.

Across both test orders, the two model paths used ${n(t.before_tokens)} vs ${n(t.after_tokens)} tokens and took ${s(t.before_seconds,1)} vs ${s(t.after_seconds,1)}. That’s ${pc(t.token_saving_pct)} fewer tokens and ${pc(t.time_saving_pct)} less elapsed time in this local test. The same copy error cost us a previously correct answer twice, so the faster version failed our zero-loss rule.

I also froze a read-only Git example and tested it on 300 commit comparisons across Requests, Flask and pytest. On four fixed questions it gave 1,194 correct replies, no wrong ones and six holds. Of the correct replies, 730 were zero counts or empty lists.

There’s a limit. A separate approved vocabulary declined all 80 unfamiliar hand-written questions, including 32 answerable ones. I’d keep it for exact reads where the application can check the intent, evidence and result.

I’ve published Glyphwire under MIT with the raw runs, failed approaches, charts and a five-example demo. These measurements cover lookup and reporting. Hosted costs and full coding sessions are still open questions.

${url}

Where in your agent workflow does a model repeat a result the application already knows?

#CodingAgents #OpenSource #LLM
`;
function documentFor(kind,content,size,title){
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${title} · Glyphwire</title><style>${css}\n@page{size:${size};margin:0}</style></head><body class="${kind}">${content}</body></html>`;
}
async function render(){
  const browser=await chromium.launch({headless:true,timeout:150000});
  try{
    const page=await browser.newPage({viewport:{width:1200,height:1350}});
    page.setDefaultTimeout(120000);
    const errors=[];
    page.on("pageerror",e=>errors.push(String(e)));
    await page.route("**/*",r=>{errors.push("outbound request");return r.abort()});
    for(const [kind,content,size,title,output] of [
      ["brief",brief,"A4","Verified reads for coding agents","glyphwire-reads.pdf"],
      ["deck",deck,"1080px 1350px","The answer was one letter","glyphwire-reads-linkedin.pdf"],
      ["preview",preview,"1200px 630px","When should an agent answer?","cover.png"],
    ]){
      const source=documentFor(kind,content,size,title);
      await page.setContent(source);
      await page.evaluate(()=>document.fonts.ready);
      if(kind==="preview"){
        const safe = await page.locator(".og").evaluate(el=>el.scrollHeight===630 && el.scrollWidth===1200 &&
          [...el.querySelectorAll("p,h1,header,.graph,.legend")].every(x=>x.getBoundingClientRect().bottom<=600&&x.getBoundingClientRect().right<=1160));
        if(!safe)errors.push("Open Graph cover overflow");
        await page.locator(".og").screenshot({path:dir+output});
        continue;
      }
      const results=await page.locator(".sheet").evaluateAll(sections=>sections.map(section=>{
        const get=name=>section.querySelector(name).getBoundingClientRect();
        return {
          gap:Math.floor(get("footer").top-get("main").bottom),
          bottom:Math.floor(section.getBoundingClientRect().bottom-get("footer").bottom),
          extra:section.scrollWidth-section.clientWidth,
          overflow:[...section.querySelectorAll("h1,h2,p,div,span,th,td")].filter(x=>x.clientWidth>0&&x.scrollWidth>x.clientWidth+1).map(x=>x.tagName+" "+x.className)
        };
      }));
      console.log(kind,JSON.stringify(results));
      await page.pdf({path:dir+output,printBackground:true,preferCSSPageSize:true,tagged:true,outline:true});
      for(const [i,r] of results.entries()){
        if(r.gap<16||r.bottom<(kind==="brief"?29:57)||r.extra>0||r.overflow.length)errors.push(kind+" "+(i+1)+" spacing");
      }
    }
    fs.writeFileSync(dir+"linkedin.txt",draft);
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
}
render().catch(e=>{console.error(e);process.exitCode=1});
