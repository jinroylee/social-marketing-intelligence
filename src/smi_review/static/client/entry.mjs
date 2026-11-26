import {startShell} from './shell.mjs';
import {createI18n} from './i18n.mjs';
import {mountWorkspace} from './workspace.mjs';

const initialLocale = new URL(globalThis.location.href).searchParams.get('locale');
startShell(document, {initialLocale}).then(shell => {
  const workspace = shell.available ? mountWorkspace({document, api: shell.api, translator: shell.locale, freshness: shell.freshness}) : null;
  globalThis.addEventListener('pagehide', event => {
    if (event.persisted) shell.freshness?.suspend();
    else { workspace?.close(); shell.close?.(); }
  });
}).catch(() => {
  const status = document.querySelector('[data-client-status]');
  if (status) status.textContent = createI18n(undefined, initialLocale === 'ko' ? 'ko' : 'en').t('error.unavailable');
});
