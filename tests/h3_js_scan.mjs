/**
 * Print the JavaScript syntax facts that the H3 registry scan (tests/h3_registry_scan.py) reads.
 *
 * Usage: node tests/h3_js_scan.mjs TOOLS_DIR < request.json
 *
 * The request is {"files": [{"name": NAME, "source": TEXT}, ...]}. Each source is parsed by the locked Acorn
 * 8.15.0 package of TOOLS_DIR/node_modules as ECMAScript 2022 module text. The inspected modules are never
 * imported or evaluated. The script prints one JSON object:
 *
 * - {"files": [FACTS, ...]} in request order, or
 * - {"error": {"kind": "acorn", "message": TEXT}} when the locked package is missing or has another version, or
 * - {"error": {"kind": "syntax", "name": NAME, "message": TEXT}} for the first source that Acorn rejects.
 *
 * FACTS holds flat lists only, so that no JSON reader needs recursion:
 *
 * - "strings": [start, line, value] for each string literal and each template without a substitution (its
 *   cooked value), in source order.
 * - "properties": [start, line, keyKind, key, flags, value] for each property of an object literal or object
 *   pattern, in source order. keyKind is "identifier", "string" or "other"; flags lists "computed",
 *   "shorthand", "method", "accessor" and "pattern"; value indexes "nodes", or is -1 for a pattern property.
 * - "nodes": the expression tree of each object-literal property value, as [type, line, ...]:
 *   ["string", line, value], ["template", line, substitutions, cooked], ["binary", line, operator, left, right],
 *   ["logical", line, operator, left, right], ["conditional", line, test, consequent, alternate], and
 *   ["other", line, estreeType] for every other expression, whose children are not listed.
 *
 * The parser is Acorn with one plugin (see optionalMemberKeywords). Acorn is recursive, so the parse runs in a
 * worker thread with a large stack. The walks here use explicit stacks.
 */
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {Worker, isMainThread, parentPort, workerData} from 'node:worker_threads';

const ACORN_VERSION = '8.15.0';
const STACK_MB = 512;

function children(node) {
  const result = [];
  for (const [key, value] of Object.entries(node)) {
    if (key === 'loc') continue;
    if (Array.isArray(value)) {
      for (const item of value) if (item && typeof item.type === 'string') result.push(item);
    } else if (value && typeof value === 'object' && typeof value.type === 'string') {
      result.push(value);
    }
  }
  return result;
}

function expressionTree(root, nodes) {
  const index = nodes.length;
  const pending = [[root, index]];
  nodes.push(null);
  const slot = node => {
    nodes.push(null);
    pending.push([node, nodes.length - 1]);
    return nodes.length - 1;
  };
  while (pending.length) {
    const [node, at] = pending.pop();
    const line = node.loc.start.line;
    if (node.type === 'Literal' && typeof node.value === 'string') {
      nodes[at] = ['string', line, node.value];
    } else if (node.type === 'TemplateLiteral') {
      nodes[at] = ['template', line, node.expressions.length, node.expressions.length ? null : node.quasis[0].value.cooked];
    } else if (node.type === 'BinaryExpression' || node.type === 'LogicalExpression') {
      nodes[at] = [node.type === 'BinaryExpression' ? 'binary' : 'logical', line, node.operator, slot(node.left), slot(node.right)];
    } else if (node.type === 'ConditionalExpression') {
      nodes[at] = ['conditional', line, slot(node.test), slot(node.consequent), slot(node.alternate)];
    } else {
      nodes[at] = ['other', line, node.type];
    }
  }
  return index;
}

function facts(tree) {
  const strings = [];
  const properties = [];
  const nodes = [];
  const pending = [[tree, false]];
  while (pending.length) {
    const [node, inPattern] = pending.pop();
    const line = node.loc.start.line;
    if (node.type === 'Literal' && typeof node.value === 'string') {
      strings.push([node.start, line, node.value]);
    } else if (node.type === 'TemplateLiteral' && node.expressions.length === 0) {
      strings.push([node.start, line, node.quasis[0].value.cooked]);
    } else if (node.type === 'Property') {
      const key = node.key;
      const keyKind = key.type === 'Identifier' ? 'identifier'
        : key.type === 'Literal' && typeof key.value === 'string' ? 'string' : 'other';
      const flags = [];
      if (node.computed) flags.push('computed');
      if (node.shorthand) flags.push('shorthand');
      if (node.method) flags.push('method');
      if (node.kind !== 'init') flags.push('accessor');
      if (inPattern) flags.push('pattern');
      const name = keyKind === 'identifier' ? key.name : keyKind === 'string' ? key.value : null;
      properties.push([node.start, line, keyKind, name, flags, inPattern ? -1 : expressionTree(node.value, nodes)]);
    }
    const list = children(node);
    for (let i = list.length - 1; i >= 0; i -= 1) pending.push([list[i], node.type === 'ObjectPattern']);
  }
  const order = (a, b) => a[0] - b[0];
  return {strings: strings.sort(order), properties: properties.sort(order), nodes};
}

async function loadAcorn(tools) {
  const directory = join(tools, 'node_modules', 'acorn');
  let version;
  try {
    version = JSON.parse(readFileSync(join(directory, 'package.json'), 'utf8')).version;
  } catch {
    return {error: `the locked Acorn ${ACORN_VERSION} package is missing from ${join(tools, 'node_modules')}`};
  }
  if (version !== ACORN_VERSION) {
    return {error: `${join(tools, 'node_modules')} holds Acorn ${version}, not the locked ${ACORN_VERSION}`};
  }
  return {acorn: await import(pathToFileURL(join(directory, 'dist', 'acorn.mjs')).href)};
}

/**
 * Acorn 8.15.0 puts a `/` after `?.` and a keyword name (`obj?.return / 2`) in regex position, although it
 * already reads a `/` after `.` and a keyword name as division. This plugin applies the `.` rule after `?.` too
 * and changes nothing else (constraint 49).
 */
function optionalMemberKeywords(acorn) {
  return acorn.Parser.extend(Base => class extends Base {
    updateContext(prevType) {
      if (this.type.keyword && prevType === acorn.tokTypes.questionDot) {
        this.exprAllowed = false;
        return;
      }
      super.updateContext(prevType);
    }
  });
}

async function work({tools, request}) {
  const {acorn, error} = await loadAcorn(tools);
  if (error) return {error: {kind: 'acorn', message: error}};
  const Parser = optionalMemberKeywords(acorn);
  const result = [];
  for (const {name, source} of request.files) {
    let tree;
    try {
      tree = Parser.parse(source, {ecmaVersion: 2022, sourceType: 'module', locations: true});
    } catch (problem) {
      if (!(problem instanceof SyntaxError)) throw problem;
      return {error: {kind: 'syntax', name, message: problem.message}};
    }
    result.push(facts(tree));
  }
  return {files: result};
}

if (isMainThread) {
  const request = JSON.parse(readFileSync(0, 'utf8'));
  const worker = new Worker(new URL(import.meta.url), {
    workerData: {tools: process.argv[2], request}, resourceLimits: {stackSizeMb: STACK_MB}});
  worker.once('message', message => process.stdout.write(message));
  worker.once('error', problem => {
    process.stderr.write(`${problem?.stack ?? problem}\n`);
    process.exitCode = 1;
  });
} else {
  parentPort.postMessage(JSON.stringify(await work(workerData)));
}
