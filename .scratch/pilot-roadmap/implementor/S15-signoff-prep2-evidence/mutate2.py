"""Apply one text mutation at a time to product files, run the Node tests named AC15, and restore the file."""
import re, subprocess, sys
C='src/smi_review/static/client/'
TEXT="node.textContent = fn(translator); labels.push"
REL="relabel() { for (const [node, fn] of labels) node.textContent = fn(translator)"
M=[('N9 the empty status has another text',C+'catalogs.mjs',"'research.answerStatus.empty': 'No permitted published facts'","'research.answerStatus.empty': 'Done'"),
('N11 text() keeps the text and adds an element for markup',C+'conversations.mjs',TEXT,TEXT.replace("fn(translator);","fn(translator); if (node.textContent.includes('<img')) node.append(document.createElement('img'));")),
('N12 the reason line is gone',C+'workspace.mjs',"key !== 'findings' && !first","key !== 'findings' && key !== 'reason' && !first")]
for name,path,old,new in M:
    src=open(path).read(); assert src.count(old)==1,(name,src.count(old))
    open(path,'w').write(src.replace(old,new))
    try: out=subprocess.run(['node','--test','--test-name-pattern=^AC15:','tests/client/conversations.test.mjs'],capture_output=True,text=True).stdout
    finally: open(path,'w').write(src)
    body=out.split('failing tests:')[-1]
    print('##',name); print('  counts',re.findall(r'^ℹ (pass|fail) (\d+)',out,re.M))
    for t,e in re.findall(r'✖ (AC15[^\n]*?) \([\d.]+ms\)\n((?:  .*\n|\n)*)',body): print('  FAIL',t[:75]); print('\n'.join('    '+l for l in e.splitlines() if l.strip() and ' at ' not in l)[:420])
