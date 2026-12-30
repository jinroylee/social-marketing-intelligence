"""Exact Git-path projection with fixed exclusions and no shared configuration."""

import errno
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import stat
import unicodedata
from urllib.parse import unquote

from harness.tools.h1.git_inputs import monitored
from tools.repository import secret_path
from .model import Refused, git, path_boundary

PILOT = '.scratch/pilot-roadmap/'
PRIVATE = ('implementor', 'answers', 'dispatch', 'issues', 'orchestration-state.md',
    'harness/ledger.jsonl', 'holdout', 'harness/holdout', 'reviews/interrupted')
PUBLIC = ('contracts', 'harness/tickets', 'harness/templates', 'harness/lenses', 'harness/replay',
    'harness/REVIEW.md', 'harness/harness-v2.md', 'harness/edge-case-catalog.md', 'harness/roles.json')
LESSONS = {'validator': ('validator.jsonl',), 'review': ('review_lead.jsonl', 'gate-examiner.jsonl',
    'hunter-L1.jsonl', 'hunter-L2.jsonl', 'hunter-L3.jsonl', 'hunter-L4.jsonl', 'voter.jsonl')}
VOTE_TOKENS = {'vote','votes','voter','voters'}


def folded(path):
    return '/'.join(unicodedata.normalize('NFC', unicodedata.normalize('NFC', p).casefold()) for p in path.split('/'))


def under(path, prefix):
    return path == prefix or path.startswith(prefix + '/')


def excluded(path, role):
    norm = folded(path)
    if role == 'implementor':
        return any(under(norm, PILOT + p) for p in ('holdout', 'harness/holdout'))
    if any(secret_path(part) for part in norm.split('/')):
        return True
    if any(under(norm, PILOT + p) for p in PRIVATE):
        return True
    if norm.startswith(PILOT+'reviews/') and any(token in VOTE_TOKENS for part in norm[len(PILOT+'reviews/'):].split('/') for token in re.split('[-_.]',part)):
        return True
    if norm.startswith(PILOT + 'harness/playbook/'):
        return PurePosixPath(path).name not in LESSONS[role] or path != PILOT + 'harness/playbook/' + PurePosixPath(path).name
    return False


def snapshot(repo, sha):
    result, collisions, components = {}, set(), {}
    for entry in git(repo, 'ls-tree', '-rz', '--full-tree', sha).split(b'\0'):
        if not entry:
            continue
        fields, raw = entry.split(b'\t', 1)
        mode, kind, oid = fields.decode().split()
        try:path=raw.decode('utf-8')
        except UnicodeError:raise Refused(1,'unsupported_git_path') from None
        key = folded(path)
        if key in collisions or kind != 'blob' or mode not in {'100644', '100755', '120000'}:
            raise Refused(2, 'invalid_input')
        collisions.add(key)
        parts=path.split('/')
        for count in range(1,len(parts)+1):
            prefix='/'.join(parts[:count]);norm=folded(prefix)
            if norm in components and components[norm]!=prefix:
                raise Refused(2,'invalid_input')
            components[norm]=prefix
        result[path] = (mode, oid)
    return result


def blob(repo, item):
    return git(repo, 'cat-file', 'blob', item[1])


OPAQUE_LINK_ERRNOS={errno.ENOENT,errno.ENOTDIR,errno.EACCES,errno.EPERM,errno.ELOOP,errno.ENAMETOOLONG}


def case_aliases(path):
    """Observe host case aliases using existing directory metadata only."""
    for ancestor in (Path(path),*Path(path).parents):
        other=Path(str(ancestor).swapcase())
        if other==ancestor:continue
        try:return ancestor.samefile(other)
        except OSError as error:
            if error.errno not in OPAQUE_LINK_ERRNOS:raise
            continue
    return False


