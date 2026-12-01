// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
const fs=require('node:fs');
const path=require('node:path');
function userDataDir(env=process.env){
  if(!env.LOCALAPPDATA)throw new Error('O Windows não informou a pasta local de dados.');
  return path.join(env.LOCALAPPDATA,'Gene-In Desktop');
}
function runtimeDir(env=process.env,exists=fs.existsSync){
  const local=path.join(userDataDir(env),'runtime');
  const legacy=env.APPDATA&&path.join(env.APPDATA,'Gene-In Desktop','runtime');
  if(!exists(path.join(local,'runtime.json'))&&legacy&&
    ['runtime.json','runtime.json.bak'].some(name=>exists(path.join(legacy,name))))return legacy;
  return local;
}
function windowsScript(resources,dirname,packaged){return path.join(packaged?resources:dirname,'windows','enable-wsl.ps1');}
module.exports={userDataDir,runtimeDir,windowsScript};
