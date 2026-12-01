// SPDX-License-Identifier: GPL-3.0-or-later
// Developer verification of the same preparation code called by the graphical app.
const path=require('node:path');
const {WslRuntime}=require('../wsl.cjs');
const runtime=new WslRuntime(require('../locations.cjs').runtimeDir(),path.resolve(__dirname,'../generated/source.tar'),path.resolve(__dirname,'../linux'),text=>process.stdout.write(text));
(async()=>{await runtime.load();await runtime.prepare();console.log(JSON.stringify(await runtime.status()));})().catch(error=>{console.error(error.message);process.exitCode=1;});
