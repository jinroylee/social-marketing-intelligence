"""Independent H2 documentation facts and mutation controls, separate from runtime code."""

import re

ROLES={'implementor':'implementor','review':'review_lead','validator':'validator'}
VALID_ROLE_DOC='''## H2 managed role worktrees
PostgreSQL 16, Node.js 22 or newer, CI thirty minutes.
Use harness/tools/manage_role_worktrees.py --layout L --role ROLE with layout.json for create, status, refresh, remove and run.
run --run-id ID -- COMMAND
Use harness/tools/accept_role_worktrees.py --layout L --base BASE --sha SHA.
implementor maps to implementor.
review maps to review_lead.
validator maps to validator.
Sources: sources/<role>/<generation>/tree
Environments: environments/<role>/<generation>
State: state/<role>.json
Dispatch: outputs/<role>/<generation>/dispatches/<dispatch_id>/request.txt and result.md
Execution: outputs/<role>/<generation>/runs/<run_id>/stdout.log, result.json and events.jsonl
Leases: leases/<role>.active.json
schema_version 1; 65,536 bytes; depth 16; credential_env names only.
Readers are detached at the requested SHA and read-only. Ordinary writes fail.
Refresh requires an idle role.
Distinct role databases may run concurrently after verification.
The review pool shares one database lease.
The coordinator verifies all process groups stopped before stale lease recovery.
For source drift restore HEAD, index, profile and permissions before status.
Sparse recording refuses DIRTY_TREE; use the full writer recorder.
validator-vote.md remains unchanged. Rollback retains outputs and restores legacy routing.
'''


def documentation_errors(text,*,owner=False):
    if not owner and '## H2 managed role worktrees' not in text:return {'section'}
    section=text if owner else text.split('## H2 managed role worktrees',1)[1]
    lower=section.lower();errors=set()
    for operation in ('create','refresh','remove','status','run'):
        if not re.search(r'\b'+operation+r'\b',lower):errors.add('command.'+operation)
    for identifier in ('harness/tools/manage_role_worktrees.py','harness/tools/accept_role_worktrees.py','--run-id','--layout','--role','--base','--sha','layout.json'):
        if identifier not in section:errors.add(identifier)
    if not re.search(r'\brun\b[^\n]*--run-id[^\n]*--\s+(?:COMMAND|python|uv|node)',section):errors.add('run.example')
    for role,terminal in ROLES.items():
        prose=r'\b'+role+r'\s+(?:maps? to|uses?|terminal(?: is)?|->)\s+'+terminal+r'\b'
        table=r'\|\s*'+role+r'\s*\|\s*'+terminal+r'\s*\|'
        if not re.search(prose,lower) and not re.search(table,lower):errors.add('mapping.'+role)
    for path in ('sources/<role>/<generation>/tree','environments/<role>/<generation>',
                 'state/<role>.json','leases/<role>.active.json',
                 'outputs/<role>/<generation>/dispatches/<dispatch_id>',
                 'outputs/<role>/<generation>/runs/<run_id>'):
        if path not in section and not all(path.replace('<role>',role) in section for role in ROLES):errors.add(path)
    if not re.search(r'(?:separate|distinct)[^\n.]*databases?[^\n.]*concurrent',lower):errors.add('distinct.concurrency')
    if not re.search(r'review pool[^\n.]*\b(?:one|single)\b[^\n.]*lease',lower):errors.add('review.lease')
    for fact in ('detached','read-only','ordinary','stale','process group','coordinator','drift','restore','head','index','profile','permissions','dirty_tree','validator-vote.md','rollback','credential_env'):
        if fact not in lower:errors.add(fact)
    if not re.search(r'validator-vote\.md[^\n]*(?:unchanged|unmodified|byte-for-byte)|(?:unchanged|unmodified|byte-for-byte)[^\n]*validator-vote\.md',lower):errors.add('template.unchanged')
    if not re.search(r'refresh[^\n.]*idle|idle[^\n.]*refresh',lower):errors.add('idle.refresh')
    if not re.search(r'schema(?:_version|[ -])[^\n.]{0,16}\b1\b',lower):errors.add('schema')
    if not re.search(r'65,?536',section) or not re.search(r'\b16\b',section):errors.add('bounds')
    if not owner:
        for fact in ('PostgreSQL 16','Node.js 22'):
            if fact not in text:errors.add(fact)
        if not re.search(r'(?:thirty|30)[ -]+minutes?',text):errors.add('CI.duration')
    return errors
