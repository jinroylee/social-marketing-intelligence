"""Build an immutable H2 request and verify only a disposable clone's authority."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'.scratch/pilot-roadmap/implementor'
BRANCH='approval/H2-signoff-2026-11-18'
DECISION='H2-signoff-2026-11-18'


def git(repo,*args,data=None,env=None):
    return subprocess.run(['git','-C',str(repo),*args],input=data,env=env,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout


def side(revision,path):
    entry=git(ROOT,'ls-tree','-z',revision,'--',path)
    if not entry:return None,None
    fields,name=entry.rstrip(b'\0').split(b'\t',1)
    mode,kind,oid=fields.decode().split();assert name.decode()==path and kind=='blob'
    return mode,hashlib.sha256(git(ROOT,'cat-file','blob',oid)).hexdigest()


def main():
    candidate=git(ROOT,'rev-parse','HEAD').decode().strip()
    base=git(ROOT,'rev-parse','b662c7a^{commit}').decode().strip()
    control_branch=git(ROOT,'symbolic-ref','HEAD').decode().strip()
    common=Path(os.fsdecode(git(ROOT,'rev-parse','--path-format=absolute','--git-common-dir').strip())).resolve()
    assert not git(ROOT,'ls-tree',candidate,'--','tools/check_approvals.json')
    existing=subprocess.run(['git','-C',str(ROOT),'show-ref','--verify','--quiet','refs/heads/'+BRANCH])
    assert existing.returncode==1,'Approval branch already exists; do not replace it.'
    logs=[];cases=[]
    with tempfile.TemporaryDirectory(prefix='h2-signoff-prep-') as temporary:
        clone=Path(temporary)/'repo'
        subprocess.run(['git','clone','--quiet','--no-hardlinks','--no-checkout',str(ROOT),str(clone)],check=True)
        synthetic=Path(os.fsdecode(git(clone,'rev-parse','--path-format=absolute','--git-common-dir').strip())).resolve()
        assert synthetic!=common and not synthetic.is_relative_to(common)
        assert not (synthetic/'objects/info/alternates').exists()
        context=synthetic/'h1-trust/context.json';context.parent.mkdir()
        h1_commit=git(ROOT,'rev-parse','approval/H1-signoff-2026-11-17').decode().strip()
        h1_hash=hashlib.sha256(git(ROOT,'show',h1_commit+':tools/check_approvals.json')).hexdigest()
        h1={'approval_commit':h1_commit,'manifest_sha256':h1_hash,'decision_id':'H1-signoff-2026-11-17'}
        trust={'schema_version':1,'approvals':[h1],'revoked':[]}
        def install():context.write_text(json.dumps(trust,indent=2)+'\n')
        def guard(label,head):
            command=[sys.executable,str(ROOT/'tools/check_test_integrity.py'),'--repo',str(clone),'--base',base,'--head',head]
            result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            logs.append('['+label+'] command='+json.dumps(command)+'\n'+result.stdout.decode()+'command_exit='+str(result.returncode)+'\n')
            found=[{'path':json.loads(p),'line':int(line),'rule':rule} for p,line,rule in re.findall(r'^("(?:[^"\\]|\\.)*"):(\d+): ([A-Z_]+): ',result.stdout.decode(),re.M)]
            cases.append({'label':label,'exit_code':result.returncode,'command':command,'violations':found})
            return result.returncode,found
        install();code,found=guard('without-H2-approval',candidate)
        expected=[{'path':p,'line':1,'rule':'PROTECTED_CHANGE'} for p in ('tools/role_worktrees/AGENTS.md','tools/role_worktrees/CLAUDE.md')]
        assert code==1 and found==expected,found
        entries=[]
        for item in found:
            path=item['path'];before_mode,before_hash=side(base,path);after_mode,after_hash=side(candidate,path)
            entries.append({'path':path,'before_sha256':before_hash,'after_sha256':after_hash,
                'before_mode':before_mode,'after_mode':after_mode,'rules':['PROTECTED_CHANGE']})
        manifest={'schema_version':1,'approvals':[{'ticket':'H2','base_sha':base,'paths':entries}]}
        data=(json.dumps(manifest,indent=2)+'\n').encode();manifest_hash=hashlib.sha256(data).hexdigest()
        blob=git(ROOT,'hash-object','-w','--stdin',data=data).decode().strip()
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(temporary)/'approval-index'))
        git(ROOT,'read-tree',candidate,env=env)
        git(ROOT,'update-index','--add','--cacheinfo','100644',blob,'tools/check_approvals.json',env=env)
        tree=git(ROOT,'write-tree',env=env).decode().strip()
        approval=git(ROOT,'commit-tree',tree,'-p',candidate,'-m','approval(H2): request exact protected module sign-off').decode().strip()
        git(ROOT,'update-ref','refs/heads/'+BRANCH,approval,'0'*40)
        assert git(ROOT,'diff','--name-only',candidate,approval).decode().splitlines()==['tools/check_approvals.json']
        assert git(ROOT,'show',approval+':tools/check_approvals.json')==data
        git(clone,'fetch','--quiet','--no-tags',str(ROOT),'refs/heads/'+BRANCH+':refs/heads/'+BRANCH)
        reference={'approval_commit':approval,'manifest_sha256':manifest_hash,'decision_id':DECISION}
        trust['approvals'].append(reference);install()
        code,found=guard('with-H2-approval',candidate);assert code==0 and found==[]
        code,found=guard('approval-branch-is-not-execution-target',approval)
        assert code==1 and found==[{'path':'tools/check_approvals.json','line':1,'rule':'PROTECTED_CHANGE'}]
        trust['revoked'].append(DECISION);install()
        code,found=guard('H2-revoked-H1-preserved',candidate);assert code==1 and found==expected
        evidence={'candidate_sha':candidate,'base_sha':base,'approval_commit':approval,'approval_branch':BRANCH,
            'manifest_path':'tools/check_approvals.json','manifest_sha256':manifest_hash,'manifest_blob':blob,
            'paths':entries,'human_reference':reference,'git_common_dir':str(common),'synthetic_common_dir':str(synthetic),
            'synthetic_has_independent_objects':True,'real_trust_store_accessed':False,'cases':cases}
    assert git(ROOT,'rev-parse','HEAD').decode().strip()==candidate
    assert git(ROOT,'symbolic-ref','HEAD').decode().strip()==control_branch
    assert not git(ROOT,'ls-tree','HEAD','--','tools/check_approvals.json')
    (OUT/'H2-signoff-prep-manifest.json').write_bytes(data)
    (OUT/'H2-signoff-prep-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
    (OUT/'H2-signoff-prep-synthetic.log').write_text('\n'.join(logs)+'\nSynthetic clone and its trust context removed. Real trust store never opened, created or written.\n')
    print(json.dumps({'approval_commit':approval,'branch':BRANCH,'manifest_sha256':manifest_hash,
        'synthetic_exits':[case['exit_code'] for case in cases],'candidate':candidate}))


if __name__=='__main__':main()
