(() => {
  'use strict';
  const by = id => document.getElementById(id);
  const data = JSON.parse(by('data').textContent);
  const n = value => value.toLocaleString('en-US');
  const fmt = value => Math.abs(value).toFixed(2);
  const esc = value => String(value).replace(/[&<>"']/g, ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const pct = value => value==null?'unavailable':`${value < 0 ? '−' : ''}${fmt(value)}%`;
  const scale = (v,d) => `${(v*100/d).toFixed(1)}%`;
  const interval = ci => ci ? `${pct(ci[0])} to ${pct(ci[1])}` : 'interval unavailable';
  function choose(id,options,key,onChange){
    const group = by(id);
    const keys = Object.keys(options);
    const update = selected => [...group.children].forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.key===selected));
    });
    group.replaceChildren(...keys.map(item => {
      const button = document.createElement('button');
      button.type='button';
      button.textContent=options[item];
      button.dataset.key=item;
      button.onclick=() => { update(item); onChange(item); };
      return button;
    }));
    update(String(key));
  }
  const stats = fields => `<div class="stats">${fields.map(([value,label,warn])=>`<div class="stat"><strong class="${warn?'negative':''}">${value}</strong>${label}</div>`).join('')}</div>`;
  const bars = (segments,total,extra='') => `<div class="bar ${extra}" aria-hidden="true">${segments.filter(([v])=>v).map(([v,color])=>`<span style="width:${v*100/total}%;background:${color}"></span>`).join('')}</div>`;
  function demo(index){
    const d=data.sample[index], result=d.reply;
    by('question').textContent=`“${d.question}”`;
    by('history').innerHTML=['linux','mac','windows'].map(job=>{
      const events=d.events.filter(row=>row.job===job);
      const stages=[1,2].map(i=>{
        const e=events.find(row=>row.attempt===i);
        return e ? `<span class="${esc(e.state)}">${e.attempt} · ${esc(e.state)}</span>` : `<b>${job==='mac'?'lost row':'—'}</b>`;
      });
      return `<div class="event"><b>${job}</b>${stages.join('')}</div>`;
    }).join('');
    by('decision').innerHTML=`<span class="pill ${result.status==='defer'?'warn':''}">${esc(result.status)}</span><code>${esc(result.value ?? result.reason ?? 'no match')}</code>`;
    by('explain').textContent=d.why;
  }
  choose('cases',Object.fromEntries(data.sample.map((s,i)=>[i,s.name])),2,demo);
  demo(2);

  function jobs(){
    const filter=by('job-filter').value, j=data.jobs[filter] || data.jobs.projects[filter];
    const segments=[[j.id||0,'#0b574a','single IDs'],[j.positive_count||0,'#258772','positive counts'],[j.zero_count||0,'#77cbac','zero counts'],[j.missing||0,'#c1ea7f','confirmed missing'],[j.ambiguous||0,'#f09a6d','ambiguous IDs'],[j.outside||0,'#a25640','no job rows']];
    by('job-results').innerHTML=stats([[n(j.n),'questions'],[n(j.correct),'correct replies'],[n(j.necessary||0),'held'],[n(j.wrong||0),'wrong replies']])+
      `<h3>${n(j.observed_jobs)} jobs across ${j.attempts} attempts</h3>`+
      bars(segments,j.n,'tall')+`<div class="legend">${segments.map(([v,c,label])=>`<span><i style="background:${c}"></i><strong>${v}</strong> ${label}</span>`).join('')}</div>`;
    const list=data.lists[filter];
    const outcomes=[[list.multiple,'#0b574a','lists with several IDs'],[list.single,'#258772','lists with one ID'],[list.empty,'#c1ea7f','empty lists'],[list.held,'#a25640','held']];
    by('job-lists').innerHTML=`<p><strong>${n(list.correct)} correct lists</strong> from ${n(list.n)} requests · ${n(list.held)} held for missing records</p>`+
      bars(outcomes,list.n,'tall')+
      `<div class="legend">${outcomes.map(([v,c,label])=>`<span><i style="background:${c}"></i><strong>${v}</strong> ${label}</span>`).join('')}</div>`;
    by('checks').innerHTML=`<div class="micro">Separate controls</div><div class="checks">
      <p><strong>${n(j.changed)} of ${n(j.correct*4)}</strong>changed or incomplete inputs blocked</p>
      <p><strong>${n(j.unsupported_held)} of ${n(j.unsupported)}</strong>unsupported requests held</p>
      <p><strong>${n(j.reordered)} of ${n(j.correct)}</strong>replies unchanged after shuffling jobs</p></div>`;
  }
  by('job-filter').onchange=jobs;
  jobs();

  function unseen(key){
    const s=key==='all'?data.holdout.all:data.holdout.projects[key], total=s.attempts*5;
    const rows=[['count','Count'],['one','One ID'],['list','All IDs']].map(([mode,label])=>{
      const right=s[mode+'_correct'], hold=s[mode+'_held'];
      return `<div class="holdout-row"><b>${label}</b>${bars([[right,'#107760'],[hold,'#f4b18a']],total)}
        <span><strong>${n(right)} of ${n(total)}</strong> correct · ${n(hold)} held</span></div>`;
    }).join('');
    by('holdout-chart').innerHTML=`<div class="holdout-total"><b>${n(s.n)} questions</b> · <span>${n(s.correct)} correct</span> · <span>${n(s.held)} held</span> · <span>${n(s.wrong)} wrong</span></div>${rows}
      <div class="legend"><span><i style="background:#107760"></i>Correct reply</span><span><i style="background:#f4b18a"></i>Held</span></div>
      <p>Of ${n(s.list_correct)} correct lists, <b>${n(s.list_multiple)}</b> had several IDs, <b>${n(s.list_single)}</b> had one and <b>${n(s.list_empty)}</b> were empty.</p>
      <p class="small">Glyphwire declined all ${n(s.declined)} unsupported requests and blocked all ${n(s.blocked)} changed deliveries in separate checks.</p>`;
  }
  choose('workflow-project',{'all':'All three','rust-lang/cargo':'Cargo','eslint/eslint':'ESLint','cli/cli':'GitHub CLI'},'all',unseen);
  unseen('all');

  let sourceClock='elapsed', sourceMetric='p50_ms';
  function localChart(){
    const rows=data.sourceTimes.filter(r=>r.clock===sourceClock && r.first==='all');
    const arms=['baseline','candidate'], total=sourceMetric==='total_seconds';
    const value=(r,arm)=>r[arm+'_'+sourceMetric];
    const maximum=d3.max(rows.flatMap(r=>arms.map(arm=>value(r,arm))));
    by('source-chart').innerHTML=rows.map(r=>{
      const lines=arms.map(arm=>{
        const length=value(r,arm), label=arm==='baseline'?'Preview':'Current';
        return `<div class="clock-row ${arm}"><span>${label}</span><div aria-hidden="true"><i style="width:${scale(length,maximum)}"></i></div><b>${length.toFixed(3)} ${total?'s':'ms'}</b></div>`;
      }).join('');
      const base=value(r,'baseline'), diff=base?100*(1-value(r,'candidate')/base):null;
      const measure={p50_ms:'median',p95_ms:'p95',p99_ms:'p99',total_seconds:'total'}[sourceMetric];
      const label=diff==null?'No baseline':diff===0?'No change':`${pct(Math.abs(diff))} ${diff>0?'lower':'higher'} ${measure}`;
      return `<div class="clock-trial"><div class="split"><h3>${esc(r.trial)}</h3><span>${label}</span></div>${lines}
        <p>The current reader took longer on ${n(r.slower)} of ${n(r.n)} pairs.</p></div>`;
    }).join('');
  }
  choose('source-clock',{elapsed:'Elapsed',cpu:'CPU time'},sourceClock,k=>{sourceClock=k;localChart()});
  choose('source-metric',{p50_ms:'Median',p95_ms:'p95',p99_ms:'p99',total_seconds:'Total'},sourceMetric,k=>{sourceMetric=k;localChart()});
  localChart();

  function matrix(headings,rows){
    const cells=headings.map(label=>`<span>${label}</span>`).join('');
    return `<div class="matrix" role="list"><div aria-hidden="true" class="matrix-row head"><span>Method</span><span>Correct coverage</span>${cells}</div>`+
      rows.map(({name,correct,total,nums,focus})=>`<div role="listitem" class="matrix-row ${focus?'focus':''}"><strong>${name}</strong>
      ${bars([[correct,focus?'#08705d':'#86bca8']],total)}
      ${nums.map((v,k)=>`<span class="num ${(headings[k]==='Wrong'||headings[k]==='On controls')&&v>0?'negative':''}" aria-label="${headings[k]} ${n(v)}">${n(v)}<small>${headings[k]}</small></span>`).join('')}</div>`).join('')+'</div>';
  }
  const suiteNames={shift:'Mixed wording',challenge:'Hand-written',stress:'Stress test',familiar:'Familiar'};
  const notes={
    shift:'Seen during development. Our grammar and these generated phrasings share vocabulary.',
    challenge:'80 hand-written probes including compound requests. We saw these before writing the new grammar.',
    stress:'600 synthetic histories with 20 variations each. The generator was fixed before scoring. Damaged records must be held.',
    familiar:'Seen during development. The phrasings come from known templates. This is a regression check.'
  };
  const strategies={states:'Default states',whole:'Exact phrases',book:'0.4 phrase list',grammar:'Reviewed grammar',book_only:'List, no checks',grammar_only:'Grammar, no checks'};
  function language(suite){
    const entries=data.language.filter(r=>r.suite===suite);
    const {n:total,answerable}=entries[0];
    const rows=Object.keys(strategies).filter(k=>suite==='stress'||!k.endsWith('_only')).map(k=>{
      const r=entries.find(item=>item.policy===k);
      return {name:strategies[k],correct:r.correct,total:answerable,focus:k==='grammar',
        nums:[scale(r.correct,answerable),r.correct,r.wrong,r.deferred]};
    });
    by('suite-info').textContent=notes[suite];
    by('language-results').innerHTML=`<h3>${n(answerable)} answerable out of ${n(total)}</h3><div class="small">${n(total-answerable)} require a hold under the test rules.</div>`+
      matrix(['Coverage','Correct','Wrong','Held'],rows);
  }
  choose('suite-filter',suiteNames,'shift',language);
  language('shift');
  const intentNames={literal:'Exact reuse',nearest:'Nearest text',margin:'Two neighbors',typed:'Typed evidence',checked:'Evidence + neighbor'};
  const intentRows=Object.entries(intentNames).map(([k,name])=>{
    const {correct,wrong,held}=data.intents.scores[k];
    return {name,correct,total:data.intents.n,focus:k==='checked',nums:[correct,wrong,held,data.intents.negatives[k]]};
  });
  by('intent-chart').innerHTML=matrix(['Correct','Wrong','Held','On controls'],intentRows);
  by('client-matrix').innerHTML=data.clients.map(item=>`<div class="client"><div class="split"><strong>${esc(item.name)}</strong><span class="pill">${item.n} / 10</span></div><div class="version">${esc(item.version)}</div></div>`).join('');

  const methods={copy:'Copy ID',checked:'Check copy',reference:'Status word',echo:'Exact letter',direct:'Direct display'};
  const studyNames={regression:'Old cases',new:'New cases',echo:'Letter test',profile:'Screened choice'};
  const available=Object.keys(data.models);
  let model=available[0], study=available.every(k=>data.models[k].sets.profile)?'profile':available.every(k=>data.models[k].sets.echo)?'echo':'new', base='copy', selected=null;
  function histogram(){
    if(!selected) return;
    const el=by('hist'), w=Math.max(el.clientWidth,244), narrow=w<485;
    const h=narrow?196:234, top=44, bottom=h-30, plot=bottom-top, cells=narrow?16:32;
    const a=selected.delta;
    const radius=Math.max(10,Math.ceil(d3.quantile(a.map(Math.abs),.975)/25)*25);
    const clipped=a.filter(x=>Math.abs(x)>radius).length;
    const values=a.map(x=>Math.max(-radius,Math.min(radius,x)));
    const binner=d3.bin().domain([-radius,radius]).thresholds(d3.range(1,cells).map(i=>2*radius*i/cells-radius));
    const groups=binner(values), max=d3.max(groups, bin=>bin.length);
    const unit=w/groups.length, mid=w/2, size=narrow?12:14;
    const heading=(x,y,t,anchor='middle',color='#c7dbce')=>`<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" fill="${color}">${t}</text>`;
    const rects=groups.map((bin,k)=>{
      const height=bin.length*plot/max;
      const label=`${bin.length} pairs from ${k===0?'−∞':bin.x0.toFixed(1)} to ${k===groups.length-1?'∞':bin.x1.toFixed(1)} ms`;
      return `<rect x="${k*unit+1.5}" y="${bottom-height}" width="${unit-3}" height="${height}" fill="${k<cells/2?'#ffad80':'#c7f77c'}" rx="2"><title>${label}</title></rect>`;
    }).join('');
    el.innerHTML=`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Time saved per attempt. ${selected.slower} slower, ${selected.faster} faster. Highest bin holds ${max} pairs.">
      ${heading(0,17,'← Slower','start','#ffad80')}${heading(w,17,'Faster →','end','#c7f77c')}
      ${heading(mid,17,narrow?'Pairs':'Number of pairs')}
      <path d="M0 ${bottom}H${w} M${mid} 30V${bottom}" stroke="#789b8e"/>
      <path d="M0 ${top}H${w}" stroke="#416457" stroke-dasharray="3 4"/>
      ${heading(0,top+16,max,'start')}
      ${rects}${heading(0,h-6,'−'+radius+' ms','start')}${heading(mid,h-6,'0')}${heading(w,h-6,'+'+radius+' ms','end')}
      </svg>`;
    by('hist-label').textContent=`One observation per matched pair. The two end bins include ${clipped} observations outside ±${radius} ms. All observations count toward the totals and intervals.`;
  }
  const mark=(check,text)=>`<span class="pill ${check?'':'warn'}">${text} · ${check?'pass':'fail'}</span>`;
  function splits(container,label,phase,baseline){
    const rows=data.order.filter(x=>x.model===label&&x.study===phase&&x.baseline===baseline);
    const labels={all:"Both passes",baseline_first:"Baseline first",candidate_first:"Candidate first",sweep_1:"First pass",sweep_2:"Second pass"};
    const part=x=>`<tr class="${x.subset==='all'?'accent':''}"><th scope="row">${labels[x.subset]}</th><td>${n(x.pairs)}</td><td>${pct(x.time_saved_pct)}</td><td>${x.median_ms_saved.toFixed(2)} ms</td><td>${n(x.slower)}</td><td>${n(x.lost)}</td></tr>`;
    by(container).innerHTML=`<details><summary>Did test order change the result?</summary>
      <p>We varied which method ran first, then reversed the order on a second pass. Each breakdown uses the same pairs. Negative savings mean the candidate took longer.</p>
      <div class="scroll" tabindex="0" role="region" aria-label="Timing by order and pass, scroll for all columns"><table>
      <caption>Time saved and correct answers lost · ${esc(label)}</caption>
      <thead><tr><th>Group</th><th>Pairs</th><th>Total saved</th><th>Median saved</th><th>Slower</th><th>Lost</th></tr></thead>
      <tbody>${rows.map(part).join('')}</tbody></table></div>
      <p class="note">The median is the middle paired difference. Large gains on a few long replies can reduce total time even when most calls slow down. We kept all outliers and failures. <a href="timing-order.csv" download>Download both breakdowns ↓</a></p></details>`;
  }
  function draw(){
    const item=data.models[model].sets[study], comparison=item.comparisons[base];
    const label=methods[item.head];
    const reps=item.n*2;
    const origin={
      profile:'The choice was recorded before running 600 new synthetic lookups. Half had a match and half were verified absences. Every new request string is unique.',
      regression:'400 earlier synthetic lookups. This is the set with the one-letter mistake.',
      new:'600 further lookups. The first two cohorts together have only 28 distinct user strings.',
      echo:'600 new lookups with 600 distinct phrasings generated from four templates. Both the prompt and the tool text changed.'
    };
    by('protocol').textContent=`${origin[study]} Two sweeps in opposite order give ${n(reps)} attempts per live method.`;
    if(item.screen){
      const cutoff=item.cost.tokens.break_even;
      const timeCutoff=item.cost.elapsed_seconds.break_even;
      const netTokens=100*(1-item.cost.tokens.including_screen/item.arms.copy.tokens);
      const netTime=100*(1-item.cost.elapsed_seconds.including_screen/item.arms.copy.elapsed_seconds);
      const outcome=netTime<0?'more':'less';
      by('screen').innerHTML=`<article><h3>Selected before testing · ${label}</h3>
      <p>The status word passed ${item.probes.reference.correct}/64 earlier probes and the exact letter passed ${item.probes.echo.correct}/64. We required a perfect score, then chose the lower token count on ties.</p>
      <p>Testing both formats costs <strong>${item.screen.n} extra turns and ${n(item.screen.tokens)} tokens</strong> once per setup. ${cutoff?'At the observed rate it would take about '+n(cutoff)+' lookups to earn back those tokens.':'The measured rate never repays the token cost.'} The paired comparison below excludes setup.</p>
      <p>Across these ${n(reps)} attempts, including the probes, the chosen path used <strong>${fmt(netTokens)}% ${netTokens<0?'more':'fewer'} tokens</strong>. Adding the recorded times gives ${fmt(netTime)}% ${outcome} time. ${timeCutoff?'The estimated time break-even point is '+n(timeCutoff)+' lookups.':''} These are estimates across different runs. <a href="screening.csv" download>All costs ↓</a></p></article>`;
    }else by('screen').replaceChildren();
    const number=seconds=>(seconds*1000).toFixed(1);
    by('arms').innerHTML=Object.entries(methods).filter(([k])=>item.arms[k]).map(([key,name])=>{
      const v=item.arms[key];
      const values=[n(v.ok),n(v.errors.wrong||0),n(v.errors.held||0),n(v.tokens),...[v.p50,v.p95,v.p99].map(s=>key==='checked'?'—':number(s))];
      return `<tr class="${key===item.head?'accent':''}"><th scope="row">${name}</th>${values.map(x=>`<td>${x}</td>`).join('')}</tr>`;
    }).join('');
    const c=comparison;
    by('pair-name').textContent=`${label} versus ${methods[base]}`;
    by('pair-result').innerHTML=stats([[pct(c.tokens),'tokens saved',c.tokens<0],[pct(c.time),'time saved',c.time<0],[n(c.faster),'faster attempts'],[n(c.slower),'slower attempts',true]])+
      `<p>95% interval for time saved &nbsp; <strong>${interval(c.ci)}</strong>. Among pairs both got right, the saving was ${pct(c.sameTime)} (${interval(c.sameCI)}).</p>`;
    splits('synthetic-splits',data.models[model].name,study,base);
    selected=c;
    histogram();
    const reliability=c.accuracy?'':`<p class="peach"><strong>Reliability failed.</strong> Faster replies cannot offset lost answers.</p>`;
    by('verdict').innerHTML=reliability+`<div class="micro">Compared with ${methods[base]}</div><p>${n(c.gained)} correct replies gained · ${n(c.lost)} lost · ${n(c.extra)} attempts with extra turns</p>
      <div class="result-checks">${mark(c.accuracy,'Reliability')}${mark(c.speed,'Timing')}${mark(c.strict,'Strict per attempt')}</div>`;
    let note=`<p>Each live model method used one generation per attempt. If the model had always answered A, the check would have returned ${n(item.always.correct)} correct results and held ${n(item.always.held)} verified absences.</p>`;
    if(item.screen){
      note+=`<p>The screen reused earlier observations. Their measured times sum to ${fmt(item.screen.seconds)} seconds. The selected path costs ${n(item.cost.tokens.including_screen)} tokens including these probes, versus ${n(item.arms.copy.tokens)} to copy on all ${n(reps)} attempts. This estimate assumes the same setup and task mix. New model versions, instructions or domains need new checks.</p>`;
    }else if(item.prior){
      const old=item.prior;
      note+=`<p>The exact-letter method also answered ${n(old.echo.ok)} of ${n(old.echo.n)} earlier cases in a separate single pass. Against the first status-word sweep it recovered ${n(old.versus.reference.gained.length)} correct replies and lost ${n(old.versus.reference.lost.length)}. We do not compare times across runs.</p>`;
    }else if(item.clean){
      const clean=item.clean;
      const reason=model==='coder'?'a disk space interruption':'an operator pause';
      note+=`<p>This run resumed after ${reason}. Keeping the ${clean.retained} tasks with both repetitions on the larger side of the restart removes ${clean.removed} tasks. Time saved on those complete pairs was ${pct(clean.time_saving)} (${interval(clean.time_ci)}).</p>`;
    }else{
      note+=`<p>The status-word method sends “answer” or “missing” to the model and asks for A, M or H. A mismatch spends the one-use reply and the host holds the result. The letter test sends the code itself.</p>`;
    }
    by('additional').innerHTML=note;
    if(item.diagnostics){
      const all=item.diagnostics.filter(d=>d.family==='all');
      const copy=all.find(d=>d.method==='copy');
      const status=all.find(d=>d.method==='reference');
      const echo=all.find(d=>d.method==='echo');
      const chosen=all.find(d=>d.method===item.head);
      const issues=chosen.explicit_hold+chosen.rejected_reply;
      const holdDetail=issues?`<p>${label} held ${n(issues)} attempts. ${n(chosen.explicit_hold)} were explicit holds and ${n(chosen.rejected_reply)} were rejected replies. ${n(chosen.held_missing)} concerned verified absences and ${n(chosen.held_answer)} concerned actual matches.</p>`:`<p>${label} returned every verified answer and absence in both orders.</p>`;
      by('mistakes').innerHTML=`<h3>Where replies went wrong</h3>
        <p>The copy method missed ${copy.missed_lookups} distinct lookups out of 600. Its error counts below include both orders. The status-word method missed ${status.missed_lookups} distinct lookups and the exact letter missed ${echo.missed_lookups}.</p>
        <div class="stats"><div class="stat"><strong>${copy.false_match}</strong>invented matches</div><div class="stat"><strong>${copy.false_absence}</strong>false absences</div><div class="stat"><strong>${copy.wrong_id}</strong>different IDs</div><div class="stat"><strong>${copy.held_answer+copy.held_missing}</strong>held copies</div></div>${holdDetail}`;
    }else by('mistakes').replaceChildren();
  }
  function setStudy(key){
    study=key;
    base='copy';
    const baselines=Object.keys(data.models[model].sets[study].comparisons);
    choose('base-filter',baselines.length>1?Object.fromEntries(baselines.map(k=>[k,'vs '+methods[k]])):{},base,k=>{base=k;draw();});
    draw();
  }
  function setModel(key){
    model=key;
    const studies=Object.keys(studyNames).filter(k=>k in data.models[model].sets);
    if(!studies.includes(study)) study='new';
    choose('study-filter',Object.fromEntries(studies.map(k=>[k,studyNames[k]])),study,setStudy);
    setStudy(study);
  }
  if(available.length){
    choose('model-filter',Object.fromEntries(available.map(k=>[k,data.models[k].name])),model,setModel);
    setModel(model);
    window.addEventListener('resize',()=>requestAnimationFrame(histogram));
  }
  const samples=[['control','First 60 workflows'],['transfer','Next 60 workflows']];
  by('component-figures').innerHTML=samples.map(([id,label])=>{
    const all=data.parts.filter(t=>t.study===id&&t.model===data.models.smol.name);
    if(!all.length)return '';
    const jobs=all.find(d=>d.kind==='id');
    const total=key=>d3.sum(all,x=>x[key]);
    const metric=(key,name,color)=>`<p class="component-label"><span>${name}</span><b>${scale(jobs[key],total(key))}</b></p>${bars([[jobs[key],color],[total(key)-jobs[key],'#cbded4']],total(key))}<small>${n(jobs[key])} of ${n(total(key))}</small>`;
    return `<div><strong>${label}</strong>${metric('pairs','Share of attempts','#317968')}${metric('saved_tokens','Share of tokens saved','#0b5144')}</div>`;
  }).join('');
  let jobStudy='workflows';
  let jobModel=Object.keys(data.workflows)[0];
  const change=(v,unit)=>[pct(Math.abs(v)),(v===0?'change in ':v<0?'more ':unit==='tokens'?'fewer ':'less ')+unit,v<0];
  function workflow(){
    const follow=jobStudy==='transfer', model=data[jobStudy][jobModel], picker=by('job-kind');
    by('unavailable').disabled=!model.groups.unavailable;
    if(!model.groups[picker.value]) picker.value='available';
    const kind=picker.value, sample=model.groups[kind], held=kind==='ambiguous'||kind==='unavailable';
    const m=sample.arms, counts=sample.lookups, c=model.paired, x=m.literal, y=m.pointer;
    const label=methods[model.policy]||'One letter';
    const labels={literal:'Short literal',pointer:label,direct:'Direct display'};
    by('job-intro').textContent=follow?
      `On pip, Black and Werkzeug we kept the short baseline and used the format selected on earlier synthetic probes. For ${model.name}, that was the ${label.toLowerCase()} format. Each pass had 525 answerable questions, 35 ambiguous IDs and 40 questions with no job rows.`:
      'On Flask, Requests and pytest we gave both methods identical instructions to repeat the tool text. The alternative replaces a number with A and keeps M for absence. Each pass had 551 answerable questions and 49 ambiguous IDs.';
    let intro=`<h3>${n(counts)} questions × 2 passes</h3>`;
    if(!y.ok && !held){
      intro+=`<p class="alert"><strong>No answers released.</strong> The candidate held every attempt in this group. ${!x.ok?'The literal path also held every attempt.':''} Without answers, faster returns cannot establish a useful improvement.</p>`;
    }else if(!held && y.ok<y.n){
      intro+=`<p class="alert"><strong>Incomplete coverage.</strong> ${label} returned ${n(y.ok)} of ${n(y.n)} eligible answers. Direct display returned all ${n(m.direct.ok)}.</p>`;
    }
    if(kind==='available'){
      const both=model.same;
      const shared=both.pairs?`Both methods were correct on ${n(both.pairs)} pairs. The time saving there was ${pct(both.time)} (${interval(both.ci)}).`:'No pair had two correct answers. There is no matched timing estimate for successful replies.';
      intro+=stats([change(c.tokens,'tokens'),change(c.time,'time'),[n(c.faster),'faster attempts'],[n(c.slower),'slower attempts']]);
      intro+=`<p>${label} versus the short literal across ${n(c.runs)} workflows. The 95% interval for time saved was <strong>${interval(c.ci)}</strong>. The candidate gained ${n(c.gained)} correct replies, lost ${n(c.lost)} and added turns on ${n(c.extra)} attempts.</p>
      <p>${shared}</p>
      <div class="result-checks">${y.ok?mark(model.accuracy&&(!follow||y.ok===y.n),follow?'Full coverage + no loss':'No loss'):'<span class="pill warn">No coverage</span>'}${mark(model.speed,'Timing + tokens')}${mark(model.strict,'Strict per attempt')}</div>`;
    }else if(held){
      intro+=`<p>${kind==='ambiguous'?'Several jobs fit the request.':'The source supplied no job rows.'} All three methods held the result before inference. A hold does not count as a correct answer.</p>`;
    }else{
      intro+=`<p>On this subset the candidate used ${n(y.tokens)} tokens versus ${n(x.tokens)} for a literal. ${kind==='missing'&&model.policy!=='reference'?'Both methods send the same M here.':''}</p>`;
    }
    by('job-pairs').innerHTML=intro;
    if(kind==='available')splits('workflow-splits',model.name,follow?'transfer':'control','literal');
    else by('workflow-splits').replaceChildren();
    by('job-arms').innerHTML=Object.entries(labels).map(([k,label])=>{
      const a=m[k];
      return `<tr class="${k==='pointer'?'accent':''}"><th scope="row">${label}</th><td>${n(a.ok)}</td><td>${n(a.wrong)}</td><td>${n(a.held)}</td><td>${n(a.tokens)}</td><td>${(1000*a.p50).toFixed(1)} ms</td><td>${fmt(a.elapsed_seconds)} s</td></tr>`;
    }).join('');
    by('unchecked').textContent=held?'No model replies to check.':`Without a final equality check, ${n(sample.unchecked.wrong||0)} literal replies would have shown a wrong result. The direct path includes the same tool invocation.`;
  }
  if(jobModel){
    const experiment=k=>{
      jobStudy=k;
      if(!data[k][jobModel])jobModel=Object.keys(data[k])[0];
      choose('job-model',Object.fromEntries(Object.entries(data[k]).map(([m,v])=>[m,v.name])),jobModel,key=>{jobModel=key;workflow();});
      workflow();
    };
    const options={workflows:'Same prompt · First 60',transfer:'Screened format · Next 60'};
    if(!Object.keys(data.transfer).length)delete options.transfer;
    choose('job-study',options,jobStudy,experiment);
    by('job-kind').onchange=workflow;
    experiment(jobStudy);
  }else by('short-control').hidden=true;
})();
