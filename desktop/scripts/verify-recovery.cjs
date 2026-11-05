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
  const setup="from pathlib import Path; import sys; data=Path('/home/genein/work/data'); review=data/'import-review'; review.mkdir(exist_ok=True); print(review.stat().st_mode & 0o777); review.chmod(0o500); legacy=data/'raw'/('.desktop-import-review-test-'+sys.argv[1]); legacy.mkdir(); (legacy/'artificial.fastq.gz').write_bytes(b'artificial-review-storage'); bad=data/'raw'/('.desktop-import-permission-test-'+sys.argv[1]); bad.mkdir(); bad.chmod(0)";
  const previousMode=await runtime.exec(['python3','-c',setup,suffix]);
  try{
    await new Promise((resolve,reject)=>{
      const child=spawn(process.execPath,[path.join(__dirname,'verify-electron.cjs'),'--with-runtime'],{windowsHide:true,stdio:'inherit',env:{...process.env,GENEIN_SMOKE_EXPECT_RECOVERY:'1'}});
      child.once('error',reject);child.once('close',code=>code===0?resolve():reject(new Error('Falha do ensaio de recuperação: '+code)));
    });
    const result=JSON.parse(await fs.readFile(path.join(desktop,'generated/electron-smoke-latest.json'),'utf8'));
    assert.ok(result.messages.some(value=>value.detail?.includes('Permission denied')));
    await runtime.exec(['flock','-n','/home/genein/work/.desktop.lock','true']);
    console.log('RECOVERY_FAULT_VERIFICATION',JSON.stringify({status:'PASS',panel_opened:true,native_import:true,shutdown:true,read_only_review_directory:true,inaccessible_stage:true,warnings_visible:true}));
  }finally{
    const restore="from pathlib import Path; import sys; data=Path('/home/genein/work/data'); (data/'import-review').chmod(int(sys.argv[2])); (data/'raw'/('.desktop-import-permission-test-'+sys.argv[1])).chmod(0o700)";
    await runtime.exec(['python3','-c',restore,suffix,previousMode]);
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
