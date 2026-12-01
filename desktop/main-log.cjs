// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
const fs=require('node:fs');
const path=require('node:path');
function createMainLog(directory){
  const file=path.join(directory,'main.log');
  fs.mkdirSync(directory,{recursive:true});
  function write(event,details={}){
    try{
      if(fs.existsSync(file)&&fs.statSync(file).size>2*1024*1024)fs.renameSync(file,file+'.previous');
      fs.appendFileSync(file,JSON.stringify({time:new Date().toISOString(),pid:process.pid,event,...details})+'\n','utf8');
    }catch(error){process.stderr.write('Gene-In log: '+error.message+'\n');}
  }
  return {file,write};
}
module.exports={createMainLog};
