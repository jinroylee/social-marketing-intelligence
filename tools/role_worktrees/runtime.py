"""Prepare locked dependencies outside source and route mutable caches explicitly."""

import os
from pathlib import Path
import subprocess
import shlex

from .model import Refused, path_refusal
from .permissions import modes


OVERRIDES=('PYTEST_ADDOPTS','PYTEST_PLUGINS','PYTEST_DISABLE_PLUGIN_AUTOLOAD',
    'PYTHONPATH','PYTHONHOME','NODE_OPTIONS','NODE_PATH','UV_ENV_FILE')


def managed_environment(inherited):
    """Keep inherited import/runner redirects and dotenv lookup out of managed execution."""
    env={k:v for k,v in inherited.items() if k not in OVERRIDES}
    env['UV_NO_ENV_FILE']='1'
    return env


def reader_environment(state, output):
    env = managed_environment(os.environ)
    env['UV_PROJECT_ENVIRONMENT'] = state['paths']['environment']
    env['UV_CACHE_DIR'] = str(output/'uv-cache')
    env['UV_NO_CONFIG'] = '1'
    env['PYTHONPYCACHEPREFIX'] = str(output/'bytecode')
    env['RUFF_CACHE_DIR'] = str(output/'ruff-cache')
    # Only this cache redirect is admitted; inherited selection/early-stop options are not.
    env['PYTEST_ADDOPTS'] = shlex.join(['-o', 'cache_dir='+str(output/'pytest-cache')])
    return env


class Runtime:
    """Dependency installation is a boundary port; tests use a controlled implementation."""

    def prepare(self, source, generation, environment):
        env = dict(managed_environment(os.environ), UV_PROJECT_ENVIRONMENT=str(environment), UV_CACHE_DIR=str(environment.parent/'uv-cache'), UV_NO_CONFIG='1', PYTHONPYCACHEPREFIX=str(environment.parent/'prepare-bytecode'))
        try:
            subprocess.run(['uv','sync','--locked','--no-config','--project',str(source)], env=env,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
            configs=environment.parent/'npm-config'/environment.name
            configs.mkdir(parents=True)
            user,global_=configs/'user.npmrc',configs/'global.npmrc'
            for path in (user,global_):
                with path.open('x'):pass
            env={k:v for k,v in env.items() if not k.lower().startswith('npm_config_') and k not in {'NPM_TOKEN','NODE_AUTH_TOKEN'}}
            env['NPM_CONFIG_CACHE']=str(environment.parent/'npm-cache')
            for name in ('package.json','package-lock.json'):
                (generation/name).write_bytes((source/'tools'/name).read_bytes())
            subprocess.run(['npm','ci','--prefix',str(generation),'--ignore-scripts',
                '--userconfig='+str(user),'--globalconfig='+str(global_)],env=env,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
            probe=subprocess.run([str(environment/'bin/python'),'-c','import smi_ingestion; print(smi_ingestion.__file__)'],env=env,cwd=source,capture_output=True,check=True)
            if not Path(probe.stdout.decode().strip()).is_relative_to(source/'src'):
                raise Refused(1,'dependency_setup')
            modes(generation/'node_modules',False)
        except OSError as error:raise path_refusal(error,1,'dependency_setup') from None
        except subprocess.CalledProcessError:
            raise Refused(1,'dependency_setup') from None
