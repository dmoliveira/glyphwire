// Real TypeScript MCP client. Only starts the built-in, read-only fixture.
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {Client} = require("@modelcontextprotocol/sdk/client/index.js");
const {StdioClientTransport} = require("@modelcontextprotocol/sdk/client/stdio.js");

async function verify() {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),"glyphwire-sdk-"));
  const cli=process.argv[2]?path.resolve(process.argv[2]):"glyphwire";
  const env={HOME:root,PATH:process.env.PATH};
  if (process.env.TIKTOKEN_CACHE_DIR) env.TIKTOKEN_CACHE_DIR=path.resolve(process.env.TIKTOKEN_CACHE_DIR);
  const run=(args,input)=>execFileSync(cli,args,{input,cwd:root,env,encoding:"utf8"});
  const {command,args}=JSON.parse(run(["config","--host","generic","--demo"])).mcpServers.glyphwire;
  const client=new Client({name:"glyphwire-sdk-check",version:"0.2.0"});
  const transport=new StdioClientTransport({command,args,env,cwd:root,stderr:"pipe"});
  try {
    await client.connect(transport);
    await client.ping();
    const {tools}=await client.listTools();
    assert.deepEqual(tools.map(t=>t.name),["checks","original"]);
    const probe=async name=>(await client.callTool({name,arguments:{}})).content[0].text;
    const before=await probe("original"),deadline=Date.now()+60000;
    while (await probe("checks")===before) {
      assert.ok(Date.now()<deadline,"No active tokenizer after 60s");
      await new Promise(resolve=>setTimeout(resolve,500));
    }
    const name=i=>i%2?"checks":"original";
    const results=await Promise.all(Array.from({length:32},(_,i)=>client.callTool({name:name(i),arguments:{}})));
    const [original,compressed]=results.map(r=>r.content[0].text);
    assert.ok(compressed.length<original.length);
    assert.equal(run(["expand","--kind","tree"],compressed).trim(),original);
    const items=JSON.parse(original);
    assert.equal(items.length,12);
    assert.deepEqual(items.filter(x=>x.test_status==="failed").map(x=>x.test_id),[7]);
    results.forEach((result,i)=>{
      assert.equal(result.content.length,1);
      assert.ok(!result.isError);
      assert.equal(result.content[0].text,i%2?compressed:original);
    });
    console.log("MCP SDK verified initialization, ping, discovery, 32 concurrent calls, unchanged control and exact restoration.");
  } finally {
    await client.close();
    fs.rmSync(root,{force:true,recursive:true});
  }
}
verify().catch(e=>{console.error(e);process.exitCode=1});
