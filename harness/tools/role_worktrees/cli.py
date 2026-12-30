"""Thin sanitized CLI boundary for the managed role interfaces."""

import argparse
import json
import re
import sys
import uuid

from .execution import run
from .layout import Layout
from .model import Config, Refused, ROLES, absolute, path_refusal, credential_token


class Parser(argparse.ArgumentParser):
    def error(self,message):
        self.exit(2,'role worktrees: invalid input\n')


def main(argv=None):
    parser=Parser(allow_abbrev=False)
    parser.add_argument('operation',choices=('create','refresh','remove','status','run'))
    parser.add_argument('--layout',required=True)
    parser.add_argument('--role',choices=ROLES,required=True)
    parser.add_argument('--sha')
    parser.add_argument('--run-id',default=None)
    values=list(sys.argv[1:] if argv is None else argv)
    split=values.index('--') if '--' in values else len(values)
    args=parser.parse_args(values[:split]);command=values[split+1:]
    try:
        if args.run_id is not None and re.fullmatch('[A-Za-z0-9_-]{1,64}',args.run_id) is None:
            raise Refused(2,'invalid_input')
        if args.operation!='run' and (command or split<len(values)):
            raise Refused(2,'invalid_input')
        if args.operation not in ('create','refresh') and args.sha is not None:
            raise Refused(2,'invalid_input')
        if args.operation!='run' and args.run_id is not None:
            raise Refused(2,'invalid_input')
        if args.operation in ('create','refresh') and (args.sha is None or re.fullmatch('[0-9a-f]{40}',args.sha) is None):
            raise Refused(2,'invalid_input')
        if args.operation=='run' and (not command or any('\0' in token or credential_token(token) for token in command)):
            raise Refused(2,'invalid_input')
        location=absolute(args.layout)
        if args.operation=='status' and not (location/'layout.json').exists():
            result={'schema_version':1,'role':args.role,'present':False}
        else:
            layout=Layout(Config.load(location))
            if args.operation in ('create','refresh'):
                result=getattr(layout,args.operation)(args.role,args.sha)
            elif args.operation in ('remove','status'):
                if command:raise Refused(2,'invalid_input')
                result=getattr(layout,args.operation)(args.role)
            else:
                result=run(layout,args.role,command,uuid.uuid4().hex if args.run_id is None else args.run_id)
        print(json.dumps(result,sort_keys=True))
        return result.get('code',0)
    except Refused as error:
        result={'origin':'tool','status':error.kind,'code':error.code}
        if error.path is not None:result['path']=error.path
        if error.document is not None:result['document']=error.document
        print(json.dumps(result),file=sys.stderr)
        return error.code
    except (OSError,ValueError,TypeError,KeyError,UnicodeError,RecursionError) as error:
        kind=path_refusal(error).kind if isinstance(error,OSError) else 'unavailable'
        print(json.dumps({'origin':'tool','status':kind,'code':1}),file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('{"origin":"tool","status":"recovery_required","code":1}',file=sys.stderr)
        return 1
