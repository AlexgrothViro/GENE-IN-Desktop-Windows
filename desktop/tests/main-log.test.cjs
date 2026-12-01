// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {createMainLog}=require('../main-log.cjs');
test('startup and protocol exceptions survive process restart and rotation',()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'genein-log-'));
  try{
    const logger=createMainLog(dir);logger.write('startup',{packaged:true});
    createMainLog(dir).write('protocol-failed',{error:'ENOENT: missing setup.html'});
    const records=fs.readFileSync(logger.file,'utf8').trim().split('\n').map(JSON.parse);
    assert.deepEqual(records.map(record=>record.event),['startup','protocol-failed']);
    assert.match(records[1].error,/ENOENT/);
    fs.writeFileSync(logger.file,'x'.repeat(2*1024*1024+1));logger.write('did-fail-load',{errorCode:-2});
    assert.ok(fs.statSync(logger.file+'.previous').size>2*1024*1024);
    assert.equal(JSON.parse(fs.readFileSync(logger.file,'utf8')).errorCode,-2);
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
});
