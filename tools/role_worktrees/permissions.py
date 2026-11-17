"""Ordinary-write enforcement and pinned source validation, not UID confinement."""

import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import uuid

from .model import Refused, git, path_refusal


def modes(root, writable):
    """Change only managed entries, never following links to other domains."""
    if not root.exists():
        return
    paths = [root]
    for directory, dirs, files in os.walk(root, followlinks=False):
        paths.extend(Path(directory)/p for p in dirs+files)
    for path in paths:
        if path.is_symlink():
            continue
        before = path.stat().st_mode
        path.chmod((0o755 if writable else 0o555) if stat.S_ISDIR(before) or before & 0o111 else (0o644 if writable else 0o444))


def enforce(source):
    """Probe the actual identity on disposable candidate entries before publication."""
    name = '.h2-write-probe-'+uuid.uuid4().hex
    probe = source/name
    probe.mkdir()
    sample = probe/'sample'
    sample.write_bytes(b'controlled')
    modes(source, False)
    source.parent.chmod(0o555)
    changed = False
    alternate = source.with_name(source.name+'-probe')
    operations = [lambda: sample.write_bytes(b'changed'), lambda: sample.open('ab').close(),
        lambda: sample.open('wb').close(), lambda: (source/'new-probe').touch(),
        lambda: (source/'new-directory').mkdir(), lambda: sample.rename(probe/'moved'),
        lambda: sample.unlink(), lambda: source.rename(alternate)]
    try:
        for operation in operations:
            try:
                operation()
            except OSError:
                continue
            changed = True
            break
    finally:
        source.parent.chmod(0o755)
        if alternate.exists():
            alternate.rename(source)
        modes(source, True)
        for extra in [source/name, source/'new-probe', source/'new-directory']:
            if extra.is_dir():
                shutil.rmtree(extra)
            else:
                extra.unlink(missing_ok=True)
        modes(source, False)
        source.parent.chmod(0o555)
    if changed:
        raise Refused(1, 'enforcement_unavailable')


def verify(config, state, tree, visible):
    source = Path(state['paths']['source'])
    try:
        if not source.is_dir() or source.is_symlink():
            raise Refused(1, 'drift')
        if git(source, 'rev-parse', '--path-format=absolute', '--git-common-dir') != git(config.repo, 'rev-parse', '--path-format=absolute', '--git-common-dir'):
            raise Refused(1, 'drift')
        if git(source, 'rev-parse', 'HEAD').decode().strip() != state['sha']:
            raise Refused(1, 'drift')
        branch = subprocess.run(['git','-C',str(source),'symbolic-ref','-q','HEAD'],capture_output=True)
        if branch.returncode != 1 or state['profile']['uid'] != os.geteuid():
            raise Refused(1, 'drift')
        index = {}
        for record in git(source, 'ls-files', '-s', '-z').split(b'\0'):
            if record:
                fields, path = record.split(b'\t',1);mode, oid, stage = fields.decode().split()
                if stage != '0':
                    raise Refused(1, 'drift')
                index[os.fsdecode(path)] = (mode, oid)
        entries=[p for p in git(source,'ls-files','-v','-z').split(b'\0') if p]
        if any(p[:1]!=(b'H' if os.fsdecode(p[2:]) in visible else b'S') for p in entries):
            raise Refused(1,'drift')
        flags={os.fsdecode(p[2:]) for p in entries if p[:1]==b'S'}
        if any((source/p).exists() or (source/p).is_symlink() for p in set(tree)-visible):
            raise Refused(1, 'drift')
        if index != tree or flags != set(tree)-visible:
            raise Refused(1, 'drift')
        if git(source,'status','--porcelain','--untracked-files=all') or git(source,'ls-files','--others','--ignored','--exclude-standard','-z'):
            raise Refused(1, 'drift')
        for path in visible:
            target = source/path
            mode, oid = tree[path]
            metadata = target.lstat()
            if mode == '120000':
                if not stat.S_ISLNK(metadata.st_mode) or os.fsencode(os.readlink(target)) != git(config.repo,'cat-file','blob',oid):
                    raise Refused(1, 'drift')
            else:
                if not stat.S_ISREG(metadata.st_mode) or metadata.st_mode & 0o222 or bool(metadata.st_mode & 0o111) != (mode=='100755'):
                    raise Refused(1, 'drift')
                data = target.read_bytes()
                expected = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
                if expected != oid:
                    raise Refused(1, 'drift')
        for directory, dirs, _ in os.walk(source, followlinks=False):
            if Path(directory).stat().st_mode & 0o222:
                raise Refused(1, 'drift')
        for parent in (source.parent,source.parent.parent,source.parent.parent.parent,config.root):
            if parent.stat().st_mode & 0o222:
                raise Refused(1,'drift')
    except OSError as error:raise path_refusal(error,1,'drift') from None
    except (ValueError, KeyError):
        raise Refused(1, 'drift') from None


def dependency_signature(generation):
    """Fingerprint read-only Node code/links exposed through the source's ancestors."""
    root=generation/'node_modules';digest=hashlib.sha256()
    if not root.exists() and not root.is_symlink():return digest.hexdigest()
    if root.is_symlink() or not root.is_dir():raise Refused(1,'dependency_drift')
    for directory,dirs,files in os.walk(root,followlinks=False):
        dirs.sort()
        parent=Path(directory)
        if parent.stat().st_mode & 0o222:raise Refused(1,'dependency_drift')
        for name in sorted(dirs+files):
            path=parent/name
            digest.update(os.fsencode(str(path.relative_to(root)))+b'\0')
            if path.is_symlink():
                try:target=path.resolve(strict=True)
                except (OSError,RuntimeError):raise Refused(1,'dependency_drift') from None
                if not target.is_relative_to(root):raise Refused(1,'dependency_drift')
                digest.update(os.fsencode(os.readlink(path)))
            elif path.is_dir():continue
            else:
                metadata=path.stat()
                if not stat.S_ISREG(metadata.st_mode) or metadata.st_mode & 0o222:raise Refused(1,'dependency_drift')
                digest.update(str(metadata.st_mode & 0o777).encode()+b'\0'+path.read_bytes())
    return digest.hexdigest()