def holdout_target(target, holdout):
    """Compare existing ancestor identities and the reserved, possibly absent suffix."""
    anchor=Path(holdout)
    while True:
        try:identity=anchor.stat();break
        except (FileNotFoundError,NotADirectoryError):anchor=anchor.parent
    reserved=Path(holdout).relative_to(anchor).parts
    fold=case_aliases(anchor)
    def normalized(parts):
        return tuple(unicodedata.normalize('NFC',p.casefold() if fold else p) for p in parts)
    for ancestor in (Path(target),*Path(target).parents):
        try:current=ancestor.stat()
        except OSError as error:
            if error.errno not in OPAQUE_LINK_ERRNOS:raise
            continue
        if (current.st_dev,current.st_ino)==(identity.st_dev,identity.st_ino):
            tail=Path(target).relative_to(ancestor).parts
            return len(tail)>=len(reserved) and normalized(tail[:len(reserved)])==normalized(reserved)
    return False


def writer_holdout_links(config, tree, source):
    """Resolve tracked links and host aliases without opening holdout contents."""
    root=PurePosixPath(source);targets={}
    aliases=case_aliases(config.root)
    keys={folded(p) if aliases else p:p for p in tree}
    for path,item in tree.items():
        if item[0]!='120000':continue
        pending=list((root/path).parts[1:]);prefix=PurePosixPath('/');seen=set();steps=0
        while pending:
            component=pending.pop(0)
            if component in {'','.'}:continue
            if component=='..':prefix=prefix.parent;continue
            candidate=prefix/component
            key=candidate.relative_to(root).as_posix() if candidate.is_relative_to(root) else None
            key=keys.get(folded(key) if aliases and key is not None else key)
            if key in tree and tree[key][0]=='120000':
                if key not in targets:targets[key]=os.fsdecode(blob(config.repo,tree[key]))
                raw=targets[key]
            elif not candidate.is_relative_to(root):
                try:
                    if not stat.S_ISLNK(Path(candidate).lstat().st_mode):prefix=candidate;continue
                    if holdout_target(candidate,config.holdout):raise Refused(1,'excluded_revision')
                    raw=os.readlink(candidate)
                except OSError as error:
                    if error.errno not in OPAQUE_LINK_ERRNOS:raise
                    prefix=candidate;continue
            else:prefix=candidate;continue
            state=(str(candidate),tuple(pending));steps+=1
            if state in seen or steps>max(64,2*len(tree)):break
            seen.add(state)
            if '\0' in raw:raise Refused(2,'unsafe_link')
            target=PurePosixPath(raw)
            if target.is_absolute():prefix=PurePosixPath('/');parts=target.parts[1:]
            else:parts=target.parts
            pending=list(parts)+pending
        else:
            if holdout_target(prefix,config.holdout):
                raise Refused(1,'excluded_revision')


