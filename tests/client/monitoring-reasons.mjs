/** Print, as one JSON line, how M1 shows each stored attempt reason of the JSON list on stdin (English): the element text and its `data-value`. */
import {createI18n} from '../../src/smi_review/static/client/i18n.mjs';
import {MONITORING_DISPLAY, monitoringDisplayAt, monitoringDisplayAttributes} from '../../src/smi_review/static/client/monitoring-display.mjs';

const tr = createI18n(undefined, 'en'), chunks = [];
for await (const chunk of process.stdin) chunks.push(chunk);
console.log(JSON.stringify(JSON.parse(Buffer.concat(chunks).toString('utf8')).map(reason => {
  const shown = monitoringDisplayAt(MONITORING_DISPLAY.topic.fields.attempts.item, {reason}, ['reason']);
  return {text: shown.text(tr), code: monitoringDisplayAttributes(shown)['data-value']};
})));
