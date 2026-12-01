// SPDX-License-Identifier: GPL-3.0-or-later
const path=require('node:path');
const assert=require('node:assert/strict');
const {WslRuntime}=require('../wsl.cjs');
const runtime=new WslRuntime(require('../locations.cjs').runtimeDir(),path.resolve(__dirname,'../generated/source.tar'),path.resolve(__dirname,'../linux'));
(async()=>{
  await runtime.load();
  const backend=await runtime.launch();
  try {
    const denied=await fetch(backend.url+'api/desktop/health');assert.equal(denied.status,403);
    for(const route of ['', 'api/desktop/health','api/preflight','api/history','api/config/environment']) {
      const response=await fetch(backend.url+route,{headers:{'X-GeneIn-Session':backend.token}});
      const content=await response.text();
      assert.equal(response.status,200,route+': '+content);
      if(route==='api/preflight')assert.equal(JSON.parse(content).ok,true,content);
      console.log('PASS',route||'dashboard');
    }
    const foreign=await fetch(backend.url+'api/desktop/health',{headers:{'X-GeneIn-Session':backend.token,Origin:'https://untrusted.invalid'}});assert.equal(foreign.status,403);
  } finally {
    const response=await fetch(backend.url+'api/desktop/shutdown',{method:'POST',headers:{'X-GeneIn-Session':backend.token}});
    assert.equal(response.status,200);
    await new Promise(resolve=>backend.child.once('close',resolve));
  }
  console.log('PASS authenticated startup, rejection and shutdown; no scientific processing');
})().catch(error=>{console.error(error);process.exitCode=1;});
