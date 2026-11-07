/** Verify the actual bundled catalogs and every supported source reference convention. */
import {readFile, readdir} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {catalogs} from '../src/smi_review/static/client/catalogs.mjs';
import {ERROR_KEYS, RETRY_KEYS, validateCatalogs} from '../src/smi_review/static/client/i18n.mjs';

export function referencedKeys(source, {internal = false, registryTemplates = false} = {}) {
  const keys = new Set();
  if (registryTemplates) {
    for (const pattern of ['data-i18n="{e(item["label_key"])}"', 'data-i18n="{e(group["label_key"])}"',
      'data-i18n-title="{e(item["help_key"])}"']) source = source.replaceAll(pattern, '');
  }
  for (const match of source.matchAll(/data-i18n(?:-(?:label|title|placeholder))?\s*=\s*["']([^"\']*)["']/g)) keys.add(match[1]);
  const marks = [...source.matchAll(/data-i18n(?:-(?:label|title|placeholder))?\s*=/g)].length;
  const literalMarks = [...source.matchAll(/data-i18n(?:-(?:label|title|placeholder))?\s*=\s*["'][^"']*["']/g)].length;
  if (marks !== literalMarks) throw new Error('Translation markers require quoted literal keys.');
  const assignments = [...source.matchAll(/\.dataset\.i18n(?:Label|Title|Placeholder)?\s*=/g)].length;
  const literalAssignments = [...source.matchAll(/\.dataset\.i18n(?:Label|Title|Placeholder)?\s*=\s*(['"])([^'"\n]+)\1/g)];
  if (assignments !== literalAssignments.length) throw new Error('Dynamic marker keys require a discovered finite map.');
  for (const match of literalAssignments) keys.add(match[2]);
  for (const match of source.matchAll(/(?:\.t|\bt)\s*\(\s*(['"])([^'"\n]+)\1/g)) keys.add(match[2]);
  if (!internal) {
    const literalRemoved = source.replace(/(?:\.t|\bt)\s*\(\s*(['"])[^'"\n]+\1/g, 'translated(');
    if (/(?:\.t|\bt)\s*\(/.test(literalRemoved) || /\.t\b(?!\s*\()/.test(source) || /\[['"]t['"]\]/.test(source)) throw new Error('Declare dynamic translations in the actual finite message map.');
  }
  return [...keys];
}
async function files(directory) {
  const result = [];
  for (const item of await readdir(directory, {withFileTypes: true})) {
    const name = path.join(directory, item.name);
    if (item.isDirectory()) result.push(...await files(name));
    else if (/\.(?:mjs|js|py)$/.test(name)) result.push(name);
  }
  return result;
}
export async function checkClient(root = fileURLToPath(new URL('../', import.meta.url))) {
  const client = path.join(root, 'src/smi_review/static/client');
  const navigation = JSON.parse(await readFile(path.join(client, 'navigation.json'), 'utf8'));
  const used = [...Object.values(ERROR_KEYS), ...Object.values(RETRY_KEYS)];
  for (const destination of [...navigation.groups, ...navigation.destinations]) {
    used.push(destination.label_key);
    if (destination.help_key) used.push(destination.help_key);
    if (catalogs.en[destination.label_key] !== destination.fallback) throw new Error('Navigation fallback and catalog disagree.');
  }
  for (const file of await files(path.join(root, 'src/smi_review'))) {
    if (file.endsWith('catalogs.mjs')) continue;
    const source = await readFile(file, 'utf8');
    used.push(...referencedKeys(source, {internal: file === path.join(client, 'i18n.mjs'), registryTemplates: file === path.join(root, 'src/smi_review/views.py')}));
  }
  validateCatalogs(catalogs, used);
  return {keys: Object.keys(catalogs.en).length, references: used.length};
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const result = await checkClient();
    console.log(`Client catalogs passed: ${result.keys} keys in EN/KO; ${result.references} references checked.`);
  } catch {
    console.error('Client catalog/reference check failed. Check keys, placeholders and finite message maps.');
    process.exitCode = 1;
  }
}
