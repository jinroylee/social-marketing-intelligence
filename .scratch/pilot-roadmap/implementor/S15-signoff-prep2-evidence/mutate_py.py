"""Apply one mutation at a time to the server code, run the new HTTP tests (and the edited base test) under the lock, and restore."""
import re, subprocess
R='src/smi_review/'; L='/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh'
OLD='tests/test_assistant_enrichment.py::test_http_gap_review_approval_status_completion_and_later_ask_survive_restart'
M=[('P1 the label is escaped',R+'conversation_reads.py',"'label': _typed(label, str)}","'label': __import__('html').escape(_typed(label, str))}"),
('P2 the value is escaped',R+'conversation_reads.py',"{name: finding.get(name) for name in FINDING_KEYS}","{name: __import__('html').escape(finding[name]) if name == 'value' else finding.get(name) for name in FINDING_KEYS}"),
('P3 the CR4 question is escaped',R+'conversation_reads.py',"{'question': found['question'],","{'question': __import__('html').escape(found['question'] or ''),"),
('P4 the server does not route POST /conversation-turns/ to the API',R+'server.py',"            if api:\n","            if api and '/conversation-turns/' not in self.path:\n"),
('P5 the external search limit is gone','src/smi_assistant/answers.py',"'source_claims_not_independent_verification', 'no_external_search_or_enrichment']","'source_claims_not_independent_verification']"),
('P6 the manifest heading is gone',R+'query_views.py',"<h2>Actual support manifest</h2>","<h2>Manifest</h2>"),
('P7 a blocked answer has no reason',R+'conversation_reads.py',"'reason': _typed(answer.get('reason'), *nullable),","'reason': None if answer.get('status') == 'blocked' else _typed(answer.get('reason'), *nullable),")]
for name,path,old,new in M:
    src=open(path).read(); assert src.count(old)==1,(name,src.count(old))
    open(path,'w').write(src.replace(old,new))
    try: out=subprocess.run([L,'--managed','implementor','--','uv','run','--locked','pytest','-q','-p','no:cacheprovider','tests/test_conversation_http.py',OLD],capture_output=True,text=True)
    finally: open(path,'w').write(src)
    out=out.stdout+out.stderr
    print('##',name,re.findall(r'run_id=(\S+)',out)[:1])
    print('\n'.join('  '+l[:210] for l in out.splitlines() if re.match(r'(FAILED|ERROR|E   .{3}|\d+ (passed|failed)|tests/.*: )',l))[:1300])
