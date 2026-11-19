"""External run outputs and sticky lifecycle ownership through child completion."""

from contextlib import contextmanager
import os
import fcntl
from pathlib import Path
import re
import subprocess
import time

from . import database
from .model import Refused, credential_token, git, write_json, path_boundary, path_refusal, probe_path
from .runtime import managed_environment, reader_environment


def group_active(group):
    """Observe group members, including descendants whose leader has exited."""
    try:
        result=subprocess.run(['ps','-axo','pgid=,stat='],capture_output=True,check=True)
        return any(int(parts[0])==group and not parts[1].startswith(b'Z') for line in result.stdout.splitlines() if len(parts:=line.split())>=2)
    except (OSError,subprocess.CalledProcessError,ValueError):
        raise Refused(1,'recovery_required') from None



@contextmanager
def starting_pool(pool,config,role,env,params,ownership,state,run_id):
    """Leave ownership on wrapper death even before the database helper reports ready."""
    write_json(ownership,{'schema_version':1,'role':role,'generation':state['generation'],
        'run_id':run_id,'process_groups':[],'status':'database_starting'})
    entered=False
    try:
        with pool(config,role,env,params,run_id) as handle:
            entered=True
            yield handle
    except (Refused,OSError) as error:
        if not entered:
            if isinstance(error,Refused):ownership.unlink(missing_ok=True)
            raise
        if isinstance(error,OSError):error=path_refusal(error)
        if error.receipt is None:error.receipt=getattr(handle,'lock_probe',None)
        raise error from None



@contextmanager
def stable_source(admission,ownership):
    """Keep run ownership observable while sharing its stable source inspection lock."""
    with ownership.open('rb') as owner:
        fcntl.flock(owner,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fcntl.flock(admission,fcntl.LOCK_SH|fcntl.LOCK_NB)
        yield


@path_boundary
def run(layout,role,command,run_id,*,inherited=None,pool=database.lease,launch=subprocess.Popen):
    if not isinstance(run_id,str) or re.fullmatch('[A-Za-z0-9_-]{1,64}',run_id) is None or not command:
        raise Refused(2,'invalid_input')
    if any(not isinstance(a,str) or '\0' in a or credential_token(a) for a in command):
        raise Refused(2,'invalid_input')
    initial=layout.state(role)
    if initial is None:raise Refused(1,'absent')
    planned=Path(initial['paths']['outputs'])/'runs'/run_id
    for path in (planned,*(planned/name for name in ('stdout.log','result.json','events.jsonl','bytecode','uv-cache','pytest-cache','ruff-cache'))):probe_path(path)
    config=layout.config
    ownership=config.root/'leases'/(role+'.active.json')
    child=None;released=False
    with layout.admission(role) as admission:
        state=layout.state(role)
        if not state:raise Refused(1,'absent')
        layout.validate(role,state)
        source_sha=git(Path(state['paths']['source']),'rev-parse','HEAD').decode().strip()
        output=Path(state['paths']['outputs'])/'runs'/run_id
        if output.exists():raise Refused(1,'run_id_used')
        env,params=database.environment(config,role,dict(os.environ if inherited is None else inherited))
        env=managed_environment(env,state['paths']['environment'])
        redirected=reader_environment(state,output)
        for key in ('UV_PROJECT_ENVIRONMENT','UV_CACHE_DIR','UV_NO_CONFIG','PYTHONPYCACHEPREFIX','RUFF_CACHE_DIR','PYTEST_ADDOPTS'):
            env[key]=redirected[key]
        with starting_pool(pool,config,role,env,params,ownership,state,run_id) as handle:
            missing=[];candidate=output
            try:
                while not candidate.exists():missing.append(candidate);candidate=candidate.parent
                output.mkdir(parents=True)
            except OSError as error:
                ownership.unlink(missing_ok=True);handle.release_safe=True
                for path in missing:
                    if path.exists():path.rmdir()
                raise path_refusal(error) from None
            owner={'schema_version':1,'role':role,'generation':state['generation'],'run_id':run_id,
                'process_groups':[handle.pid],'status':'starting'}
            write_json(ownership,owner)
            try:
                with (output/'stdout.log').open('xb') as log:
                    try:
                        child=launch(command,cwd=state['paths']['source'],env=env,stdout=log,
                            stderr=subprocess.STDOUT,start_new_session=True,stdin=subprocess.DEVNULL)
                    except OSError:
                        ownership.unlink();released=True
                        result={'schema_version':1,'origin':'launch_failure','status':'launch_failure','code':1,
                            'lock_probe':getattr(handle,'lock_probe',None)}
                        write_json(output/'result.json',result)
                        return result
                    owner.update(process_groups=[handle.pid,child.pid],status='active')
                    write_json(ownership,owner)
                    with stable_source(admission,ownership):
                        # Source inspection becomes shareable only after sticky run ownership is locked.
                        started=time.time()
                        while child.poll() is None:
                            if handle.poll() is not None:raise Refused(1,'database_lease_lost')
                            time.sleep(.02)
                        code=child.wait()
                        while group_active(child.pid):
                            if handle.poll() is not None:raise Refused(1,'database_lease_lost')
                            time.sleep(.02)
                        if role!='implementor':layout.validate(role,state)
                        result={'schema_version':1,'role':role,'generation':state['generation'],'run_id':run_id,
                            'origin':'signal' if code<0 else 'child','status':'signal' if code<0 else 'child','code':128-code if code<0 else code,
                            'signal':-code if code<0 else None,'child_id':child.pid,'started_at':started,
                            'ended_at':time.time(),'source_sha':source_sha,'profile':state['profile']['signature'],
                            'database_label':config.roles[role]['label'],'output':str(output),
                            'lock_probe':getattr(handle,'lock_probe',None)}
                        write_json(output/'result.json',result)
                        ownership.unlink();released=True
                        return result
            finally:
                handle.release_safe=released
                if not released and ownership.exists():
                    owner['status']='recovery_required'
                    write_json(ownership,owner)
