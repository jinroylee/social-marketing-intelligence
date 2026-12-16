"""Apply one text mutation at a time to product files, run the Node tests named AC15, and restore the file."""
import re, subprocess, sys
C='src/smi_review/static/client/'
TEXT="node.textContent = fn(translator); labels.push"
REL="relabel() { for (const [node, fn] of labels) node.textContent = fn(translator)"
M=[('N1 conversations.mjs text() writes innerHTML',C+'conversations.mjs',TEXT,TEXT.replace('textContent','innerHTML')),
('N2 workspace.mjs text() writes innerHTML',C+'workspace.mjs',TEXT,TEXT.replace('textContent','innerHTML')),
('N3 conversations.mjs relabel() writes innerHTML',C+'conversations.mjs',REL,REL.replace('textContent','innerHTML')),
('N4 workspace.mjs relabel() writes innerHTML',C+'workspace.mjs',REL,REL.replace('textContent','innerHTML')),
('N5 the cost link has the search link text',C+'workspace.mjs',"costs: tr => tr.t('conversation.link.costs')","costs: tr => tr.t('conversation.link.query')"),
('N6 the limit text changes',C+'catalogs.mjs',"'No external search or enrichment'","'Limited'"),
('N7 the saved search link is gone',C+'workspace.mjs',"'data-answer-query': ''","'data-x': ''"),
('N8 the enrichment link has another text',C+'conversations.mjs',"enrichmentLink: tr => tr.t('conversation.link.enrichment')","enrichmentLink: tr => tr.t('conversation.link.answer')"),
('N9 the empty status has the ready text',C+'catalogs.mjs',"  empty: tr => tr.t('research.answerStatus.empty')","  empty: tr => tr.t('research.answerStatus.succeeded')"),
('N10 the finding count line is gone',C+'workspace.mjs',"key !== 'findings' && !first","key !== 'findings' && key !== 'finding_count' && !first")]
for name,path,old,new in M:
    src=open(path).read(); assert src.count(old)==1,(name,src.count(old))
    open(path,'w').write(src.replace(old,new))
    try: out=subprocess.run(['node','--test','--test-name-pattern=^AC15:','tests/client/conversations.test.mjs'],capture_output=True,text=True).stdout
    finally: open(path,'w').write(src)
    body=out.split('failing tests:')[-1]
    print('##',name); print('  counts',re.findall(r'^ℹ (pass|fail) (\d+)',out,re.M))
    for t,e in re.findall(r'✖ (AC15[^\n]*?) \([\d.]+ms\)\n((?:  .*\n|\n)*)',body): print('  FAIL',t[:75]); print('\n'.join('    '+l for l in e.splitlines() if l.strip() and ' at ' not in l)[:420])
