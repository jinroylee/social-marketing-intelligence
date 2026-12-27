/** Facts of the retired monitoring pages that S22 moved into the M2 views (S22 sign-off): `tests/test_s22_lost_checks.py` runs this
 * script and reads its JSON.
 *
 * - The saved investigation view (IR2) shows a native ID with markup characters as text: the old page showed `cushion-&lt;unsafe&gt;`.
 * - The window view (MR5) shows a capture text with markup characters as text: the old page showed `A cushion &lt;sample&gt;`.
 * - The uncertainty text of the investigation view in EN and KO (the old page said "causation").
 */
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {ADDRESS, M2, PATHS, changed, mountedM2} from './investigation-harness.mjs';

const NATIVE = 'cushion-<unsafe>';
const texts = node => [...node.descendants()].filter(child => child.children.length === 0).map(child => child.textContent);
const tags = m => [...m.document.elements()].map(node => node.tagName);

const record = changed(M2.IR2, data => { data.knowledge.assertions[0].native_id = NATIVE; });
const investigation = await mountedM2({path: ADDRESS.investigation, server: {[PATHS.record]: record}});
const window = await mountedM2({path: ADDRESS.window});
const captures = window.within(window.panel('promotion-window'), '[data-capture-text]');

process.stdout.write(JSON.stringify({
  investigation: {texts: texts(investigation.panel('investigation-knowledge')), tags: tags(investigation)},
  window: {captures: captures.map(node => node.textContent), recorded: M2.MR5.data.members.map(member => member.body.text), tags: tags(window)},
  uncertainty: Object.fromEntries(['en', 'ko'].map(locale => [locale, createI18n(undefined, locale).t('investigation.uncertainty.literal_context_only')])),
}));
