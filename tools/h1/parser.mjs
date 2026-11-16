/** Parse data only. Inspected modules are never imported or evaluated. */
import {parse} from 'acorn';
import {readFileSync} from 'node:fs';

try {
  const source = readFileSync(0, 'utf8');
  const comments = [];
  const tree = parse(source, {ecmaVersion: 2022, sourceType: process.argv[2] === '.cjs' ? 'script' : 'module',
    locations: true, onComment: comments});
  const children = node => Object.values(node).flatMap(v => Array.isArray(v) ? v : [v]).filter(v => v && typeof v === 'object' && v.type);
  function* walk(node) { yield node; for (const child of children(node)) yield* walk(child); }
  function canonical(value) {
    if (typeof value === 'number' && !Number.isFinite(value)) return {$number: String(value)};
    if (typeof value === 'bigint') return {$bigint: value.toString()};
    if (Array.isArray(value)) return value.map(canonical);
    if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value)
      .filter(([k]) => !['start','end','loc','raw'].includes(k)).map(([k,v]) => [k,canonical(v)]));
    return value;
  }
  const dump = n => JSON.stringify(canonical(n));
  const aliases = new Map();
  const name = n => !n ? '' : n.type === 'Identifier' ? (aliases.get(n.name) ?? n.name)
    : n.type === 'MemberExpression' && !n.computed ? `${name(n.object)}.${n.property.name}` : '';
  const imported = (source, member) => source?.startsWith('node:assert')
    ? (member && member !== 'strict' ? `assert.${member}` : 'assert')
    : source === 'node:test' ? `test.${member ?? 'test'}` : '';
  for (const n of tree.body) if (n.type === 'ImportDeclaration') for (const s of n.specifiers) {
    const target = imported(n.source.value, s.imported?.name);
    if (target) aliases.set(s.local.name, target);
  }
  for (const n of walk(tree)) if (n.type === 'VariableDeclarator' && n.init?.type === 'CallExpression'
    && n.init.callee.type === 'Identifier' && n.init.callee.name === 'require') {
    const source = n.init.arguments[0]?.value;
    if (n.id.type === 'Identifier' && imported(source)) aliases.set(n.id.name, imported(source));
    if (n.id.type === 'ObjectPattern') for (const p of n.id.properties) {
      const target = imported(source, p.key?.name);
      if (target && p.value?.type === 'Identifier') aliases.set(p.value.name, target);
    }
  }
  for (let i=0;i<3;i++) for (const n of walk(tree)) if (n.type === 'VariableDeclarator' && n.id.type === 'Identifier' && name(n.init)) aliases.set(n.id.name, name(n.init));
  const contextNames = new Set();
  const testCall = target => target.startsWith('test.') || (contextNames.has(target.split('.')[0]) && /\.test(?:\.(skip|todo|only))?$/.test(target));
  for (const n of walk(tree)) if (n.type === 'CallExpression' && testCall(name(n.callee))) {
    for (const a of n.arguments) if (['ArrowFunctionExpression','FunctionExpression'].includes(a.type) && a.params[0]?.type === 'Identifier') contextNames.add(a.params[0].name);
  }
  const result = {units: tree.body.map(n=>[dump(n),n.loc.start.line]), bindings:[], tests:[], assertions:[], raises:[], parameters:[], suppressions:[], broad:[]};
  const regions = new Map();
  function region(n, scope=[]) {
    if (n.type === 'CallExpression' && testCall(name(n.callee))) {
      scope = [...scope, `${name(n.callee)}:${dump(n.arguments[0])}`];
    } else if (['FunctionDeclaration','ClassDeclaration'].includes(n.type)) {
      scope = [...scope, n.id?.name ?? '<anonymous>'];
    }
    regions.set(n, JSON.stringify(scope));
    for (const child of children(n)) region(child, scope);
  }
  region(tree);
  result.units = [];
  function collect(body, scope='') {
    for (const n of body) {
      const call = n.type === 'ExpressionStatement' ? n.expression : null;
      const callback = call?.type === 'CallExpression' && /test\.(describe|context)$/.test(name(call.callee))
        ? call.arguments.find(a=>['ArrowFunctionExpression','FunctionExpression'].includes(a.type)) : null;
      if (callback?.body.type === 'BlockStatement') {
        const shell = canonical(n);
        shell.expression.arguments[call.arguments.indexOf(callback)].body.body = [];
        result.units.push([scope+JSON.stringify(shell),n.loc.start.line]);
        collect(callback.body.body, regions.get(call));
        result.units.push([regions.get(call)+'<end>',n.loc.end.line]);
      } else result.units.push([scope+dump(n),n.loc.start.line]);
    }
  }
  collect(tree.body);
  const executed = new Set();
  function executable(n) {
    executed.add(n);
    if (['FunctionDeclaration','FunctionExpression','ArrowFunctionExpression'].includes(n.type)) return;
    for (const child of children(n)) executable(child);
    if (n.type === 'CallExpression' && /test\.(describe|context)$/.test(name(n.callee))) {
      for (const callback of n.arguments) if (callback.body?.type === 'BlockStatement') executable(callback.body);
    }
  }
  executable(tree);
  for (const n of tree.body) {
    if (n.type === 'ImportDeclaration') for (const s of n.specifiers) result.bindings.push([s.local.name,n.loc.start.line]);
    if (['FunctionDeclaration','ClassDeclaration'].includes(n.type) && n.id) result.bindings.push([n.id.name,n.loc.start.line]);
    if (n.type === 'VariableDeclaration') for (const d of n.declarations) if (d.id.type === 'Identifier') result.bindings.push([d.id.name,n.loc.start.line]);
  }
  const statements = [...walk(tree)].filter(n=>n.type.endsWith('Statement') || n.type.endsWith('Declaration'));
  for (const n of walk(tree)) {
    if (n.type === 'AssignmentExpression' && /^(assert|test)(\.|$)/.test(name(n.left))) result.bindings.push(['!api:'+name(n.left),n.loc.start.line]);
    if (executed.has(n) && ['AssignmentExpression','UpdateExpression','UnaryExpression'].includes(n.type)) {
      const target = name(n.left ?? n.argument);
      if (target && (n.type !== 'UnaryExpression' || n.operator === 'delete')) result.bindings.push(['!write:'+target,n.loc.start.line]);
    }
    if (n.type !== 'CallExpression') continue;
    const target = name(n.callee), line = n.loc.start.line;
    if (executed.has(n) && target === 'process.exit') result.bindings.push(['!terminate:process.exit',line]);
    if (target === 'Object.assign' && n.arguments[0]) {
      const owner = name(n.arguments[0]);
      if (/^(assert|test)(\.|$)/.test(owner)) result.bindings.push(['!api:'+owner,line]);
      else if (executed.has(n) && owner) result.bindings.push(['!write:'+owner,line]);
    }
    if (target === 'assert' || target.startsWith('assert.')) result[target.endsWith('.throws') || target.endsWith('.rejects') ? 'raises':'assertions'].push([dump(n),line]);
    const isTest = testCall(target);
    if (isTest) {
      if (n.arguments[0]?.type === 'Literal' && typeof n.arguments[0].value === 'string') result.tests.push([regions.get(n),line]);
      if (/\.(skip|todo|only)$/.test(target)) result.suppressions.push([target,line]);
      const options = n.arguments[1];
      if (options && !['ArrowFunctionExpression','FunctionExpression','ObjectExpression'].includes(options.type)) result.suppressions.push(['unknown-options:'+dump(options),line]);
      if (options?.type === 'ObjectExpression') for (const p of options.properties) {
        const key = p.key?.name ?? p.key?.value;
        if (p.type === 'SpreadElement' || p.computed || (['skip','todo','only'].includes(key) && !(p.value.type === 'Literal' && p.value.value === false))) result.suppressions.push([dump(p),line]);
      }
    }
    if (contextNames.has(target.split('.')[0]) && ['skip','todo','runOnly'].includes(target.split('.').at(-1))) result.suppressions.push([target,line]);
  }
  for (const c of comments) if (/\b(pragma\s*:\s*no\s*cover|type\s*:\s*ignore)\b/.test(c.value)) {
    const candidates = statements.filter(n=>n.loc.start.line <= c.loc.start.line && n.loc.end.line >= c.loc.start.line).sort((a,b)=>(a.end-a.start)-(b.end-b.start));
    const associated = candidates[0] ?? statements.find(n=>n.start >= c.end);
    const peers = associated ? statements.filter(n=>regions.get(n) === regions.get(associated) && dump(n) === dump(associated)) : [];
    const identity = associated ? `${regions.get(associated)}:${dump(associated)}:${peers.indexOf(associated)}` : '<module>';
    result.suppressions.push([c.value+':'+identity,c.loc.start.line]);
  }
  process.stdout.write(JSON.stringify(result));
} catch { process.stdout.write('{"error":true}'); process.exitCode=2; }
