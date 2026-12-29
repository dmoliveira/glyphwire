// Optional regeneration only. The worktree stores a complete, licensed offline build.
const fs = require("node:fs");
const path = require("node:path");
const {buildSync}=require("esbuild");
const folder=process.cwd();
const build=buildSync({
  stdin:{contents:'export {select, scaleLinear, axisBottom, axisLeft, max, min, median, format} from "d3";',
    resolveDir:folder,sourcefile:"glyphwire-chart.js"},
  platform:"browser",bundle:true,write:false,minify:true,treeShaking:true,
  globalName:"gwD3",format:"iife",legalComments:"none",metafile:true
});
const deps=[...new Set(["d3",...Object.keys(Object.values(build.metafile.outputs)[0].inputs)
  .filter(x=>x.startsWith("node_modules/")).map(x=>x.split("/")[1])])].sort();
const licences=new Map();
for(const name of deps){
  const file=fs.readdirSync(path.join(folder,"node_modules",name)).find(x=>/^license(\.md|\.txt)?$/i.test(x));
  if(!file)throw new Error("missing license "+name);
  const content=fs.readFileSync(path.join(folder,"node_modules",name,file),"utf8").trim();
  licences.set(content,(licences.get(content)||[]).concat(name))
}
let header="/*! Glyphwire chart dependencies. D3 7.9.0 subset, https://d3js.org/\n";
for(const [notice,names] of licences)header+="\n"+names.join(", ")+"\n"+notice+"\n";
const output=header+"*/\n"+build.outputFiles[0].text;
if(output.includes("</script"))throw new Error("unsafe inline script");
fs.writeFileSync(path.join(__dirname,"d3.min.js"),output);
console.log(deps.join(" "),output.length);
