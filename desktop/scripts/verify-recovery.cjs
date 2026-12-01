// SPDX-License-Identifier: GPL-3.0-or-later
// Explicit read-only-folder fault injection in the synthetic WSL verification profile.
const fs=require('node:fs/promises');
const path=require('node:path');
const {spawn}=require('node:child_process');
const assert=require('node:assert/strict');
const {WslRuntime}=require('../wsl.cjs');
(async()=>{
  const desktop=path.resolve(__dirname,'..');
  const record=JSON.parse(await fs.readFile(path.join(desktop,'generated/fresh-state.json'),'utf8'));
  assert.match(path.basename(record.directory),/^verification-\d+$/);
  const runtime=new WslRuntime(record.directory,path.join(desktop,'generated/source.tar'),path.join(desktop,'linux'),text=>process.stdout.write(text));
  await runtime.load();await runtime.owned();
  await runtime.exec(['flock','-n','/home/genein/work/.desktop.lock','true']);
  const suffix=String(Date.now());
  const setup=`from pathlib import Path
import sys,os,json
data=Path('/home/genein/work/data'); review=data/'import-review'; review.mkdir(exist_ok=True)
previous=review.stat().st_mode & 0o777
legacy=data/'raw'/('.desktop-import-review-test-'+sys.argv[1]); bad=data/'raw'/('.desktop-import-permission-test-'+sys.argv[1])
try:
 review.chmod(0o500); legacy.mkdir(); (legacy/'artificial.fastq.gz').write_bytes(b'artificial-review-storage'); bad.mkdir(); bad.chmod(0)
 write_denied=False; access_denied=False; probe=review/('.write-probe-'+sys.argv[1])
 try: probe.write_bytes(b'probe'); probe.unlink()
 except PermissionError: write_denied=True
 try: list(bad.iterdir())
 except PermissionError: access_denied=True
 print(json.dumps({'previous_mode':previous,'uid':os.geteuid(),'review_mode':review.stat().st_mode & 0o777,'stage_mode':bad.stat().st_mode & 0o777,'review_write_denied':write_denied,'stage_access_denied':access_denied}))
except BaseException:
 review.chmod(previous)
 if bad.exists(): bad.chmod(0o700)
 raise
`;
  const permissions=JSON.parse(await runtime.exec(['python3','-c',setup,suffix]));
  try{
    assert.notEqual(permissions.uid,0);assert.equal(permissions.review_write_denied,true);assert.equal(permissions.stage_access_denied,true);
    await new Promise((resolve,reject)=>{
      const child=spawn(process.execPath,[path.join(__dirname,'verify-electron.cjs'),'--with-runtime'],{windowsHide:true,stdio:'inherit',env:{...process.env,GENEIN_SMOKE_EXPECT_RECOVERY:'1',GENEIN_SMOKE_RECOVERY_TAG:suffix}});
      child.once('error',reject);child.once('close',code=>code===0?resolve():reject(new Error('Falha do ensaio de recuperação: '+code)));
    });
    const result=JSON.parse(await fs.readFile(path.join(desktop,'generated/electron-smoke-latest.json'),'utf8'));
    const stageWarning=result.messages.some(value=>value.detail?.includes('Permission denied'));
    const ackWarning=result.messages.some(value=>value.ack_warning_lines?.some(line=>line.includes('import-review')&&line.includes(suffix)));
    const panel=result.messages.some(value=>value.panel==='PASS'),imported=result.messages.some(value=>value.native_import==='PASS');
    const released=(await runtime.exec(['flock','-n','/home/genein/work/.desktop.lock','printf','LOCK_RELEASED']))==='LOCK_RELEASED';
    assert.ok(stageWarning&&ackWarning&&panel&&imported&&released);
    console.log('RECOVERY_FAULT_VERIFICATION',JSON.stringify({status:'PASS',permissions,panel_opened:panel,native_import:imported,shutdown:released,read_only_review_directory:permissions.review_write_denied,inaccessible_stage:permissions.stage_access_denied,stage_warning_visible:stageWarning,ack_warning_logged:ackWarning}));
  }finally{
    const restore="from pathlib import Path; import sys; data=Path('/home/genein/work/data'); (data/'import-review').chmod(int(sys.argv[2])); (data/'raw'/('.desktop-import-permission-test-'+sys.argv[1])).chmod(0o700)";
    await runtime.exec(['python3','-c',restore,suffix,String(permissions.previous_mode)]);
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
