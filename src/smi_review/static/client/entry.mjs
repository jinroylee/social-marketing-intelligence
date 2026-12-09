import {startShell} from './shell.mjs';
import {createI18n} from './i18n.mjs';
import {mountWorkspace} from './workspace.mjs';
import {mountDecisions} from './decisions.mjs';
import {mountTasks} from './tasks.mjs';

const initialLocale = new URL(globalThis.location.href).searchParams.get('locale');
startShell(document, {initialLocale}).then(shell => {
  if (!shell.available) return;
  // The workspace is the default screen; the decisions region shows the screen of the `view` key.
  // A page with the `[data-tasks]` mount (`/tasks`, `/tasks/{task_id}`) shows the task screen T1 and
  // the shared inspector instead of the decisions region.
  // The screens read one URL, so a selection that one of them pushes routes the others too.
  const screens = [];
  const shared = {
    get state() { return globalThis.history.state; },
    pushState(...values) { globalThis.history.pushState(...values); for (const screen of screens) screen.route?.(); },
    replaceState(...values) { globalThis.history.replaceState(...values); },
  };
  const options = {document, api: shell.api, translator: shell.locale, freshness: shell.freshness, history: shared};
  screens.push(mountWorkspace(options), document.querySelector('[data-tasks]') ? mountTasks(options) : mountDecisions(options));
  globalThis.addEventListener('pagehide', event => {
    if (event.persisted) shell.freshness?.suspend();
    else { for (const screen of screens) screen.close(); shell.close?.(); }
  });
}).catch(() => {
  const status = document.querySelector('[data-client-status]');
  if (status) status.textContent = createI18n(undefined, initialLocale === 'ko' ? 'ko' : 'en').t('error.unavailable');
});
