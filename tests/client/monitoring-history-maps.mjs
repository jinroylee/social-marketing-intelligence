/** Print the code maps and the schema keys of the interval history as one JSON line for `tests/test_s21_client_display.py`. */
import {HISTORY_DEFINITION, HISTORY_DISPLAY, HISTORY_MAPS} from '../../src/smi_review/static/client/monitoring-history-display.mjs';
import {SIZES} from '../../src/smi_review/static/client/monitoring-history.mjs';

const {metric, intervals} = HISTORY_DISPLAY.fields, row = intervals.item.fields, keys = record => Object.keys(record.fields);
console.log(JSON.stringify({maps: {...Object.fromEntries(Object.entries(HISTORY_MAPS).map(([name, map]) => [name, Object.keys(map)])), definition: Object.keys(HISTORY_DEFINITION)}, sizes: SIZES,
  schema: {data: keys(HISTORY_DISPLAY), metric: keys(metric), row: Object.keys(row), point: keys(row.point), comparison: keys(row.point.fields.comparison)}}));
