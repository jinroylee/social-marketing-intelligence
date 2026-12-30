"""Managed generation lifecycle with external admission and sticky run ownership."""

from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import uuid

from .model import Config, ROLES, Refused, absolute, git, read_json, revision, shape, write_json, worktrees, path_boundary, probe_path
from .permissions import dependency_signature, enforce, modes, verify
from .projection import materialize, project, signature
from .runtime import Runtime


class Layout:
    def __init__(self, config: Config, *, runtime=None):
        self.config = config
        self.runtime = runtime or Runtime()

    def record_path(self, role):
        if role not in ROLES:
            raise Refused(2,'invalid_input')
        return self.config.root/'state'/(role+'.json')

    @path_boundary
    def state(self, role):
        path = self.record_path(role)
        if not path.exists():
            return None
        state = read_json(path)
        shape(state, ('schema_version','role','generation','sha','paths','profile','credential_env'))
        if type(state['schema_version']) is not int or state['schema_version']!=1 or state['role']!=role or (not isinstance(state['generation'],str) or not re.fullmatch('[0-9a-f]{32}',state['generation'])):
            raise Refused(2,'invalid_input')
        revision(self.config.repo,state['sha'])
        shape(state['paths'],('source','generation','environment','outputs'))
        generation = self.config.root/'sources'/role/state['generation']
        for value in state['paths'].values():
            absolute(value)
        if state['paths'] != {'source':str(generation/'tree'),'generation':str(generation),
            'environment':str(self.config.root/'environments'/role/state['generation']),'outputs':str(self.config.root/'outputs'/role/state['generation'])}:
            raise Refused(2,'invalid_input')
        shape(state['profile'],('version','signature','config','uid','dependencies'))
        if type(state['profile']['version']) is not int or state['profile']['version']!=1:
            raise Refused(2,'invalid_input')
        if type(state['profile']['uid']) is not int or state['profile']['uid']<0 or any(not isinstance(state['profile'][key],str) or re.fullmatch('[0-9a-f]{64}',state['profile'][key]) is None for key in ('signature','config','dependencies')):
            raise Refused(2,'invalid_input')
        if not isinstance(state['credential_env'],str):
            raise Refused(2,'invalid_input')
        if state['credential_env']!=self.config.roles[role]['credential_env']:
            raise Refused(1,'drift')
        return state

    def config_signature(self,role):
        value={'role':role,'inputs':self.config.inputs.get(role), 'binding':self.config.roles[role]}
        return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()

    @path_boundary
    def validate(self, role, state):
        source=Path(state['paths']['source'])
        if state['profile']['config']!=self.config_signature(role) or source not in worktrees(self.config.repo):
            raise Refused(1,'drift')
        if role=='implementor':
            if git(source,'symbolic-ref','HEAD').strip()!=b'refs/heads/'+self.config.writer_branch.encode():
                raise Refused(1,'drift')
            project(self.config,role,git(source,'rev-parse','HEAD').decode().strip(),source=source)
            return
        tree,visible=project(self.config,role,state['sha'])
        if signature(tree,visible)!=state['profile']['signature']:
            raise Refused(1,'drift')
        verify(self.config,state,tree,visible)
        if dependency_signature(source.parent)!=state['profile']['dependencies']:
            raise Refused(1,'dependency_drift')

    def initialize(self):
        # The validated root contains only tool-owned directories. Source parents stay sealed.
        for name in ('state','leases','sources','outputs','environments'):
            (self.config.root/name).mkdir(exist_ok=True)
        for role in ROLES:
            (self.config.root/'sources'/role).mkdir(exist_ok=True)
            (self.config.root/'sources'/role).chmod(0o555)
            (self.config.root/'outputs'/role).mkdir(exist_ok=True)
            (self.config.root/'environments'/role).mkdir(exist_ok=True)
        (self.config.root/'sources').chmod(0o555)
        self.config.root.chmod(0o555)

    @contextmanager
    def admission(self,role):
        self.state(role)
        if not (self.config.root/'leases').exists():
            self.initialize()
        with (self.config.root/'leases'/(role+'.lock')).open('a+b') as stream:
            try:fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise Refused(1,'busy') from None
            if (self.config.root/'leases'/(role+'.active.json')).exists():
                raise Refused(1,'active_or_stale')
            yield stream

    @path_boundary
    def status(self,role):
        self.record_path(role)
        lock=self.config.root/'leases'/(role+'.lock')
        try:descriptor=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        except FileNotFoundError:
            if self.state(role) is not None:raise Refused(1,'recovery_required')
            return self._status(role)
        with os.fdopen(descriptor,'rb') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):raise Refused(1,'recovery_required')
            try:fcntl.flock(stream,fcntl.LOCK_SH|fcntl.LOCK_NB)
            except BlockingIOError:raise Refused(1,'busy') from None
            active=self.config.root/'leases'/(role+'.active.json')
            try:owner=os.open(active,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            except FileNotFoundError:owner=None
            if owner is not None:
                with os.fdopen(owner,'rb') as handle:
                    if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):raise Refused(1,'active_or_stale')
                    try:fcntl.flock(handle,fcntl.LOCK_SH|fcntl.LOCK_NB)
                    except BlockingIOError:pass
                    else:raise Refused(1,'active_or_stale')
            return self._status(role)

    def _status(self,role):
        state=self.state(role)
        if state is None:return {'schema_version':1,'role':role,'present':False}
        self.validate(role,state)
        return {'schema_version':1,'role':role,'present':True,'ready':True,'database':'not_checked',
            'sha':git(Path(state['paths']['source']),'rev-parse','HEAD').decode().strip(),
            'read_only':role!='implementor','paths':state['paths'],'generation':state['generation'],
            'label':self.config.roles[role]['label'],'credential_env':state['credential_env'],
            'profile':state['profile'],'inputs':self.config.inputs.get(role,{'required':[],'optional':[],'external':[]}),
            'lease':str(self.config.root/'leases'/(role+'.active.json')), 'terminal':self.config.terminals['review_lead' if role=='review' else role]}

    def writer_clean(self,source):
        if git(source,'status','--porcelain','--untracked-files=all') or git(source,'ls-files','--others','--ignored','--exclude-standard','-z'):
            raise Refused(1,'dirty_writer')
        for name in ('MERGE_HEAD','CHERRY_PICK_HEAD','rebase-merge','rebase-apply'):
            target=Path(os.fsdecode(git(source,'rev-parse','--path-format=absolute','--git-path',name).strip()))
            if target.exists():raise Refused(1,'dirty_writer')

    @path_boundary
    def create(self,role,sha):
        sha=revision(self.config.repo,sha)
        if self.state(role) is None:self._generation_source(role,'0'*32)
        with self.admission(role):
            old=self.state(role)
            if old:
                self.validate(role,old)
                if git(Path(old['paths']['source']),'rev-parse','HEAD').decode().strip()!=sha:
                    raise Refused(1,'already_managed')
                return self._status(role)
            return self._prepare(role,sha)

    def _generation_source(self,role,generation):
        base=self.config.root/'sources'/role/generation;source=base/'tree'
        for path in (base,source,source/'.git',self.config.root/'environments'/role/generation,
                self.config.root/'outputs'/role/generation):probe_path(path)
        return source

    def _preparation_paths(self,role,sha,generation):
        source=self._generation_source(role,generation)
        tree,visible=project(self.config,role,sha,source=source)
        for path in visible:probe_path(source/path)
        return tree,visible

    def _prepare(self,role,sha):
        generation=uuid.uuid4().hex
        parent=self.config.root/'sources'/role
        base=parent/generation;source=base/'tree';environment=self.config.root/'environments'/role/generation
        tree,visible=self._preparation_paths(role,sha,generation)
        if role=='implementor':
            branch='refs/heads/'+self.config.writer_branch
            if git(self.config.repo,'rev-parse','--verify',branch).decode().strip()!=sha:
                raise Refused(1,'branch_mismatch')
            if any(git(w,'symbolic-ref','-q','HEAD').strip()==branch.encode() for w in worktrees(self.config.repo) if subprocess.run(['git','-C',str(w),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==0):
                raise Refused(1,'branch_busy')
        materialized=False;created=False
        try:
            parent.chmod(0o755)
            base.mkdir();created=True
            materialize(self.config,source,sha,role,tree,visible)
            materialized=True
            settle=self.runtime.prepare(source,base,environment)
            if role!='implementor':
                enforce(source)
                modes(base,False)
            # Dependency freshness is recorded against the final source permissions.
            if settle is not None:settle()
            parent.chmod(0o555)
            state={'schema_version':1,'role':role,'generation':generation,'sha':sha,
                'paths':{'source':str(source),'generation':str(base),'environment':str(environment),
                    'outputs':str(self.config.root/'outputs'/role/generation)},
                'profile':{'version':1,'signature':signature(tree,visible),'config':self.config_signature(role),'uid':os.geteuid(),'dependencies':dependency_signature(base)},
                'credential_env':self.config.roles[role]['credential_env']}
            self.validate(role,state)
            write_json(self.record_path(role),state)
            return self._status(role)
        except (Refused,OSError,UnicodeError) as error:
            if created and source in worktrees(self.config.repo):
                base.chmod(0o755);modes(source,True)
                # Only this unexposed, owned generation is cleaned up on failed preparation.
                for entry in source.iterdir():
                    if entry.name.startswith('.h2-write-probe-'):
                        raise Refused(1,'recovery_required')
                # A partial checkout belongs only to this unpublished generation.
                force=() if materialized else ('--force',)
                try:git(self.config.repo,'worktree','remove',*force,str(source))
                except Refused:raise Refused(1,'recovery_required') from None
            if isinstance(error,UnicodeError):raise Refused(1,'unsupported_git_encoding') from None
            raise
        finally:
            parent.chmod(0o555)

    @path_boundary
    def refresh(self,role,sha):
        sha=revision(self.config.repo,sha)
        if self.state(role) is None:raise Refused(1,'absent')
        with self.admission(role):
            old=self.state(role)
            if not old:raise Refused(1,'absent')
            self.validate(role,old)
            source=Path(old['paths']['source'])
            if role=='implementor':
                project(self.config,role,sha,source=source)
                self.writer_clean(source)
                git(source,'merge-base','--is-ancestor','HEAD',sha)
                git(source,'merge','--ff-only',sha)
                old['sha']=sha
                write_json(self.record_path(role),old)
                return self._status(role)
            result=self._prepare(role,sha)
            self._remove_source(old)
            return result

    def _remove_source(self,state):
        source=Path(state['paths']['source']);base=source.parent
        if source not in worktrees(self.config.repo):raise Refused(1,'unmanaged')
        base.chmod(0o755);modes(source,True)
        git(self.config.repo,'worktree','remove',str(source))
        base.chmod(0o555)

    @path_boundary
    def remove(self,role):
        if self.state(role) is None:return {'schema_version':1,'role':role,'present':False}
        with self.admission(role):
            state=self.state(role)
            if not state:return {'schema_version':1,'role':role,'present':False}
            self.validate(role,state)
            if role=='implementor':self.writer_clean(Path(state['paths']['source']))
            self._remove_source(state)
            self.record_path(role).unlink()
            return {'schema_version':1,'role':role,'present':False}
