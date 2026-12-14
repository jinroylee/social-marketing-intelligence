/** Launched by tests/test_research_r1_display.py: show real owner values of the A1 reads through the one S14 display function.
 *
 * Argument: a JSON file `{root: [value, ...]}` whose roots are RESEARCH_DISPLAY roots (`list`, `proposal`, `journey`, `evidence`).
 * The script prints `REPORT <json>`: for each locale (`en`, `ko`) and root, the texts of `researchDisplay` for each value and the
 * codes of each value, the catalog texts that the Python test compares (the unreadable text and the gap texts) and `schema`: the
 * fields of the object form of the finding value kind and the codes of each code field.
 */
import {readFile} from 'node:fs/promises';
import {catalogs, RESEARCH_DISPLAY, RESEARCH_GAP_TEXT, researchDisplay} from '../../src/smi_review/static/client/catalogs.mjs';
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';

const values = JSON.parse(await readFile(process.argv[2], 'utf8'));
const report = {};
for (const locale of ['en', 'ko']) {
  const translator = createI18n(undefined, locale);
  const shown = Object.fromEntries(Object.entries(values).map(([root, items]) => [root, items.map(value => {
    const result = researchDisplay(RESEARCH_DISPLAY[root], value);
    return {text: result.text(translator), codes: result.codes};
  })]));
  report[locale] = {shown, unreadable: catalogs[locale]['research.value.unreadable'], unknown: catalogs[locale]['research.value.unknown'],
    gaps: Object.fromEntries(Object.entries(RESEARCH_GAP_TEXT).map(([code, text]) => [code, text(translator)]))};
}
const object = RESEARCH_DISPLAY.evidence.fields.findings.item.fields.value.object;
report.schema = {fields: Object.keys(object.fields), codes: Object.fromEntries(Object.entries(object.fields)
  .filter(([, kind]) => kind.kind === 'code').map(([key, kind]) => [key, kind.maps.flatMap(map => Object.keys(map))]))};
console.log(`REPORT ${JSON.stringify(report)}`);
