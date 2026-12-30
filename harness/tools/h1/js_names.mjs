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
  const definitions=new Set(['test','it','describe','context']), modifiers=new Set(['skip','todo','only']);
  const exportAliases=new Map([['default','test'],['suite','describe']]);
  const append=(value,member)=>{
    if(value.kind==='unknown')return value;
    const token=String(member), definition=exportAliases.get(token)??token;
    // Collapse only known exports on the namespace or a recognized definition.
    const knownOwner=value.kind==='api'&&value.base==='test'&&(value.members.length===0||value.members.length===1&&definitions.has(value.members[0]));
    const members=knownOwner&&definitions.has(definition)?[definition]:[...value.members,token];
    return ref(value.kind,value.base,members,value.scope);
  };
  const display=value=>value.kind==='unknown'?'':(value.kind==='context'?'@context:':value.kind==='binding'&&value.scope!==root?'@local:':'')+value.base+(value.members.length?'.'+value.members.join('.'):'');
  const apiValue=value=>value.kind==='context'||value.kind==='api'&&['assert','test'].includes(value.base);
  const key=scope=>{let map=aliases.get(scope);if(!map){map=new Map();aliases.set(scope,map);}return map;};
  const owner=(scope,id)=>scope.declared.has(id)||!scope.parent?scope:owner(scope.parent,id);
  const declare=(pattern,scope,node,kind='binding')=>{
    if(!pattern)return;
    if(pattern.type==='Identifier'){scope.declared.add(pattern.name);declarations.push({scope,id:pattern.name,node,kind});scopes.set(pattern,scope);}
    else if(pattern.type==='Property')declare(pattern.value,scope,node,kind);
    else if(pattern.type==='AssignmentPattern')declare(pattern.left,scope,node,kind);
    else if(pattern.type==='RestElement')declare(pattern.argument,scope,node,kind);
    else for(const value of pattern.properties??pattern.elements??[])declare(value,scope,node,kind);
  };
  const local=(parent,kind,label)=>({parent,kind,declared:new Set(),path:parent.path+'/'+label});
  function visit(n,scope,parent=null) {
    scopes.set(n,scope);
    if(['FunctionDeclaration','FunctionExpression','ArrowFunctionExpression'].includes(n.type)) {
      if(n.type==='FunctionDeclaration'&&n.id)declare(n.id,scope,n,'function');
      const label=n.id?.name??(parent?.type==='CallExpression'?dump(parent.callee)+':'+dump(parent.arguments[0]):parent?.id?.name??'<function>');
      const child=local(scope,'function',label);inner.set(n,child);
      if(n.type==='FunctionExpression'&&n.id)declare(n.id,child,n,'function-expression-name');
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
      for(const d of n.declarations)declare(d.id,destination,d,n.kind);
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
    :source==='node:test'?ref('api','test',namespace?[]:[exportAliases.get(member)??member??'test'])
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
  const definition=n=>{
    const value=reference(n);
    if(value.kind==='context') {
      return value.members[0]==='test'&&(value.members.length===1||value.members.length===2&&modifiers.has(value.members[1]))
        ?{kind:'test',modifier:value.members[1]}:null;
    }
    if(value.kind!=='api'||value.base!=='test')return null;
    let members=value.members[0]==='test'&&definitions.has(value.members[1])?value.members.slice(1):value.members;
    if(members.length===1&&modifiers.has(members[0]))members=['test',members[0]];
    return definitions.has(members[0])&&(members.length===1||members.length===2&&modifiers.has(members[1]))
      ?{kind:members[0],modifier:members[1]}:null;
  };
  const testCall=n=>definition(n)!==null;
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
  const records=new Map(), changed=new Set(), generated=new Map();
  for(const entry of declarations) {
    let map=records.get(entry.scope);if(!map){map=new Map();records.set(entry.scope,map);}
    const entries=map.get(entry.id)??[];entries.push(entry);map.set(entry.id,entries);
  }
  const entries=n=>n?.type==='Identifier'?records.get(slot(n))?.get(n.name)??[]:[];
  const record=n=>{
    const all=entries(n), visible=all.some(entry=>entry.kind!=='function-expression-name')?all.filter(entry=>entry.kind!=='function-expression-name'):all;
    return visible.length===1?visible[0]:null;
  };
  function writes(pattern) {
    if(!pattern)return;
    if(pattern.type==='Identifier'){for(const entry of entries(pattern))changed.add(entry);return;}
    if(pattern.type==='Property')writes(pattern.value);
    else if(pattern.type==='RestElement')writes(pattern.argument);
    else if(pattern.type==='AssignmentPattern')writes(pattern.left);
    else if(['ArrayPattern','ObjectPattern'].includes(pattern.type))for(const child of pattern.elements??pattern.properties)writes(child);
  }
  for(const node of walk(tree)) {
    if(node.type==='AssignmentExpression')writes(node.left);
    if(node.type==='UpdateExpression'||node.type==='UnaryExpression'&&node.operator==='delete')writes(node.argument);
    if(['ForInStatement','ForOfStatement'].includes(node.type)&&node.left.type!=='VariableDeclaration')writes(node.left);
    if(node.type==='ForOfStatement'&&node.left.type==='VariableDeclaration'&&node.left.kind==='const'
      &&node.left.declarations.length===1&&node.left.declarations[0].id.type==='Identifier'&&node.right.type==='ArrayExpression') {
      const entry=record(node.left.declarations[0].id);if(entry)generated.set(entry,node.right);
    }
    if(node.type==='CallExpression'&&node.callee.type==='MemberExpression'&&node.callee.object.type==='ArrayExpression'
      &&(node.callee.computed?literalMember(node.callee.property)?.value:node.callee.property.name)==='forEach') {
      const callback=node.arguments[0];
      if(inner.has(callback)&&callback.params[0]?.type==='Identifier') {
        const entry=record(callback.params[0]);if(entry)generated.set(entry,node.callee.object);
      }
    }
  }
  const titleCache=new Map(), resolving=new Set(), cyclic=new Set();
  function title(node) {
    if(!node)return false;
    if(node.type==='Literal')return typeof node.value==='string';
    if(node.type==='TemplateLiteral')return true;
    if(node.type==='BinaryExpression'&&node.operator==='+')return title(node.left)||title(node.right);
    if(node.type!=='Identifier')return false;
    const entry=record(node);
    if(!entry||changed.has(entry))return false;
    if(titleCache.has(entry))return titleCache.get(entry);
    if(resolving.has(entry)){for(const current of resolving)cyclic.add(current);return false;}
    resolving.add(entry);
    const array=generated.get(entry);
    const result=array?array.elements.every(element=>element&&element.type!=='SpreadElement'&&title(element))
      :entry.kind==='const'&&entry.node.id.type==='Identifier'&&title(entry.node.init);
    resolving.delete(entry);
    const known=Boolean(result&&!cyclic.has(entry));titleCache.set(entry,known);return known;
  }
  function callback(node) {
    if(!node)return false;
    if(['FunctionExpression','ArrowFunctionExpression'].includes(node.type))return true;
    const entry=record(node);
    return Boolean(entry&&!changed.has(entry)&&(entry.kind==='function'
      ||entry.kind==='const'&&entry.node.id.type==='Identifier'&&['FunctionExpression','ArrowFunctionExpression'].includes(entry.node.init?.type)));
  }
  const argumentKind=node=>title(node)?'title':callback(node)?'callback':'unknown';
  return {name,reference,testCall,argumentKind,moduleOwner,objectOwner:objectModule,bindingName:n=>n.type==='Identifier'?n.name:name(n),
    apiName:n=>apiValue(reference(n)),
    suiteCall:n=>{const value=definition(n);return Boolean(value&&!value.modifier&&['describe','context'].includes(value.kind));},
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
