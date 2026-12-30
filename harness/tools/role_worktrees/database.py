"""Finite local connection inputs and a private, scrubbed database-lease helper."""

from contextlib import contextmanager
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import uuid

if __package__ in {None, ''}:
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]))

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from harness.tools.role_worktrees.model import LIMIT, ROLES, Refused
from tools.repository import Invalid, strict_json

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
    observations={'acquisitions':dict.fromkeys(ROLES),'fourth_review':None,
        'cleanup':{'probe_locks_released':None,'control_connection_closed':None}}
    held=[];failure=None
    try:
        for role,connection in zip(ROLES,connections,strict=True):
            acquired=bool(connection.execute('SELECT pg_try_advisory_lock(%s)',(key,)).fetchone()[0])
            observations['acquisitions'][role]=acquired
            if not acquired:raise Refused(1,'database_not_separate')
            held.append(connection)
        with connect(**params[1],autocommit=True) as negative:
            observations['fourth_review']=bool(negative.execute('SELECT pg_try_advisory_lock(%s)',(key,)).fetchone()[0])
        observations['cleanup']['control_connection_closed']=True
        if observations['fourth_review']:raise Refused(1,'database_probe_invalid')
    except Refused as error:failure=error.kind
    except psycopg.Error:failure='database_unavailable'
    finally:
        released=True
        for connection in held:
            try:released=bool(connection.execute('SELECT pg_advisory_unlock(%s)',(key,)).fetchone()[0]) and released
            except psycopg.Error:released=False
        observations['cleanup']['probe_locks_released']=released
    if failure or not observations['cleanup']['probe_locks_released']:
        raise Refused(1,failure or 'database_probe_cleanup',receipt=observations)
    return observations


def binding_identities(config):
    return [dict(role=role,**config.roles[role]) for role in ROLES]


def receipt_envelope(bindings,role,attempt,observations):
    return {'schema_version':1,'attempt':attempt,'request_role':role,'bindings':bindings,
        'observation_id':uuid.uuid4().hex,'observed_at':time.time(),**observations}


def receipt_shape(receipt):
    """Admit only non-secret finite observation fields before retaining helper output."""
    try:
        if not isinstance(receipt,dict) or set(receipt)!={'schema_version','attempt','request_role','bindings','observation_id','observed_at','acquisitions','fourth_review','cleanup'}:return False
        if type(receipt['schema_version']) is not int or receipt['schema_version']!=1 or receipt['request_role'] not in ROLES:return False
        if not isinstance(receipt['attempt'],str) or not re.fullmatch('[A-Za-z0-9_-]{1,64}',receipt['attempt']):return False
        if not isinstance(receipt['observation_id'],str) or not re.fullmatch('[0-9a-f]{32}',receipt['observation_id']):return False
        observed=receipt['observed_at']
        if type(observed) not in (int,float) or not math.isfinite(observed) or observed<=0:return False
        bindings=receipt['bindings']
        if not isinstance(bindings,list) or len(bindings)!=3:return False
        for role,binding in zip(ROLES,bindings,strict=True):
            if not isinstance(binding,dict) or set(binding)!={'role','credential_env','label'} or binding['role']!=role:return False
            if not isinstance(binding['credential_env'],str) or not re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',binding['credential_env']):return False
            if not isinstance(binding['label'],str) or not re.fullmatch('[A-Za-z0-9_-]{1,64}',binding['label']):return False
        for key,keys in (('acquisitions',set(ROLES)),('cleanup',{'probe_locks_released','control_connection_closed'})):
            value=receipt[key]
            if not isinstance(value,dict) or set(value)!=keys or any(type(v) is not bool and v is not None for v in value.values()):return False
        return type(receipt['fourth_review']) is bool or receipt['fourth_review'] is None
    except (KeyError,TypeError,ValueError,OverflowError):return False


def receipt_matches(receipt,config,role,attempt):
    return (receipt_shape(receipt) and receipt['attempt']==attempt and receipt['request_role']==role
        and receipt['bindings']==binding_identities(config) and all(v is True for v in receipt['acquisitions'].values())
        and receipt['fourth_review'] is False and all(v is True for v in receipt['cleanup'].values()))


@contextmanager
def lease(config,role,env,params,attempt=None):
    """Only the helper sees all probe inputs; the managed command gets one binding.

    The helper starts before the tool creates the run output, so it writes no bytecode (-B)
    and drops the run's PYTHONPYCACHEPREFIX: nothing lands in that output, other runs'
    outputs, the source tree or the tool tree.
    """
    clean={k:v for k,v in env.items() if k not in {'SMI_TEST_DATABASE_URL','PYTHONPYCACHEPREFIX'}}
    process=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve())],stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=clean,start_new_session=True)
    try:
        process.stdin.write((json.dumps({'params':params,'selected':ROLES.index(role),'attempt':attempt,'bindings':binding_identities(config)})+'\n').encode());process.stdin.flush()
        line=process.stdout.readline(LIMIT+1)
        try:
            if len(line)>LIMIT:raise Refused(1,'database_unavailable')
            response=strict_json(line)
        except Invalid:raise Refused(1,'database_unavailable') from None
        if not isinstance(response,dict) or set(response)!={'ready','receipt'}:raise Refused(1,'database_unavailable')
        receipt=response['receipt'] if receipt_shape(response['receipt']) else None
        if response['ready'] is not True or not receipt_matches(receipt,config,role,attempt):
            raise Refused(1,'database_unavailable',receipt=receipt)
        process.lock_probe=receipt
        process.release_safe=True
        yield process
    finally:
        if process.poll() is None and getattr(process,'release_safe',True):
            try:process.stdin.write(b'release\n');process.stdin.flush()
            except (BrokenPipeError,OSError):pass
        try:process.stdin.close()
        except (BrokenPipeError,OSError):pass
        if getattr(process,'release_safe',True):process.wait()


def helper():
    connections=[]
    try:
        message=json.loads(sys.stdin.buffer.readline(3*LIMIT+1))
        params=message['params'];selected=message['selected']
        if len(params)!=3 or type(selected) is not int or selected not in range(3):
            return 1
        receipt=receipt_envelope(message['bindings'],ROLES[selected],message['attempt'],
            {'acquisitions':dict.fromkeys(ROLES),'fourth_review':None,
             'cleanup':{'probe_locks_released':None,'control_connection_closed':None}})
        if not receipt_shape(receipt):return 1
        for value in params:
            # Revalidate the private protocol; never trust it as a connection-key bypass.
            safe=parameters(make_conninfo(**value))
            connections.append(psycopg.connect(**safe,autocommit=True))
        try:receipt.update(distinct(connections,psycopg.connect,params))
        except Refused as error:
            if error.receipt is not None:
                receipt.update(error.receipt)
                sys.stdout.write(json.dumps({'ready':False,'receipt':receipt},separators=(',',':'))+'\n');sys.stdout.flush()
            return 1
        if not connections[selected].execute('SELECT pg_try_advisory_lock(%s)',(LEASE_KEY,)).fetchone()[0]:
            sys.stdout.write(json.dumps({'ready':False,'receipt':receipt},separators=(',',':'))+'\n');sys.stdout.flush()
            return 1
        sys.stdout.write(json.dumps({'ready':True,'receipt':receipt},separators=(',',':'))+'\n');sys.stdout.flush()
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
