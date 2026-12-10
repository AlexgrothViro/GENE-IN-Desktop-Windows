// SPDX-License-Identifier: GPL-3.0-or-later
// The packaged source.tar must carry the optional Gene-In Builder: without it the
// "Instalar montador Gene-In Builder…" button fails on the user's machine (achado #27).
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const {verifySourceArchive,tarFiles}=require('../scripts/source-archive.cjs');
const root=path.resolve(__dirname,'../..');
const archive=(...entries)=>execFileSync('git',['-C',root,'archive','--format=tar','HEAD','--',...entries],{maxBuffer:256*1024*1024});
const FULL=['scripts','third_party','desktop/linux'];

test('the archive of this commit carries the Builder source, its lock and installer',()=>{
  const result=verifySourceArchive(archive(...FULL));
  assert.match(result.builderVersion,/^\d+\.\d+\.\d+/);
  assert.match(result.builderCommit,/^[a-f0-9]{40}$/);
  assert.ok(tarFiles(archive(...FULL)).has('third_party/genein-builder/src/genein_builder/__init__.py'));
});

test('an archive without the Builder is refused with a clear message',()=>{
  assert.throws(()=>verifySourceArchive(archive('scripts','desktop/linux')),/Gene-In Builder.*third_party\/genein-builder/s);
  assert.throws(()=>verifySourceArchive(archive('scripts','third_party/genein-builder')),/builder-env\.linux-64\.explicit\.txt/);
});

test('verify-package checks source.tar with the same function',()=>{
  const script=fs.readFileSync(path.join(__dirname,'../scripts/verify-package.cjs'),'utf8');
  assert.match(script,/verifySourceArchive\(fs\.readFileSync\(path\.join\(resources,'source\.tar'\)\)\)/);
});
