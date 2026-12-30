"""Bounded non-secret layout inputs and filesystem containment."""

from dataclasses import dataclass
from functools import wraps
import json
import math
import errno
import os
from pathlib import Path
import re
import subprocess
import stat
import unicodedata

ROLES = ('implementor', 'review', 'validator')
TERMINALS = ('orchestrator', 'implementor', 'answerer', 'validator', 'review_lead')
LIMIT = 65536
HARNESS_CONFIG = Path(__file__).resolve().parents[2]/'config.json'
DEPTH = 16


class Refused(Exception):
    """Carry a fixed class, never rejected values or external exception strings."""

    def __init__(self, code=1, kind='unavailable', *, path=None, document=None, receipt=None):
        self.code, self.kind, self.path, self.document = code, kind, path, document
        self.receipt = receipt
        super().__init__(kind)


def path_refusal(error, code=1, kind='unavailable'):
    """Preserve the host path-limit class at existing sanitized boundaries."""
    return Refused(1,'unsupported_path') if error.errno==errno.ENAMETOOLONG else Refused(code,kind)


def path_boundary(function):
    """Translate path errors at the existing sanitized operation boundary."""
    @wraps(function)
    def call(*args,**kwargs):
        try:return function(*args,**kwargs)
        except OSError as error:raise path_refusal(error) from None
    return call


def probe_path(path):
    """Check a planned internal path without creating it or opening its contents."""
    try:Path(path).lstat()
    except FileNotFoundError:pass
    except OSError as error:raise path_refusal(error) from None


