// Developer verification of the same preparation code called by the graphical app.
const path=require('node:path');
const {WslRuntime}=require('../wsl.cjs');
const runtime=new WslRuntime(path.join(process.env.APPDATA,'Gene-In Desktop','runtime'),path.resolve(__dirname,'../generated/source.tar'),path.resolve(__dirname,'../linux'),text=>process.stdout.write(text));
(async()=>{await runtime.load();await runtime.prepare();console.log(JSON.stringify(await runtime.status()));})().catch(error=>{console.error(error.message);process.exitCode=1;});
