// Load the caller's pinned official SDK. No registry access at evaluation time.
import {createInterface} from "node:readline";
import path from "node:path";
import {pathToFileURL} from "node:url";
import {isDeepStrictEqual} from "node:util";
const {encode,decode}=await import(pathToFileURL(path.resolve(process.argv[2])));
const rl=createInterface({input:process.stdin,crlfDelay:Infinity});
for await (const line of rl){
  const value=JSON.parse(line);
  const text=encode(value);
  if(!isDeepStrictEqual(value,decode(text)))throw Error("TOON round trip failed");
  console.log(JSON.stringify(text));
}
