// The template for OpenTofu in the examples is the user data of the portal with five placeholders,
// the test keeps both the same script
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const SETTINGS = {
  PORTAL_DB_HOST: 'db_host',
  PORTAL_DB_SECRET: 'db_secret',
  PORTAL_BUCKET: 'bucket',
  PORTAL_EVENTS_TABLE: 'events_table',
  PORTAL_LANG: 'lang',
};

const read = (file) => readFileSync(file, 'utf8').replace(/\r\n/g, '\n');

test('the template of the launch template is the user data of the portal', () => {
  // OpenTofu reads ${ as a placeholder, the script's own ${ becomes $${
  // A function as replacement, because a string would read $$ as one dollar sign
  let expected = read('apps/portal/deploy/user-data.sh').replaceAll('${', () => '$${');
  for (const [name, variable] of Object.entries(SETTINGS)) {
    const empty = `\n${name}=""\n`;
    assert.ok(expected.includes(empty), `${name} is empty in the user data`);
    expected = expected.replace(empty, () => `\n${name}="\${${variable}}"\n`);
  }
  assert.equal(read('examples/tofu/modules/app/user-data.sh.tftpl'), expected);
});
