// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');
const { buildIdentityEntries } = require('../scripts/build-metadata.cjs');

const desktopCommit = '0123456789abcdef0123456789abcdef01234567';
const upstreamCommit = 'abcdef0123456789abcdef0123456789abcdef01';

test('source marker identifies the exact archived desktop snapshot', () => {
  const build = {
    desktop_commit: desktopCommit,
    desktop_version: '0.1.7',
    upstream_commit: upstreamCommit,
  };

  const entries = buildIdentityEntries(desktopCommit, build);

  assert.deepEqual(entries, [
    ['SOURCE_COMMIT', `${desktopCommit}\n`],
    ['DESKTOP_BUILD.json', `${JSON.stringify(build, null, 2)}\n`],
  ]);
  assert.equal(JSON.parse(entries[1][1]).upstream_commit, upstreamCommit);
});

test('source marker refuses an upstream base substituted for the snapshot', () => {
  const build = {
    desktop_commit: desktopCommit,
    desktop_version: '0.1.7',
    upstream_commit: upstreamCommit,
  };

  assert.throws(
    () => buildIdentityEntries(upstreamCommit, build),
    /desktop_commit must identify the archived source snapshot/,
  );
});
