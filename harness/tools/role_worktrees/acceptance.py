"""Explicit provisioned acceptance; never collected as a default pytest suite."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import time
import uuid

from tools.repository import Invalid
from tools.stage_evidence import load_frames, outcomes, file_hash
from .database import receipt_matches
from .execution import run
from .layout import Layout
from .model import Config, Refused, read_json, revision, write_json, path_boundary, path_refusal


def role_pytest(args,interpreters):
    """Match `<environment>/bin/<python name> -m pytest` for this role's own environment only.

    uv and check.py launch the environment interpreter as python, python3 or python3.X; the
    name must be an entry of that bin directory (its link target is deliberately not followed,
    since it points at the shared base interpreter).
    """
    match=re.fullmatch(re.escape(str(interpreters))+r'/(python(?:3(?:\.[0-9]+)?)?) -m pytest(?: .*)?',args,re.S)
    return match is not None and os.path.lexists(interpreters/match.group(1))


def python_witness(layout,run_id):
    """Observe two actual managed pytest processes while both Python frames are open."""
    groups={}
    for role in ('review','validator'):
        active=layout.config.root/'leases'/(role+'.active.json')
        if not active.exists():return None
        owner=read_json(active)
        if owner.get('run_id')!=run_id or len(owner.get('process_groups',[]))!=2:return None
        state=layout.state(role);output=Path(state['paths']['outputs'])/'runs'/run_id
        events=output/'events.jsonl'
        if not events.exists():return None
        frames=load_frames(events)
        if not any(f.get('kind')=='start' and f.get('stage')=='python' for f in frames):return None
        if any(f.get('kind')=='end' and f.get('stage')=='python' for f in frames):return None
        groups[role]=(owner['process_groups'][1],Path(state['paths']['environment'])/'bin')
    raw=subprocess.run(['ps','-axo','pid=,pgid='],capture_output=True,check=True).stdout
    witness={}
    for role,(group,interpreters) in groups.items():
        pids=[line.split()[0].decode() for line in raw.splitlines() if len(line.split())==2 and int(line.split()[1])==group]
        for pid in pids:
            process=subprocess.run(['ps','-p',pid,'-o','args='],capture_output=True)
            if role_pytest(process.stdout.decode(errors='replace').strip(),interpreters):
                witness[role]=int(pid);break
    if len(witness)!=2:return None
    # Re-observe both live group memberships together after resolving executable identity.
    raw=subprocess.run(['ps','-axo','pid=,pgid=,stat='],capture_output=True,check=True).stdout
    live={(int(p[0]),int(p[1])) for line in raw.splitlines() if len(p:=line.split())>=3 and not p[2].startswith(b'Z')}
    if any((witness[role],groups[role][0]) not in live for role in groups):return None
    for role in groups:
        state=layout.state(role)
        frames=load_frames(Path(state['paths']['outputs'])/'runs'/run_id/'events.jsonl')
        if any(f.get('kind')=='end' and f.get('stage')=='python' for f in frames):return None
    return {'observed_at':time.time(),'pytest_children':witness}


@path_boundary
def accept(layout,base,sha,*,runner=run,witness=python_witness):
    base=revision(layout.config.repo,base);sha=revision(layout.config.repo,sha)
    for role in ('review','validator'):
        if layout.status(role).get('sha')!=sha:raise Refused(1,'acceptance_not_ready')
    run_id='accept-'+uuid.uuid4().hex
    jobs={};observation=None;results={}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for role in ('review','validator'):
            state=layout.state(role);output=Path(state['paths']['outputs'])/'runs'/run_id
            command=['uv','run','--locked','python','tools/check.py','--base',base,'--events-file',str(output/'events.jsonl')]
            jobs[role]=pool.submit(runner,layout,role,command,run_id)
        while not all(job.done() for job in jobs.values()):
            if observation is None:
                try:observation=witness(layout,run_id)
                except (OSError,ValueError,Invalid):pass
            time.sleep(.05)
        for role,job in jobs.items():
            try:results[role]=job.result()
            except Refused as error:results[role]={'origin':'tool','code':error.code,'status':error.kind,'lock_probe':error.receipt}
    complete=observation is not None
    evidence={'schema_version':1,'candidate_sha':sha,'base_sha':base,'run_id':run_id,'overlap_witness':observation,'runs':results}
    for role,result in results.items():
        complete=bool(complete and receipt_matches(result.get('lock_probe'),layout.config,role,run_id))
        state=layout.state(role);directory=Path(state['paths']['outputs'])/'runs'/run_id
        try:
            frames=load_frames(directory/'events.jsonl')
            counts,stages,valid=outcomes(directory/'stdout.log',frames,result['code'])
            complete=bool(complete and valid and result['code']==0 and layout.status(role)['sha']==sha
                and counts['python']['passed']>0 and counts['node']['pass']>0
                and all(f.get('exit_code')==0 for f in frames if f.get('kind')=='end'))
            result.update(counts=counts,stages=stages,log_sha256=file_hash(directory/'stdout.log'),
                frames_sha256=file_hash(directory/'events.jsonl'),frames=frames)
        except (OSError,ValueError,Refused,Invalid):complete=False
    evidence['complete']=complete
    destination=layout.config.root/'state'/(run_id+'.json')
    write_json(destination,evidence)
    return {'code':0 if complete else 1,'evidence':str(destination),'complete':complete}


def main(argv=None):
    from .cli import Parser
    parser=Parser(allow_abbrev=False)
    parser.add_argument('--layout',required=True);parser.add_argument('--base',required=True);parser.add_argument('--sha',required=True)
    args=parser.parse_args(argv)
    try:
        result=accept(Layout(Config.load(Path(args.layout))),args.base,args.sha)
        print(json.dumps(result,sort_keys=True));return result['code']
    except (Refused,OSError,ValueError) as error:
        if isinstance(error,OSError):error=path_refusal(error)
        code=error.code if isinstance(error,Refused) else 1
        result={'code':code,'status':'acceptance_incomplete','reason':error.kind if isinstance(error,Refused) else 'unavailable'}
        if isinstance(error,Refused) and error.path is not None:result['path']=error.path
        if isinstance(error,Refused) and error.document is not None:result['document']=error.document
        print(json.dumps(result));return code
