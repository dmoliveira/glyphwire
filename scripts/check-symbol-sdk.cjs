// Run only the local server entries prepared by bench.exact in the disposable project.
const {Client}=require("@modelcontextprotocol/sdk/client/index.js");
const {StdioClientTransport}=require("@modelcontextprotocol/sdk/client/stdio.js");
const assert=require("node:assert/strict"), fs=require("node:fs");
const {specs,queries}=JSON.parse(fs.readFileSync(0,"utf8"));
const elapsed=t=>Math.round(performance.now()*1000-t);
const start=()=>Math.round(performance.now()*1000);
(async()=>{
  const clients={},connect=start();
  try {
    for(const [id,{command,args}] of Object.entries(specs)){
      const env={HOME:process.env.HOME,PATH:process.env.PATH};
      const transport=new StdioClientTransport({command,args,env,cwd:process.cwd(),stderr:"pipe"});
      const client=new Client({name:"glyphwire-test",version:"0.2.0"});
      await client.connect(transport);
      clients[id]=client;
      const {tools}=await client.listTools();
      assert.deepEqual(tools.map(t=>t.name),["find_symbol"]);
      await client.ping();
    }
    const setup_us=elapsed(connect),values=[];
    for(const {scope,name} of queries){
      const now=start();
      const reply=await clients[scope].callTool({name:"find_symbol",arguments:{name}});
      const us=elapsed(now);
      assert.ok(!reply.isError);
      assert.equal(reply.content.length,1);
      values.push({us,raw:reply.content[0].text});
    }
    await assert.rejects(()=>clients.adapters.callTool({name:"find_symbol",arguments:{name:"Bridge",path:"../elsewhere.py"}}),/exact Python identifier|-32602/i);
    await clients.adapters.ping();
    process.stdout.write(JSON.stringify({setup_us,values,rejected_path:true}));
  } finally {for(const client of Object.values(clients))await client.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
