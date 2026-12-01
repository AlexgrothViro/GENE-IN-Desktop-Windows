// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const {createHash}=require('node:crypto');
const {append}=require('../tar-utils.cjs');
const {environmentIdentity,verifyRecipe}=require('../build-identity.cjs');
const {buildIdentityEntries}=require('./build-metadata.cjs');
const root=path.resolve(__dirname,'../..');
const git=(...args)=>execFileSync('git',['-C',root,...args],{maxBuffer:64*1024*1024});
if(git('status','--porcelain','--untracked-files=no').toString().trim())throw new Error('Construa somente de um commit limpo. Registre as correções antes de gerar o instalador.');
const commit=git('rev-parse','HEAD').toString().trim();
const epoch=Number(git('show','-s','--format=%ct','HEAD').toString().trim());
const version=JSON.parse(git('show','HEAD:desktop/package.json')).version;
const base=JSON.parse(git('show','HEAD:desktop/BASE.json'));
const entries=['scripts','src','config','dashboard','bundle','docs','Makefile','pyproject.toml',
  'environment.yml','environment.lock.yml','environment.linux-64.explicit.txt','requirements.lock.txt',
  'LICENSE','THIRD_PARTY_NOTICES.md','VERSION','RELEASE.json','README.md','desktop/BASE.json','desktop/environment-recipe.json','desktop/linux',
  // Optional Builder assembler: vendored source plus the lock of its separate environment.
  'third_party'];
// Development records stay in Git, as in the upstream release.
let archive=git('archive','--format=tar','HEAD','--',...entries,':(exclude)docs/desenvolvimento');
const locks={};
for(const name of ['environment.linux-64.explicit.txt','requirements.lock.txt','pyproject.toml'])locks[name]=git('show','HEAD:'+name);
const recipe=JSON.parse(git('show','HEAD:desktop/environment-recipe.json'));
verifyRecipe(recipe,name=>git('show','HEAD:'+name));
const build={desktop_commit:commit,desktop_version:version,upstream_commit:base.commit,epoch,environment_id:environmentIdentity(locks,base.commit,recipe.version),environment_recipe_version:recipe.version,data_schema:1,session_protocol:2};
archive=append(archive,buildIdentityEntries(commit,build),epoch);
const output=path.join(root,'desktop/generated');fs.mkdirSync(output,{recursive:true});
fs.writeFileSync(path.join(output,'source.tar'),archive);
const record={...build,source_archive_sha256:createHash('sha256').update(archive).digest('hex')};
fs.writeFileSync(path.join(output,'build.json'),JSON.stringify(record,null,2)+'\n');
console.log('Fonte exclusivamente do Git:',commit,record.source_archive_sha256);
