/** Print the code maps of M1 as one JSON line for `tests/test_s20_client_display.py`: each map as its list of codes. `discovery` has the
 * S16 maps of the source capability facets, whose codes M1 also shows. */
import * as catalogs from '../../src/smi_review/static/client/catalogs.mjs';
import {METRIC_MEANING, MONITORING_MAPS, STATEMENT_MAPS} from '../../src/smi_review/static/client/monitoring-display.mjs';

const codes = maps => Object.fromEntries(Object.entries(maps).map(([name, map]) => [name, Object.keys(map)]));
const discovery = {configuration: catalogs.DISCOVERY_CONFIGURATION_TEXT, permission: catalogs.DISCOVERY_PERMISSION_TEXT, access: catalogs.DISCOVERY_ACCESS_TEXT,
  activationFacet: catalogs.DISCOVERY_ACTIVATION_FACET_TEXT, manifestCheck: catalogs.DISCOVERY_MANIFEST_CHECK_TEXT,
  prerequisite: catalogs.DISCOVERY_PREREQUISITE_TEXT, operation: catalogs.DISCOVERY_OPERATION_TEXT, taskIntegration: catalogs.DISCOVERY_TASK_INTEGRATION_TEXT};
console.log(JSON.stringify({maps: {...codes(MONITORING_MAPS), metric: Object.keys(METRIC_MEANING)}, statements: codes(STATEMENT_MAPS), discovery: codes(discovery)}));
