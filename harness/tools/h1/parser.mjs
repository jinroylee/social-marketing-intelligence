/** Parse data only. Inspected modules are never imported or evaluated. */
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {literalMember, names} from './js_names.mjs';

try {
  // The locked Acorn package belongs to tools/package.json; a managed source finds it in a directory above the source.
  const {parse} = createRequire(new URL('../../../tools/package.json', import.meta.url))('acorn');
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
  function expectationSpelling(node) {
    if(node?.type==='Identifier')return node.name;
    if(node?.type==='MemberExpression') {
      const member=node.computed?literalMember(node.property):{value:node.property.name};
      if(member)return expectationSpelling(node.object)+'.'+member.value;
    }
    return '';
  }
  const resolved = names(tree, children, walk, dump);
  const {name, testCall} = resolved;
  const result = {units: tree.body.map(n=>[dump(n),n.loc.start.line]), bindings:[], tests:[], assertions:[], raises:[], parameters:[], suppressions:[], broad:[]};
  function testOptions(call) {
    const [first,second]=call.arguments;
    if(!first)return [];
    const kind=resolved.argumentKind(first);
    if(kind==='title')return second&&resolved.argumentKind(second)!=='callback'?[second]:[];
    if(kind==='callback'&&call.arguments.length===1)return [];
    const options=[first];
    if(second?.type==='ObjectExpression'||call.arguments.length>=3&&second&&resolved.argumentKind(second)!=='callback')options.push(second);
    return options;
  }
  const staticTitle=n=>{
    const value=literalMember(n)?.value;
    return typeof value==='string'?JSON.stringify(value):null;
  };
  const regions = new Map();
  function region(n, scope=[]) {
    if (n.type === 'CallExpression' && testCall(n.callee)) {
      scope = [...scope, `${name(n.callee)}:${staticTitle(n.arguments[0])??dump(n.arguments[0])}`];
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
      const callback = call?.type === 'CallExpression' && resolved.suiteCall(call.callee)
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
    if (['FunctionDeclaration','FunctionExpression','ArrowFunctionExpression'].includes(n.type)) {
      for(const param of n.params)executable(param);
      return;
    }
    for (const child of children(n)) executable(child);
    if (n.type === 'CallExpression' && resolved.suiteCall(n.callee)) {
      for (const callback of n.arguments) if (callback.body?.type === 'BlockStatement') executable(callback.body);
    }
  }
  executable(tree);
  for(const n of walk(tree)) {
    if(['FunctionDeclaration','FunctionExpression','ArrowFunctionExpression'].includes(n.type))for(const p of n.params)executable(p);
    if(['ClassDeclaration','ClassExpression'].includes(n.type)&&!executed.has(n))executable(n);
  }
  result.bindings = resolved.bindings;
  const statements = [...walk(tree)].filter(n=>n.type.endsWith('Statement') || n.type.endsWith('Declaration'));
  const apiOwner = node => resolved.apiName(node) || /^globalThis\.(assert|test|it|describe|context)(\.|$)/.test(name(node));
  const literal = n => literalMember(n) !== null;
  function targets(n) {
    if(!n)return [];
    if(['Identifier','MemberExpression'].includes(n.type))return [n];
    if(n.type==='Property')return targets(n.value);
    if(n.type==='RestElement')return targets(n.argument);
    if(n.type==='AssignmentPattern')return targets(n.left);
    return (n.properties??n.elements??[]).flatMap(targets);
  }
  const mutation = (owner,line) => {
    const value=name(owner);
    if(apiOwner(owner))result.bindings.push(['!api:'+value,line]);
    else if(value&&resolved.objectOwner(owner))result.bindings.push(['!write:'+value,line]);
  };
  for (const n of walk(tree)) {
    if(['AssignmentExpression','UpdateExpression','UnaryExpression','ForInStatement','ForOfStatement'].includes(n.type) && (n.type!=='UnaryExpression'||n.operator==='delete')) {
      for(const target of targets(n.left??n.argument)) {
        const value=resolved.bindingName(target);
        if(target.type==='MemberExpression'&&target.computed&&!literal(target.property))continue;
        if((target.type==='MemberExpression'&&apiOwner(target))||resolved.apiReplacement(target))result.bindings.push(['!api:'+value,n.loc.start.line]);
        if(value&&resolved.moduleOwner(target))result.bindings.push(['!write:'+value,n.loc.start.line]);
      }
    }
    if (n.type !== 'CallExpression') continue;
    const target = name(n.callee), line = n.loc.start.line;
    if (executed.has(n) && ['process.exit','process.reallyExit'].includes(target)) result.bindings.push(['!terminate:'+target,line]);
    if(target==='Object.assign'&&n.arguments[0])mutation(n.arguments[0],line);
    if(['Object.defineProperty','Reflect.set','Reflect.defineProperty'].includes(target)&&n.arguments[0]&&literal(n.arguments[1]))mutation(n.arguments[0],line);
    if(target==='Object.defineProperties'&&n.arguments[0]&&n.arguments[1]?.type==='ObjectExpression'
      &&n.arguments[1].properties.some(p=>p.type==='Property'&&(!p.computed||literal(p.key))))mutation(n.arguments[0],line);
    const reference=resolved.reference(n.callee);
    const expectation=reference.kind==='api'&&reference.base==='assert'?target:expectationSpelling(n.callee);
    if (expectation === 'assert' || expectation.startsWith('assert.')) result[expectation.endsWith('.throws') || expectation.endsWith('.rejects') ? 'raises':'assertions'].push([dump(n),line]);
    const isTest = testCall(n.callee);
    if (isTest) {
      if (staticTitle(n.arguments[0])!==null) result.tests.push([regions.get(n),line]);
      if (/\.(skip|todo|only)$/.test(target)) result.suppressions.push([target,line]);
      for(const options of testOptions(n)) {
        if(options.type!=='ObjectExpression')result.suppressions.push(['unknown-options:'+dump(options),line]);
        if(options.type==='ObjectExpression')for(const p of options.properties) {
          const key=p.key?.name??p.key?.value;
          if(p.type==='SpreadElement'||p.computed||(['skip','todo','only'].includes(key)&&!(p.value.type==='Literal'&&p.value.value===false)))result.suppressions.push([dump(p),line]);
        }
      }
    }
    if (resolved.contextMethod(n.callee)) result.suppressions.push([target,line]);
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
