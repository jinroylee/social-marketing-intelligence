/** Lexical slots and the closed import/alias/context resolution boundary. */
import {createHash} from 'node:crypto';

export function names(tree, children, walk, dump) {
  const root={parent:null,kind:'module',declared:new Set(),path:'module'};
  const scopes=new Map(), inner=new Map(), declarations=[], aliases=new Map();
  const key=(scope,id)=>{let map=aliases.get(scope);if(!map){map=new Map();aliases.set(scope,map);}return map;};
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
  const name=n=>!n?'':n.type==='Identifier'?(key(slot(n),n.name).get(n.name)??(slot(n)===root?n.name:'@local:'+n.name))
    :n.type==='MemberExpression'&&(!n.computed||n.property.type==='Literal'&&['string','number'].includes(typeof n.property.value))
      ? (name(n.object)?name(n.object)+'.'+(n.computed?n.property.value:n.property.name):''):'';
  const set=(id,value)=>{if(id?.type==='Identifier'&&value)key(slot(id),id.name).set(id.name,value);};
  const imported=(source,member,namespace=false)=>source?.startsWith('node:assert')
    ?(member&&member!=='strict'?`assert.${member}`:'assert')
    :source==='node:test'?(namespace?'test':`test.${member??'test'}`):'';
  const assign=(pattern,value)=>{
    if(!pattern||!value)return;
    if(pattern.type==='Identifier')set(pattern,value);
    else if(pattern.type==='AssignmentPattern')assign(pattern.left,value);
    else if(pattern.type==='ObjectPattern')for(const p of pattern.properties) {
      if(p.type!=='Property'||p.computed&&p.key.type!=='Literal')continue;
      const prop=p.key.name??p.key.value;
      if(typeof prop==='string')assign(p.value,value+'.'+prop);
    }
  };
  for(const n of tree.body)if(n.type==='ImportDeclaration')for(const s of n.specifiers)
    set(s.local,imported(n.source.value,s.imported?.name,s.type==='ImportNamespaceSpecifier'));
  const contexts=new Set();
  const testCall=target=>target.startsWith('test.')||(contexts.has(target.split('.')[0])&&/\.test(?:\.(skip|todo|only))?$/.test(target));
  for(let pass=0;pass<4;pass++)for(const n of walk(tree)) {
    if(n.type==='VariableDeclarator') {
      let value=name(n.init);
      if(n.init?.type==='CallExpression'&&n.init.callee.name==='require')value=imported(n.init.arguments[0]?.value);
      assign(n.id,value);
    }
    if(n.type==='CallExpression'&&testCall(name(n.callee)))for(const fn of n.arguments) {
      if(!inner.has(fn)||!fn.params[0])continue;
      const context='ctx'+createHash('sha256').update(inner.get(fn).path).digest('hex');
      contexts.add(context);assign(fn.params[0],context);
    }
  }
  return {name,contexts,testCall,moduleOwner,
    bindings:declarations.filter(d=>d.scope===root).map(d=>[d.id,d.node.loc.start.line])};
  function moduleOwner(n){return n?.type==='Identifier'?slot(n)===root:n?.type==='MemberExpression'?moduleOwner(n.object):false;}
}
