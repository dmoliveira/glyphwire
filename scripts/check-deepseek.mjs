// Optional check against DeepSeek Harness's official skill discovery package.
// No provider credentials, model request, background watcher or user skill reads.
import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {mkdtempSync, mkdirSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {resolve,join} from "node:path";
import {createRequire} from "node:module";
import {pathToFileURL} from "node:url";
const require = createRequire(resolve(process.argv[2] || ".", "package.json"));
const pkg = "@deepseek-ai/dsh-skill-filesystem";
const {FileSystemSkillProvider} = await import(pathToFileURL(require.resolve(pkg)));
const root=mkdtempSync(join(tmpdir(),"gw-host-"));
const project=join(root,"project");
const cli=process.argv[3] ? resolve(process.argv[3]) : "glyphwire";
const config={dshHome:join(root,"home"),agentsHome:join(root,"shared"),watch:false,bundledSkillDir:join(root,"bundled")};
const provider=new FileSystemSkillProvider({inject(){},get(){},logger:console},
  {signal:new AbortController().signal,invalidate(){}},config);
try{
  mkdirSync(project);
  execFileSync("git",["init","-q",project]);
  execFileSync(cli,["install","deepseek","--project",project]);
  const options={cwd:project};
  const result=await provider.list(options);
  const skills=Array.isArray(result) ? result : result.candidates;
  const hit=skills.find(s=>s.name==="glyphwire");
  assert.ok(hit);
  assert.equal(hit.source,"project-agents");
  const skill=await provider.get(hit,options);
  assert.match(skill.content,/Emit one offered label exactly/);
  console.log(pkg,require(pkg+"/package.json").version,"discovered and loaded Glyphwire");
} finally{
  await provider.dispose();
  rmSync(root,{recursive:true,force:true});
}
