import {startShell} from './shell.mjs';
import {createI18n} from './i18n.mjs';
import {mountWorkspace} from './workspace.mjs';
import {mountDecisions} from './decisions.mjs';
import {mountTasks} from './tasks.mjs';
import {mountResearch} from './research.mjs';
import {mountConversations} from './conversations.mjs';
import {mountDiscovery} from './discovery.mjs';
import {mountGraph} from './graph.mjs';
import {mountMonitoring} from './monitoring.mjs';
import {mountSpending} from './spending.mjs';
import {mountLearning} from './learning.mjs';
import {mountInbox} from './inbox.mjs';

const initialLocale = new URL(globalThis.location.href).searchParams.get('locale');
startShell(document, {initialLocale}).then(shell => {
  if (!shell.available) return;
  // The workspace is the default screen; the decisions region shows the screen of the `view` key.
  // A page with the `[data-tasks]` mount (`/tasks`, `/tasks/{task_id}`) shows the task screen T1 and
  // the shared inspector instead of the decisions region. A page with the `[data-research]` mount (the four scope review
  // addresses of S14) shows the scope review screen and the shared inspector instead. A page with the `[data-conversations]`
  // mount (`/knowledge/questions`, `/knowledge/conversations/{id}`, `/knowledge/answers/{id}`, S15) shows the conversation screen.
  // Its `close()` sends the leave-save of a changed composer text first, so it runs before the shell closes freshness.
  // A page with the `[data-discovery]` mount (`/schedules`, S16) shows the discovery operations screen D1.
  // A page with the `[data-graph-screen]` mount (`/knowledge/graph`, S18) shows the graph screen; it shows its selections in the
  // shared inspector through `inspect` of the mounted workspace.
  // A page with the `[data-monitoring]` mount (the monitoring addresses, S20) shows the monitoring workspace M1, which shows its
  // window and assessment selections in the same inspector.
  // A page with the `[data-spending]` mount (`/costs`, `/costs/{operation_id}`, `/tasks/{task_id}/costs`, S26) shows the S1 screen;
  // its task view opens the `task_lineage` inspector through the shared history.
  // A page with the `[data-learning]` mount (`/learning`, `/learning/packets/{id}`, `/campaigns/{id}/planning`, S30) shows the P1 screen.
  // A page with the `[data-inbox]` mount (`/inbox`, `/inbox/{id}`, S29) shows the inbox screen N1, which shows one event in the shared
  // inspector.
  // The screens read one URL, so a selection that one of them pushes routes the others too.
  const screens = [];
  const shared = {
    get state() { return globalThis.history.state; },
    pushState(...values) { globalThis.history.pushState(...values); for (const screen of screens) screen.route?.(); },
    replaceState(...values) { globalThis.history.replaceState(...values); },
  };
  const options = {document, api: shell.api, translator: shell.locale, freshness: shell.freshness, history: shared};
  const mountScreen = document.querySelector('[data-tasks]') ? mountTasks
    : document.querySelector('[data-research]') ? mountResearch
      : document.querySelector('[data-conversations]') ? mountConversations
        : document.querySelector('[data-discovery]') ? mountDiscovery
          : document.querySelector('[data-graph-screen]') ? mountGraph
            : document.querySelector('[data-monitoring]') ? mountMonitoring
              : document.querySelector('[data-spending]') ? mountSpending
                : document.querySelector('[data-learning]') ? mountLearning
                  : document.querySelector('[data-inbox]') ? mountInbox : mountDecisions;
  // The query of the two inbox addresses has no effect (S29 AC16), so the workspace gets the address with no query there.
  if (mountScreen === mountInbox) options.location = {href: globalThis.location.origin + globalThis.location.pathname, search: ''};
  // The graph screen reads only `search`, `select` and `locale`: the URL keys of the workspace select nothing there (S18 AC2).
  const workspace = mountWorkspace({...options, urlSelection: mountScreen !== mountGraph});
  screens.push(workspace, mountScreen({...options, inspector: workspace}));
  globalThis.addEventListener('pagehide', event => {
    if (event.persisted) shell.freshness?.suspend();
    else { for (const screen of screens) screen.close(); shell.close?.(); }
  });
}).catch(() => {
  const status = document.querySelector('[data-client-status]');
  if (status) status.textContent = createI18n(undefined, initialLocale === 'ko' ? 'ko' : 'en').t('error.unavailable');
});
