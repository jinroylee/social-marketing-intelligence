"""Prepare locked dependencies outside source and route mutable caches explicitly."""

import os
from pathlib import Path
import subprocess
import shlex

from .model import Refused, path_refusal
from .permissions import modes


OVERRIDES=('PYTEST_ADDOPTS','PYTEST_PLUGINS','PYTEST_DISABLE_PLUGIN_AUTOLOAD',
    'PYTHONPATH','PYTHONHOME','NODE_OPTIONS','NODE_PATH','UV_ENV_FILE')
# The caller's interpreter/environment/project selection (e.g. VIRTUAL_ENV of the control checkout
# under `uv run`): the tool selects each role's own environment and source explicitly.
SELECTIONS=('VIRTUAL_ENV','CONDA_PREFIX','UV_PROJECT','UV_WORKING_DIRECTORY','UV_PYTHON','UV_PROJECT_ENVIRONMENT')


def managed_environment(inherited, environment):
    """Keep inherited import/runner redirects, environment selection and dotenv lookup out of managed execution.

    ``environment`` is the role's dependency environment. When the inherited PATH is non-empty, the
    child's PATH starts with its ``bin`` directory, so bare interpreter and tool names resolve to the
    role's environment; see search_path. An absent or empty PATH is left as it is.
    """
    env={k:v for k,v in inherited.items() if k not in OVERRIDES and k not in SELECTIONS}
    env['UV_NO_ENV_FILE']='1'
    if inherited.get('PATH'):
        env['PATH']=search_path(inherited['PATH'],environment,inherited.get('VIRTUAL_ENV'))
    return env


def search_path(path, environment, virtual_env):
    """Return ``path`` with the role's ``environment``/bin first.

    `uv run` selects the caller's environment through VIRTUAL_ENV and by putting its bin first on
    PATH, so the entry for the inherited ``virtual_env``'s bin is dropped, as is any other copy of the
    role's bin (both compared after os.path.normpath). Every other entry, including a CONDA_PREFIX
    bin, keeps its order, so uv, git, npm and ps stay resolvable.
    """
    own=os.path.join(os.fspath(environment),'bin')
    dropped={os.path.normpath(own)}
    if virtual_env:dropped.add(os.path.normpath(os.path.join(virtual_env,'bin')))
    kept=[entry for entry in path.split(os.pathsep) if not entry or os.path.normpath(entry) not in dropped]
    return os.pathsep.join([own,*kept])


def reader_environment(state, output):
    env = managed_environment(os.environ, state['paths']['environment'])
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
        """Install locked dependencies; return the step that re-syncs them once the source is frozen.

        uv records the ctime of the project's freshness keys at install time, so the reader freeze
        (a chmod) would otherwise make the first managed `uv run` rebuild and print into its log.
        """
        uv_env = dict(managed_environment(os.environ, environment), UV_PROJECT_ENVIRONMENT=str(environment), UV_CACHE_DIR=str(environment.parent/'uv-cache'), UV_NO_CONFIG='1', PYTHONPYCACHEPREFIX=str(environment.parent/'prepare-bytecode'))
        def sync():
            subprocess.run(['uv','sync','--locked','--no-config','--project',str(source)], env=uv_env,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
        try:
            sync()
            configs=environment.parent/'npm-config'/environment.name
            configs.mkdir(parents=True)
            user,global_=configs/'user.npmrc',configs/'global.npmrc'
            for path in (user,global_):
                with path.open('x'):pass
            env={k:v for k,v in uv_env.items() if not k.lower().startswith('npm_config_') and k not in {'NPM_TOKEN','NODE_AUTH_TOKEN'}}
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
        def settle():
            try:sync()
            except OSError as error:raise path_refusal(error,1,'dependency_setup') from None
            except subprocess.CalledProcessError:
                raise Refused(1,'dependency_setup') from None
        return settle
