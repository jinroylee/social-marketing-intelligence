import assert from 'node:assert/strict';
import {mkdtemp, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {documentFromHtml} from './elements.mjs';

const [origin, taskId] = process.argv.slice(2);
const directory = await mkdtemp(path.join(tmpdir(), 'smi-task-coverage-'));
try {
  for (const name of ['catalogs', 'i18n', 'registry']) {
    const response = await fetch(`${origin}/static/client/${name}.mjs`);
    assert.equal(response.status, 200);
    await writeFile(path.join(directory, `${name}.mjs`), await response.text());
  }
  const {createI18n, applyLocale} = await import(pathToFileURL(path.join(directory, 'i18n.mjs')));
  const {catalogs} = await import(pathToFileURL(path.join(directory, 'catalogs.mjs')));
  const response = await fetch(`${origin}/tasks/${taskId}`);
  assert.equal(response.status, 200);
  const root = documentFromHtml(await response.text());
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
