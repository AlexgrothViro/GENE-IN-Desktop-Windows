'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const root = path.resolve(__dirname, '../..');
const output = path.join(root, 'desktop/generated');
fs.mkdirSync(output, {recursive:true});
// Explicit directories exclude caches, samples, local config, results and credentials.
const entries = ['scripts','src','config','dashboard','bundle','docs','Makefile','pyproject.toml',
  'environment.yml','environment.lock.yml','environment.linux-64.explicit.txt','requirements.lock.txt',
  'LICENSE','THIRD_PARTY_NOTICES.md','VERSION','RELEASE.json','README.md','desktop/BASE.json',
  'desktop/linux'];
execFileSync('tar', ['--exclude=__pycache__','--exclude=*.pyc','--exclude=bundle/cache',
  '--exclude=config/picornavirus.env','--exclude=config.env',
  '--exclude=docs/desenvolvimento/desktop/CANDIDATO.json',
  '-cf', path.join(output,'source.tar'), '-C', root, ...entries]);
// Core is byte-for-byte upstream; stamp its identity even without .git in WSL.
fs.writeFileSync(path.join(output,'SOURCE_COMMIT'),require('../BASE.json').commit+'\n');
execFileSync('tar',['-rf',path.join(output,'source.tar'),'-C',output,'SOURCE_COMMIT']);
console.log('Source archive prepared. No data, environments or .git included.');
