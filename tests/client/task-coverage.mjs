import assert from 'node:assert/strict';
import {mkdtemp, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
import {documentFromHtml} from './elements.mjs';

const [origin, taskId] = process.argv.slice(2);
const directory = await mkdtemp(path.join(tmpdir(), 'smi-task-coverage-'));
try {
  for (const name of ['api', 'catalogs', 'i18n', 'freshness', 'registry']) {
    const response = await fetch(`${origin}/static/client/${name}.mjs`);
    assert.equal(response.status, 200);
    await writeFile(path.join(directory, `${name}.mjs`), await response.text());
  }
  const {createI18n, applyLocale} = await import(pathToFileURL(path.join(directory, 'i18n.mjs')));
  const {catalogs} = await import(pathToFileURL(path.join(directory, 'catalogs.mjs')));
  const response = await fetch(`${origin}/api/v1/tasks/${taskId}`);
  assert.equal(response.status, 200);
  // S13: the task screen T1 renders the task page; tasks-http.mjs runs it over the same server and reports its elements.
  const output = execFileSync(process.execPath, [fileURLToPath(new URL('./tasks-http.mjs', import.meta.url)), origin, `/tasks/${taskId}`], {encoding: 'utf8', input: ''});
  const report = JSON.parse(output.trim().split('\n').at(-1).replace(/^REPORT /, ''));
  const escape = text => String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const root = documentFromHtml(report.elements.map(node => `<${node.tag}${Object.entries(node.attrs).map(([name, value]) => ` ${name}="${escape(value)}"`).join('')}>${escape(node.own)}</${node.tag}>`).join(''));
  const labels = root.querySelectorAll('[data-i18n]').filter(element => element.dataset.i18n.startsWith('task.interpretation.'));
  assert.equal(labels.length, 8);
  const original = [...labels];
  const translator = createI18n();
  for (const locale of ['en', 'ko', 'en']) {
    translator.set(locale); applyLocale(root, translator);
    assert.deepEqual(labels, original);
    for (const label of labels) assert.equal(label.textContent, catalogs[locale][label.dataset.i18n]);
    assert.equal(root.querySelector('[data-i18n="task.interpretation.prepared"]').textContent,
      locale === 'ko' ? '캡션 해석 준비 완료' : 'Caption interpretation prepared');
  }
  console.log('HTTP-fed task coverage labels passed EN/KO/EN with stable element identity.');
} finally { await rm(directory, {recursive: true, force: true}); }
