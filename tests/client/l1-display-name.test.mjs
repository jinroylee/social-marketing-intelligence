/** L1 AC7: `profile_username` is the display name of an account in the two catalogs. The texts beside it stay. */
import assert from 'node:assert/strict';
import test from 'node:test';
import {catalogs} from '../../src/smi_review/static/client/catalogs.mjs';

const NAME = {en: 'Account display name', ko: '계정 표시 이름'};
const BESIDE = {
  en: {'conversation.sourceField.handle': 'Account handle', 'graph.sourceField.handle': 'Account user name', 'graph.sourceField.nickname': 'Account display name'},
  ko: {'graph.sourceField.handle': '계정 사용자 이름', 'graph.sourceField.nickname': '계정 표시 이름', 'conversation.sourceField.nickname': '계정 표시 이름'},
};

test('E42 the source field profile_username has the text of a display name', () => {
  for (const locale of ['en', 'ko']) {
    for (const scope of ['conversation', 'graph']) assert.equal(catalogs[locale][`${scope}.sourceField.profile_username`], NAME[locale]);
    for (const [key, text] of Object.entries(BESIDE[locale])) assert.equal(catalogs[locale][key], text, key);
  }
});
