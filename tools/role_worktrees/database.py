"""Finite local connection inputs and a private, scrubbed database-lease helper."""

from contextlib import contextmanager
import ipaddress
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import uuid

if __package__ in {None, ''}:
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from tools.role_worktrees.model import LIMIT, ROLES, Refused

KEYS={'host','port','dbname','user','password','connect_timeout','application_name','sslmode'}
LEASE_KEY=631273821124011


def parameters(value):
    try:
        if not isinstance(value,str) or not value or len(value.encode())>LIMIT:
            raise Refused(1,'database_unavailable')
        args=conninfo_to_dict(value)
        if args.keys()-KEYS or any(not args.get(k) for k in ('host','port','dbname','user')):
            raise Refused(1,'database_unavailable')
        host=args['host']
        if ',' in host or any(ord(c)<32 for c in host):
            raise Refused(1,'database_unavailable')
        local=host=='localhost' or host.startswith('/')
        if not local:
            local=ipaddress.ip_address(host).is_loopback
        if not local or not args['port'].isdigit() or len(args['port'])>5 or not 1<=int(args['port'])<=65535:
            raise Refused(1,'database_unavailable')
        if args.get('sslmode','disable')!='disable':
            raise Refused(1,'database_unavailable')
        args['sslmode']='disable'
        args.setdefault('connect_timeout','3')
        return args
    except (psycopg.Error,ValueError,TypeError,UnicodeError,OverflowError):
        raise Refused(1,'database_unavailable') from None


def environment(config,role,inherited):
    """Bind only selected credentials; no environment/connection values leave this port."""
    names={config.roles[r]['credential_env'] for r in ROLES}
    params=[parameters(inherited.get(config.roles[r]['credential_env'])) for r in ROLES]
    env={k:v for k,v in inherited.items() if not k.startswith('PG') and k not in names|{'SMI_DATABASE_URL','SMI_TEST_DATABASE_URL'}}
    env['SMI_TEST_DATABASE_URL']=make_conninfo(**params[ROLES.index(role)])
    env['PGPASSFILE']=os.devnull
    return env,params


def distinct(connections,connect,params):
    """Prove namespace separation and a same-database control using held real locks."""
    key=uuid.uuid4().int & ((1<<63)-1)
    for connection in connections:
        if not connection.execute('SELECT pg_try_advisory_lock(%s)',(key,)).fetchone()[0]:
            raise Refused(1,'database_not_separate')
    with connect(**params[1],autocommit=True) as negative:
        if negative.execute('SELECT pg_try_advisory_lock(%s)',(key,)).fetchone()[0]:
            raise Refused(1,'database_probe_invalid')
    for connection in connections:
        connection.execute('SELECT pg_advisory_unlock(%s)',(key,))


@contextmanager
def lease(config,role,env,params):
    """Only the helper sees all probe inputs; the managed command gets one binding."""
    clean={k:v for k,v in env.items() if k!='SMI_TEST_DATABASE_URL'}
    process=subprocess.Popen([sys.executable,str(Path(__file__).resolve())],stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=clean,start_new_session=True)
    try:
        process.stdin.write((json.dumps({'params':params,'selected':ROLES.index(role)})+'\n').encode());process.stdin.flush()
        line=process.stdout.readline(4096)
        if line!=b'{"ready":true}\n':
            process.wait()
            raise Refused(1,'database_unavailable')
        process.release_safe=True
        yield process
    finally:
        if process.poll() is None and getattr(process,'release_safe',True):
            try:process.stdin.write(b'release\n');process.stdin.flush()
            except (BrokenPipeError,OSError):pass
        process.stdin.close()
        if getattr(process,'release_safe',True):process.wait()


def helper():
    connections=[]
    try:
        message=json.loads(sys.stdin.buffer.readline(3*LIMIT+1))
        params=message['params'];selected=message['selected']
        if len(params)!=3 or type(selected) is not int or selected not in range(3):
            return 1
        for value in params:
            # Revalidate the private protocol; never trust it as a connection-key bypass.
            safe=parameters(make_conninfo(**value))
            connections.append(psycopg.connect(**safe,autocommit=True))
        distinct(connections,psycopg.connect,params)
        if not connections[selected].execute('SELECT pg_try_advisory_lock(%s)',(LEASE_KEY,)).fetchone()[0]:
            return 1
        sys.stdout.write('{"ready":true}\n');sys.stdout.flush()
        command=sys.stdin.buffer.readline(32)
        if command!=b'release\n':
            # Uncertain wrapper death is not permission to let another job use this DB.
            while True:signal.pause()
        return 0
    except (psycopg.Error,Refused,OSError,ValueError,TypeError,KeyError):
        return 1
    finally:
        for connection in connections:connection.close()


if __name__=='__main__':raise SystemExit(helper())
