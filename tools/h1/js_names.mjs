/** Lexical ownership and finite API/context identities, without source execution. */
import {createHash} from 'node:crypto';

/** Return only literal member tokens; source expressions are never evaluated. */
export function literalMember(node) {
  if(node?.type==='Literal'&&['string','number'].includes(typeof node.value))return {value:node.value};
  if(node?.type==='TemplateLiteral'&&node.expressions.length===0&&typeof node.quasis[0].value.cooked==='string')return {value:node.quasis[0].value.cooked};
  return null;
}

export function names(tree, children, walk, dump) {
  const root={parent:null,kind:'module',declared:new Set(),path:'module'};
  const scopes=new Map(), inner=new Map(), declarations=[], aliases=new Map(), origins=new Map(), firstApi=new Map();
  const unknown={kind:'unknown',base:'',members:[]};
  const ref=(kind,base,members=[],scope=null)=>({kind,base,members,scope});
  const append=(value,member)=>value.kind==='unknown'?value:ref(value.kind,value.base,[...value.members,String(member)],value.scope);
  const display=value=>value.kind==='unknown'?'':(value.kind==='context'?'@context:':value.kind==='binding'&&value.scope!==root?'@local:':'')+value.base+(value.members.length?'.'+value.members.join('.'):'');
  const apiValue=value=>value.kind==='context'||value.kind==='api'&&['assert','test'].includes(value.base);
  const key=scope=>{let map=aliases.get(scope);if(!map){map=new Map();aliases.set(scope,map);}return map;};
  const owner=(scope,id)=>scope.declared.has(id)||!scope.parent?scope:owner(scope.parent,id);
  const declare=(pattern,scope,node)=>{
    if(!pattern)return;
    if(pattern.type==='Identifier'){scope.declared.add(pattern.name);declarations.push({scope,id:pattern.name,node});scopes.set(pattern,scope);}
    else if(pattern.type==='Property')declare(pattern.value,scope,node);
    else if(pattern.type==='AssignmentPattern')declare(pattern.left,scope,node);
    else if(pattern.type==='RestElement')declare(pattern.argument,scope,node);
    else for(const value of pattern.properties??pattern.elements??[])declare(value,scope,node);
  };
  const local=(parent,kind,label)=>({parent,kind,declared:new Set(),path:parent.path+'/'+label});
  function visit(n,scope,parent=null) {
    scopes.set(n,scope);
    if(['FunctionDeclaration','FunctionExpression','ArrowFunctionExpression'].includes(n.type)) {
      if(n.type==='FunctionDeclaration'&&n.id)declare(n.id,scope,n);
      const label=n.id?.name??(parent?.type==='CallExpression'?dump(parent.callee)+':'+dump(parent.arguments[0]):parent?.id?.name??'<function>');
      const child=local(scope,'function',label);inner.set(n,child);
      if(n.type==='FunctionExpression'&&n.id)declare(n.id,child,n);
      for(const p of n.params){declare(p,child,p);visit(p,child,n);}
      visit(n.body,child,n);return;
    }
    if(n.type==='ClassDeclaration'&&n.id)declare(n.id,scope,n);
    if(n.type==='BlockStatement'||['ForStatement','ForInStatement','ForOfStatement','SwitchStatement','CatchClause','StaticBlock','ClassBody'].includes(n.type)) {
      scope=local(scope,n.type==='StaticBlock'?'static':'block',n.type);scopes.set(n,scope);
      if(n.type==='CatchClause')declare(n.param,scope,n);
    }
    if(n.type==='ImportDeclaration')for(const s of n.specifiers)declare(s.local,scope,n);
    if(n.type==='VariableDeclaration') {
      let destination=scope;
      if(n.kind==='var')while(destination.parent&&!['function','static'].includes(destination.kind))destination=destination.parent;
      for(const d of n.declarations)declare(d.id,destination,d);
    }
    for(const child of children(n))visit(child,scope,n);
  }
  visit(tree,root);
  const slot=n=>owner(scopes.get(n)??root,n.name);
  function reference(n) {
    if(n?.type==='Identifier') {
      const scope=slot(n);
      return key(scope).get(n.name)??ref(scope===root&&['assert','test','process'].includes(n.name)?'api':'binding',n.name,[],scope);
    }
    if(n?.type==='MemberExpression') {
      const member=n.computed?literalMember(n.property):{value:n.property.name};
      if(member)return append(reference(n.object),member.value);
    }
    return unknown;
  }
  const name=n=>display(reference(n));
  const set=(id,value,origin=null)=>{
    if(id?.type!=='Identifier'||value.kind==='unknown')return;
    const scope=slot(id);key(scope).set(id.name,value);
    if(origin){let map=origins.get(scope);if(!map){map=new Map();origins.set(scope,map);}map.set(id.name,origin);}
    if(apiValue(value)){let map=firstApi.get(scope);if(!map){map=new Map();firstApi.set(scope,map);}map.set(id.name,Math.min(map.get(id.name)??id.start,id.start));}
  };
  const imported=(source,member,namespace=false)=>(source?.startsWith('node:assert')||['assert','assert/strict'].includes(source))
    ?ref('api','assert',member&&member!=='strict'?[member]:[])
    :source==='node:test'?ref('api','test',namespace?[]:[member??'test'])
    :['node:process','process'].includes(source)?ref('api','process',member?[member]:[]):unknown;
  const assign=(pattern,value,origin=null)=>{
    if(!pattern||value.kind==='unknown')return;
    if(pattern.type==='Identifier')set(pattern,value,origin);
    else if(pattern.type==='AssignmentPattern')assign(pattern.left,value,origin);
    else if(pattern.type==='ObjectPattern')for(const p of pattern.properties) {
      if(p.type!=='Property'||p.computed&&!literalMember(p.key))continue;
      const prop=p.computed?literalMember(p.key).value:p.key.name??p.key.value;
      if(typeof prop==='string')assign(p.value,append(value,prop),origin);
    }
  };
  for(const n of tree.body)if(n.type==='ImportDeclaration')for(const s of n.specifiers)
    set(s.local,imported(n.source.value,s.imported?.name,s.type==='ImportNamespaceSpecifier'));
  const testCall=n=>{
    const target=reference(n);
    return target.kind==='api'&&target.base==='test'&&target.members.length>0
      ||target.kind==='context'&&/^test(?:\.(skip|todo|only))?$/.test(target.members.join('.'));
  };
  for(let pass=0;pass<4;pass++)for(const n of walk(tree)) {
    if(n.type==='VariableDeclarator') {
      let value=reference(n.init);
      if(n.init?.type==='CallExpression'&&n.init.callee.name==='require')value=imported(n.init.arguments[0]?.value);
      assign(n.id,value,n.init?.type==='CallExpression'?null:n.init);
    }
    if(n.type==='AssignmentExpression'&&n.operator==='=')assign(n.left,reference(n.right),n.right);
    if(n.type==='CallExpression'&&testCall(n.callee))for(const fn of n.arguments) {
      if(!inner.has(fn)||!fn.params[0])continue;
      const identity=createHash('sha256').update(inner.get(fn).path).digest('hex');
      assign(fn.params[0],ref('context',identity));
    }
  }
  return {name,reference,testCall,moduleOwner,objectOwner:objectModule,bindingName:n=>n.type==='Identifier'?n.name:name(n),
    apiName:n=>apiValue(reference(n)),
    suiteCall:n=>{const value=reference(n);if(value.kind!=='api'||value.base!=='test')return false;const members=value.members[0]==='test'?value.members.slice(1):value.members;return members.length===1&&['describe','context'].includes(members[0]);},
    contextMethod:n=>{const value=reference(n);return value.kind==='context'&&['skip','todo','runOnly'].includes(value.members.at(-1));},
    apiReplacement:n=>n.type==='Identifier'&&n.start>(firstApi.get(slot(n))?.get(n.name)??Infinity),
    bindings:declarations.filter(d=>d.scope===root).map(d=>[d.id,d.node.loc.start.line])};
  function objectModule(n,seen=new Set()){
    if(n?.type==='MemberExpression')return objectModule(n.object,seen);
    if(n?.type!=='Identifier')return false;
    const scope=slot(n),origin=origins.get(scope)?.get(n.name);
    if(origin&&!seen.has(origin)){seen.add(origin);return objectModule(origin,seen);}
    return scope===root;
  }
  function moduleOwner(n){return n?.type==='Identifier'?slot(n)===root:n?.type==='MemberExpression'?objectModule(n.object):false;}
}