@path_boundary
def project(config, role, sha, *, source=None):
    """Select paths using metadata before reading any included content."""
    tree = snapshot(config.repo, sha)
    if role == 'implementor':
        if any(excluded(p, role) for p in tree):
            raise Refused(1, 'excluded_revision')
        writer_holdout_links(config,tree,source or config.root/'sources/implementor/generation/tree')
        return tree, set(tree)
    profile = config.inputs[role]
    selected = set(profile['required']) | set(profile['optional'])
    if any(excluded(p, role) for p in selected):
        raise Refused(2, 'excluded_selection')
    if any(p not in tree for p in profile['required']):
        raise Refused(1, 'missing_input')
    if any(not p.is_file() or p.is_symlink() for p in map(Path, profile['external'])):
        raise Refused(1, 'missing_input')
    visible = set()
    for path in tree:
        forbidden = excluded(path, role)
        if monitored(path) and forbidden:
            raise Refused(1, 'monitored_exclusion',path=path)
        if forbidden:
            continue
        public = not folded(path).startswith(PILOT) or any(under(path, PILOT+p) for p in PUBLIC)
        lesson = path == PILOT+'harness/playbook/'+PurePosixPath(path).name and PurePosixPath(path).name in LESSONS[role]
        if public or lesson or path in selected or monitored(path):
            visible.add(path)
    # Durable docs require their exact pinned local targets, including scratch artifacts.
    for path in sorted(visible):
        if not (path.startswith('docs/') and path.endswith('.md') or path in {'README.md', 'GLOSSARY.md', 'AGENTS.md'}):
            continue
        try:text=blob(config.repo,tree[path]).decode('utf-8')
        except UnicodeError:raise Refused(1,'unsupported_document_encoding',document=path) from None
        for link in re.findall(r'\]\(([^)]+)\)', text):
            target = re.sub(r':\d+$', '', unquote(link.strip('<>').split('#')[0]))
            if not target or re.match(r'[A-Za-z][\w+.-]*:', target):
                continue
            normalized = os.path.normpath(str(PurePosixPath(path).parent / target))
            if normalized.startswith('../') or excluded(normalized, role):
                raise Refused(1, 'missing_document_target',path=normalized if not normalized.startswith(('../','/')) else 'outside_repository',document=path)
            if normalized=='.':continue
            if normalized not in tree and any(p.startswith(normalized+'/') for p in visible):continue
            matches = [p for p in tree if p == normalized or p.startswith(normalized+'/')]
            if not matches:
                raise Refused(1, 'missing_document_target',path=normalized if not normalized.startswith(('../','/')) else 'outside_repository',document=path)
            if any(excluded(p, role) for p in matches):
                raise Refused(1, 'missing_document_target',path=normalized if not normalized.startswith(('../','/')) else 'outside_repository',document=path)
            visible.update(matches)
    # Resolve links and directory components in Git metadata, never on the host.
    directories={'.'}
    for path in visible:
        directories.update(str(parent) for parent in PurePosixPath(path).parents)
    targets={}
    for path in sorted(visible):
        if tree[path][0]!='120000':continue
        pending=path.split('/');prefix=[];seen=set();steps=0
        while pending:
            component=pending.pop(0)
            if component in {'','.'}:continue
            if component=='..':
                if not prefix:raise Refused(2,'unsafe_link')
                prefix.pop();continue
            candidate='/'.join([*prefix,component])
            if excluded(candidate,role):raise Refused(2,'unsafe_link')
            if candidate in visible and tree[candidate][0]=='120000':
                state=(candidate,tuple(pending));steps+=1
                if state in seen or steps>max(64,2*len(tree)):
                    raise Refused(2,'unsafe_link')
                seen.add(state)
                if candidate not in targets:
                    try:targets[candidate]=blob(config.repo,tree[candidate]).decode('utf-8')
                    except UnicodeError:raise Refused(2,'unsafe_link') from None
                raw=targets[candidate]
                if not raw or raw.startswith('/') or '\0' in raw:
                    raise Refused(2,'unsafe_link')
                pending=raw.split('/')+pending
                continue
            if candidate not in visible and candidate not in directories:
                raise Refused(2,'unsafe_link')
            if pending and candidate not in directories:
                raise Refused(2,'unsafe_link')
            prefix.append(component)
    return tree, visible


def signature(tree, visible):
    try:data='\0'.join(p+':'+':'.join(tree[p]) for p in sorted(visible)).encode('utf-8')
    except UnicodeError:raise Refused(1,'unsupported_git_path') from None
    return hashlib.sha256(data).hexdigest()


def materialize(config, path, sha, role, tree, visible):
    if role == 'implementor':
        git(config.repo, 'worktree', 'add', str(path), 'integration/pilot-roadmap')
        return
    git(config.repo, 'worktree', 'add', '--no-checkout', '--detach', str(path), sha)
    git(path, 'read-tree', sha)
    hidden = set(tree)-visible
    if hidden:
        git(path, 'update-index', '--skip-worktree', '-z', '--stdin', data=b''.join(os.fsencode(p)+b'\0' for p in sorted(hidden)))
    git(path, 'checkout-index', '-a')