def git(repo, *args, data=None):
    try:
        return subprocess.run(['git', '-C', str(repo), *args], input=data,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout
    except OSError as error:raise path_refusal(error) from None
    except subprocess.CalledProcessError:
        raise Refused() from None


def read_json(path):
    """Read only an explicit non-symlink metadata file within a byte/depth cap."""
    def pairs(values):
        result = {}
        for k, v in values:
            if k in result:
                raise Refused(2, 'invalid_input')
            result[k] = v
        return result
    def integer(raw):
        if len(raw.lstrip('-'))>4300:
            raise Refused(2,'invalid_input')
        return int(raw)
    def constant(_):
        raise Refused(2, 'invalid_input')
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            import stat
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise Refused(2, 'invalid_input')
            data = stream.read(LIMIT + 1)
        if len(data) > LIMIT or data.startswith(b'\xef\xbb\xbf'):
            raise Refused(2, 'invalid_input')
        value = json.loads(data.decode('utf-8'), object_pairs_hook=pairs, parse_constant=constant, parse_int=integer)
        pending = [(value, 0)]
        while pending:
            item, depth = pending.pop()
            if isinstance(item,str):item.encode('utf-8')
            if isinstance(item,float) and not math.isfinite(item):
                raise Refused(2,'invalid_input')
            if isinstance(item, (dict, list)):
                depth += 1
                if depth > DEPTH:
                    raise Refused(2, 'invalid_input')
                if isinstance(item,dict):pending.extend((x,depth) for x in item.keys())
                pending.extend((x, depth) for x in (item.values() if isinstance(item, dict) else item))
        return value
    except FileNotFoundError:
        raise Refused() from None
    except OSError as error:raise path_refusal(error,2,'invalid_input') from None
    except (ValueError, UnicodeError, RecursionError, OverflowError):
        raise Refused(2, 'invalid_input') from None


def shape(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= value.keys() or value.keys() - set(required) - set(optional):
        raise Refused(2, 'invalid_input')


def credential_token(value):
    """Recognize finite PostgreSQL URI/password forms without matching test ID contents."""
    if re.search(r'(?i)(?<![A-Za-z0-9_+.-])postgres(?:ql)?(?:\+(?:psycopg2?|asyncpg))?://',value):return True
    value=unicodedata.normalize('NFC',value)
    value=re.sub(r'\[[^\[\]]*\]','',value)
    assignments=re.finditer(r'(?<![A-Za-z0-9_\[\]-])-{0,2}([A-Za-z_][A-Za-z0-9_-]*)\s*=',value)
    if any(match[1].casefold().endswith('password') for match in assignments):return True
    for part in value.split('/'):
        option=re.fullmatch(r'--([A-Za-z_][A-Za-z0-9_-]*)',part)
        if option and option[1].casefold()!='no-password' and option[1].casefold().endswith('password'):return True
    return False


def absolute(value):
    if isinstance(value,str):
        try:value.encode('utf-8')
        except UnicodeError:raise Refused(2,'invalid_input') from None
    if not isinstance(value, str) or not value or credential_token(value) or not Path(value).is_absolute() or '..' in Path(value).parts or any(ord(c) < 32 for c in value):
        raise Refused(2, 'invalid_input')
    path = Path(value)
    try:
        for candidate in (path,*path.parents):
            try:metadata=candidate.lstat()
            except FileNotFoundError:continue
            if stat.S_ISLNK(metadata.st_mode):
                raise Refused(2,'invalid_input')
    except OSError as error:
        if error.errno==errno.ENAMETOOLONG:raise Refused(1,'unsupported_path') from None
        raise Refused(2,'invalid_input') from None
    except RuntimeError:
        raise Refused(2,'invalid_input') from None
    return path


def within(child, parent):
    """Compare lexical missing suffixes and actual existing ancestor identities."""
    if child==parent or child.is_relative_to(parent):return True
    try:identity=parent.stat()
    except FileNotFoundError:return False
    for ancestor in (child,*child.parents):
        try:current=ancestor.stat()
        except FileNotFoundError:continue
        if (current.st_dev,current.st_ino)==(identity.st_dev,identity.st_ino):return True
    return False


def overlap(a, b):
    return within(a,b) or within(b,a)


def revision(repo, value):
    if not isinstance(value, str) or re.fullmatch('[0-9a-f]{40}', value) is None:
        raise Refused(2, 'invalid_input')
    try:
        kind = git(repo, 'cat-file', '-t', value).strip()
    except Refused:
        raise Refused() from None
    if kind != b'commit':
        raise Refused(2, 'invalid_input')
    return value


def worktrees(repo):
    return [Path(os.fsdecode(part[9:])) for part in git(repo, 'worktree', 'list', '--porcelain', '-z').split(b'\0') if part.startswith(b'worktree ')]


@path_boundary
def write_json(path, value):
    """Publish external non-secret metadata with an atomic rename."""
    import uuid
    data = (json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':')) + '\n').encode()
    if len(data) > LIMIT:
        raise Refused(2, 'invalid_input')
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex)
    try:
        with temporary.open('xb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def writer_branch():
    """Return the branch of the writer from harness/config.json; refuse a value that is not a plain branch name."""
    settings = read_json(HARNESS_CONFIG)
    name = settings.get('writer_branch') if isinstance(settings, dict) else None
    if (not isinstance(name, str) or re.fullmatch('[A-Za-z0-9][A-Za-z0-9._/-]*', name) is None
            or subprocess.run(['git', 'check-ref-format', 'refs/heads/'+name], capture_output=True).returncode):
        raise Refused(2, 'invalid_input')
    return name


@dataclass(frozen=True)
class Config:
    root: Path
    repo: Path
    holdout: Path
    roles: dict
    inputs: dict
    terminals: dict
    writer_branch: str

    @classmethod
    @path_boundary
    def load(cls, root):
        root = absolute(str(root))
        value = read_json(root / 'layout.json')
        shape(value, ('schema_version', 'repo', 'holdout', 'roles_file', 'roles', 'inputs'))
        if type(value['schema_version']) is not int or value['schema_version'] != 1:
            raise Refused(2, 'invalid_input')
        repo, holdout = absolute(value['repo']), absolute(value['holdout'])
        registered = worktrees(repo)
        if not registered or any(within(root,w) or (within(w,root) and not within(w,root/'sources')) for w in registered):
            raise Refused(2, 'invalid_input')
        for name in ('state','leases','sources','outputs','environments'):
            absolute(str(root/name))
        for role in ROLES:
            for name in ('sources','outputs','environments'):
                absolute(str(root/name/role))
            absolute(str(root/'leases'/(role+'.lock')))
            absolute(str(root/'leases'/(role+'.active.json')))
        if overlap(holdout, root) or any(overlap(holdout, w) for w in registered):
            raise Refused(2, 'invalid_input')
        shape(value['roles'], ROLES)
        names = []
        for role in ROLES:
            entry = value['roles'][role]
            shape(entry, ('credential_env', 'label'))
            name, label = entry['credential_env'], entry['label']
            if not isinstance(name, str) or re.fullmatch('[A-Za-z_][A-Za-z0-9_]*', name) is None or name == 'SMI_TEST_DATABASE_URL':
                raise Refused(2, 'invalid_input')
            if not isinstance(label, str) or re.fullmatch('[A-Za-z0-9_-]{1,64}', label) is None:
                raise Refused(2, 'invalid_input')
            names.append(name)
        if len(set(names)) != len(names):
            raise Refused(2, 'invalid_input')
        shape(value['inputs'], ('review', 'validator'))
        for entry in value['inputs'].values():
            shape(entry, ('required', 'optional', 'external'))
            for key in ('required', 'optional'):
                if not isinstance(entry[key], list) or any(not isinstance(p, str) or not p or credential_token(p) or p.startswith('/') or '..' in p.split('/') or any(ord(c)<32 for c in p) or Path(p).as_posix()!=p or p=='.' for p in entry[key]):
                    raise Refused(2, 'invalid_input')
            if not isinstance(entry['external'], list):
                raise Refused(2, 'invalid_input')
            for item in entry['external']:
                external = absolute(item)
                from tools.repository import secret_path
                if any(secret_path(p) for p in external.parts):
                    raise Refused(2,'invalid_input')
                if overlap(external,holdout) or any(within(external,w) for w in registered):
                    raise Refused(2, 'invalid_input')
        from .projection import excluded
        for role,entry in value['inputs'].items():
            if any(excluded(p,role) for p in entry['required']+entry['optional']):
                raise Refused(2,'excluded_selection')
        role_file=absolute(value['roles_file'])
        if role_file != repo/'harness/state/roles.json':
            raise Refused(2,'invalid_input')
        terminals = read_json(role_file)
        shape(terminals, ('transport', '_note', *TERMINALS))
        if terminals['transport'] != 'herdr' or not isinstance(terminals['_note'], str):
            raise Refused(2, 'invalid_input')
        for terminal in TERMINALS:
            entry = terminals[terminal]
            shape(entry, ('handle', 'where', 'agent'))
            if any(not isinstance(v, str) or not v for v in entry.values()):
                raise Refused(2, 'invalid_input')
        return cls(root, repo, holdout, value['roles'], value['inputs'], terminals, writer_branch())
