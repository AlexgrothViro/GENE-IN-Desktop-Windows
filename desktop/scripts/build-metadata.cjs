// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';

const COMMIT = /^[0-9a-f]{40}$/;

function buildIdentityEntries(sourceCommit, build) {
  if (typeof sourceCommit !== 'string' || !COMMIT.test(sourceCommit)) {
    throw new TypeError('sourceCommit must be a full lowercase Git commit SHA');
  }
  if (!build || typeof build !== 'object' || Array.isArray(build)) {
    throw new TypeError('build metadata must be an object');
  }
  if (build.desktop_commit !== sourceCommit) {
    throw new Error('desktop_commit must identify the archived source snapshot');
  }
  if (typeof build.upstream_commit !== 'string' || !COMMIT.test(build.upstream_commit)) {
    throw new TypeError('upstream_commit must be a full lowercase Git commit SHA');
  }
  return [
    ['SOURCE_COMMIT', `${sourceCommit}\n`],
    ['DESKTOP_BUILD.json', `${JSON.stringify(build, null, 2)}\n`],
  ];
}

module.exports = { buildIdentityEntries };
