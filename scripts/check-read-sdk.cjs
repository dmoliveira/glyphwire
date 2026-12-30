// Use only fresh, synthetic files and an isolated home. No provider or inference.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {execFileSync} = require("node:child_process");
const {Client} = require("@modelcontextprotocol/sdk/client/index.js");
const {StdioClientTransport} = require("@modelcontextprotocol/sdk/client/stdio.js");

async function main(){
  const root = fs.mkdtempSync(path.join(os.tmpdir(),"verified reads "));
  const cwd = path.join(root,"client");
  fs.mkdirSync(cwd);
  const env = {HOME:root,PATH:process.env.PATH};
  const cli = process.argv[2] ? path.resolve(process.argv[2]) : "glyphwire";
  const run = (args,input)=>execFileSync(cli,args,{cwd,env,input,encoding:"utf8",timeout:90000});
  const name = "verified_read";
  const source = {};
  const scenarios = [];
  try{
    for(const sample of ["menu","contract","delivery","history","ci-binding","jobs","jobs-binding"]){
      source[sample] = path.join(root,sample+" file.json");
      fs.writeFileSync(source[sample],run(["read","--example",sample]));
    }
    const receipt=run(["read","--contract",source.contract,"--receipt"],fs.readFileSync(source.delivery)).trim();
    const expected=[
      ["failed",{status:"answer",value:"linux"}], ["skipped",{status:"missing"}],
      ["timeout",{status:"defer",reason:"scope"}], ["failed_latest",{status:"answer",value:"linux"}],
    ];
    const expectedBound={
      jobs:{status:"answer",value:502},
      fewer:{status:"defer",reason:"inventory"},
      replaced:{status:"defer",reason:"snapshot"},
      stale:{status:"defer",reason:"receipt"},
      list:{status:"answer",value:[501,502]},
      empty:{status:"answer",value:[]},
    };
    const pageFile=path.join(root,"two failed jobs.json");
    const page=JSON.parse(fs.readFileSync(source.jobs,"utf8"));
    for(const job of page.jobs) job.conclusion="failure";
    fs.writeFileSync(pageFile,JSON.stringify(page));
    let questionCommand;
    for(const mode of ["menu","bound","stale","question","replaced","jobs","fewer","list","empty"]){
      const bound=mode!=="menu";
      const question=mode==="question"||mode==="replaced";
      const jobs=mode==="jobs"||mode==="fewer";
      const plural=mode==="list"||mode==="empty";
      let opts;
      if(plural){
        const ask=mode==="list"?"Which jobs failed?":"Which jobs timed out?";
        const reference=path.join(root,mode+" reference.json");
        fs.writeFileSync(reference,run(["read","--actions","63","2","--ask",ask,"--make-binding"],fs.readFileSync(pageFile)));
        opts=[pageFile,"--bind",reference];
      }else if(jobs)opts=[source.jobs,"--bind",source["jobs-binding"]];
      else if(question)opts=[source.history,"--bind",source["ci-binding"]];
      else if(bound)opts=[source.delivery,"--contract",source.contract,"--expect",receipt];
      else opts=[source.menu];
      const config=mode==="replaced"?questionCommand:run(["config","--host","generic","--reads",...opts]);
      if(mode==="question"){
        assert(!config.includes("What task failed"));
        questionCommand=config;
      }
      if(jobs||plural){
        assert(!config.includes("Which job"));
        assert(!config.includes("conclusion"));
      }
      const {command,args}=JSON.parse(config).mcpServers.glyphwire;
      const client=new Client({name:"read-check",version:"1"});
      const transport=new StdioClientTransport({command,args,env,cwd,stderr:"pipe"});
      try{
        await client.connect(transport);
        const {tools}=await client.listTools();
        assert.equal(tools.length,1);
        assert.equal(tools[0].name,name);
        assert.equal(tools[0].annotations.readOnlyHint,true);
        const schema=tools[0].inputSchema;
        assert.equal(schema.additionalProperties,false);
        if(bound)assert.deepEqual(schema.properties,{});
        else assert.deepEqual(schema.properties.key.enum.sort(),expected.map(([k])=>k).sort());
        if(mode==="question"){
          const request=JSON.parse(fs.readFileSync(source["ci-binding"],"utf8"));
          request.question="What job was skipped?";
          fs.writeFileSync(source["ci-binding"],JSON.stringify(request));
        }
        if(mode==="jobs"){
          const page=JSON.parse(fs.readFileSync(source.jobs,"utf8"));
          page.jobs=page.jobs.slice(1);
          page.total_count=page.jobs.length;
          fs.writeFileSync(source.jobs,JSON.stringify(page));
        }
        if(mode==="bound"){
          // Change a field after startup. The current server is a snapshot.
          const data=JSON.parse(fs.readFileSync(source.delivery,"utf8"));
          data.rows[0].state="cancelled";
          fs.writeFileSync(source.delivery,JSON.stringify(data));
        }
        const replies=await Promise.all(Array.from({length:32},(_,i)=>
          client.callTool({name,arguments:bound?{}:{key:expected[i%4][0]}})));
        for(const [i,reply] of replies.entries()){
          assert.ok(!reply.isError);
          assert.equal(reply.content.length,1);
          const target=expectedBound[mode]??expected[bound?0:i%4][1];
          assert.deepEqual(JSON.parse(reply.content[0].text),target);
        }
        for(const fields of [{key:"unsupported"},{path:"file.json"},{where:{new:true}},{question:"What job failed?"}]){
          await assert.rejects(()=>client.callTool({name,arguments:fields}),/-32602|Expected no arguments|registered key/i);
        }
        await client.ping();
        scenarios.push({mode,correct:replies.length,rejected:4});
      } finally {await client.close()}
    }
  } finally {fs.rmSync(root,{recursive:true,force:true})}
  console.log(JSON.stringify(scenarios));
}
main().catch(e=>{console.error(e);process.exitCode=1});
