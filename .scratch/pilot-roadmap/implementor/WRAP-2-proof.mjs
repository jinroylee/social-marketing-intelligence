// The token list of each module without comments, by the locked Acorn parser.
// usage: node WRAP-2-proof.mjs ACORN < {"name": "source", ...}  ->  {"name": [[type, text], ...], ...}
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const acorn = await import(pathToFileURL(process.argv[2]).href);
const out = {};
for (const [name, source] of Object.entries(JSON.parse(readFileSync(0, 'utf8')))) {
  const tokens = [];
  acorn.parse(source, {ecmaVersion: 'latest', sourceType: 'module', allowHashBang: true,
    onToken: token => tokens.push([token.type.label, source.slice(token.start, token.end)])});
  out[name] = tokens;
}
process.stdout.write(JSON.stringify(out));
