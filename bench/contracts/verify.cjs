// A single strict, no-emit program. Each saved expression gets its own virtual project.
const fs = require("node:fs");
const ts = require("typescript");
const cases = JSON.parse(fs.readFileSync(0, "utf8"));
const files = new Map();
const roots = [];
for (const [i, entry] of cases.entries()) {
  for (const [name, source] of Object.entries(entry.files)) {
    if (!["app/calculate.ts", "lib/types.ts"].includes(name)) throw Error("unknown path");
    files.set("/case" + i + "/" + name, source);
  }
  roots.push("/case" + i + "/app/calculate.ts");
}
// Only the standard library used for these numeric interfaces is needed.
const options = { strict: true, target: ts.ScriptTarget.ES2022,
  module: ts.ModuleKind.ESNext, moduleResolution: ts.ModuleResolutionKind.Bundler,
  types: [], lib: ["lib.es5.d.ts"], skipLibCheck: true, noEmit: true };
const host = ts.createCompilerHost(options);
const originalGet = host.getSourceFile;
const originalRead = host.readFile;
const originalExists = host.fileExists;
const originalDirectory = host.directoryExists;
host.getSourceFile = (name, version, ...rest) => files.has(name)
  ? ts.createSourceFile(name, files.get(name), version, true)
  : originalGet(name, version, ...rest);
host.readFile = name => files.get(name) ?? originalRead(name);
host.fileExists = name => files.has(name) || originalExists(name);
host.directoryExists = name => /^\/case\d+(\/(app|lib))?$/.test(name) || originalDirectory(name);
const program = ts.createProgram(roots, options, host);
const results = cases.map(c => ({ id: c.id, errors: [] }));
for (const d of ts.getPreEmitDiagnostics(program)) {
  const match = /^\/case(\d+)\//.exec(d.file?.fileName ?? "");
  if (!match) throw Error(ts.flattenDiagnosticMessageText(d.messageText, " "));
  results[Number(match[1])].errors.push(d.code);
}
console.log(JSON.stringify({ version: ts.version, results }));
