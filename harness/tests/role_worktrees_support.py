"""Controlled lock namespaces and public receipt fixtures for H2 verification."""

import time
from types import SimpleNamespace
import uuid

from harness.tools.role_worktrees import database

ROLES=('implementor','review','validator')


class ProbeConnections:
    def __init__(self,*,alias=False,negative=False):
        self.held=set();self.observed=[];self.unlocked=[];self.connections=[]
        self.alias=alias;self.negative=negative

    def connect(self,**kwargs):
        namespace=kwargs['dbname']
        if self.alias and namespace=='review':namespace='implementor'
        if self.negative and len(self.connections)==3:namespace='other'
        owner=self
        class Connection:
            def __init__(self):self.keys=set();owner.connections.append(self)
            def execute(self,query,args):
                key=(namespace,args[0])
                if 'try_advisory_lock' in query:
                    success=key not in owner.held;owner.observed.append(success)
                    if success:owner.held.add(key);self.keys.add(key)
                else:
                    success=key in owner.held;owner.unlocked.append(success)
                    owner.held.discard(key);self.keys.discard(key)
                return SimpleNamespace(fetchone=lambda:(success,))
            def close(self):owner.held.difference_update(self.keys);self.keys.clear()
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        return Connection()


def controlled_receipt(config,role,attempt,*,alias=False,negative=False):
    ports=ProbeConnections(alias=alias,negative=negative)
    params=[dict(host='localhost',port='6543',dbname=r,user='fixture',password='SYNTHETIC') for r in ROLES]
    connections=[ports.connect(**p) for p in params]
    try:
        database.distinct(connections,ports.connect,params)
        return {'schema_version':1,'attempt':attempt,'request_role':role,
            'bindings':[dict(role=r,credential_env=config.roles[r]['credential_env'],label=config.roles[r]['label']) for r in ROLES],
            'observation_id':uuid.uuid4().hex,'observed_at':time.time(),
            'acquisitions':dict(zip(ROLES,ports.observed[:3],strict=True)),
            'fourth_review':ports.observed[3],
            'cleanup':{'probe_locks_released':not ports.held,'control_connection_closed':len(ports.connections)==4}}
    finally:
        for connection in connections:connection.close()
