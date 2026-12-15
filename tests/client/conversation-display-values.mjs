/** Launched by tests/test_conversation_display.py: show real K1 bodies through the one S15 display function (rows E38, E61).
 *
 * Argument: a JSON file `{root: [value, ...]}` whose roots are CONVERSATION_DISPLAY roots (`item`, `log`, `sources`, `answer`,
 * `receipt`). The script prints `REPORT <json>`: for each locale (`en`, `ko`) and root, the text and the codes of
 * `conversationDisplay` for each value, the unreadable and unknown texts of the catalog, and `stubs`: the keys of each client
 * stub of `conversation-values.mjs` (the Python test compares them with the keys of the real bodies).
 */
import {readFile} from 'node:fs/promises';
import {catalogs, CONVERSATION_DISPLAY, conversationDisplay} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {answer, draft, finding, item, log, member, page, receipt, sources, turn} from './conversation-values.mjs';

const values = JSON.parse(await readFile(process.argv[2], 'utf8'));
const report = {};
for (const locale of ['en', 'ko']) {
  const translator = createI18n(undefined, locale);
  const shown = Object.fromEntries(Object.entries(values).map(([root, items]) => [root, items.map(value => {
    const result = conversationDisplay(CONVERSATION_DISPLAY[root], value);
    return {text: result.text(translator), codes: result.codes};
  })]));
  report[locale] = {shown, unreadable: catalogs[locale]['conversation.value.unreadable'], unknown: catalogs[locale]['conversation.value.unknown']};
}
const keys = value => Object.keys(value).sort();
report.stubs = {item: keys(item()), log: keys(log()), turn: keys(turn()), draft: keys(draft()), sources: keys(sources()),
  context: keys(sources().context), member: keys(member()), answer: keys(answer()), finding: keys(finding()), page: keys(page()),
  receipt: keys(receipt())};
console.log(`REPORT ${JSON.stringify(report)}`);
