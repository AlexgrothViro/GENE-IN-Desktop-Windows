// SPDX-License-Identifier: GPL-3.0-or-later
const {createHash}=require('node:crypto');
function environmentIdentity(files,baseCommit,recipeVersion=1){
  if(!Number.isSafeInteger(recipeVersion)||recipeVersion<1)throw new Error('Versão da receita de ambiente inválida.');
  const hash=createHash('sha256').update('genein-environment-v2\0'+baseCommit+'\0recipe:'+recipeVersion+'\0');
  for(const name of Object.keys(files).sort()){
    const body=Buffer.from(files[name]);hash.update(name+'\0'+body.length+'\0').update(body);
  }
  return hash.digest('hex');
}
const recipeSources=['desktop/linux/prepare.sh','desktop/linux/preflight.py','bundle/install_wsl.sh','bundle/install_environment.sh','bundle/verify_environment.py'];
function verifyRecipe(recipe,read){
  for(const name of recipeSources){
    const actual=createHash('sha256').update(read(name)).digest('hex');
    if(recipe.sources?.[name]!==actual)throw new Error('Receita alterada sem reconhecimento: '+name+'. Confira a mudança, atualize o hash e incremente version se a instalação/validação das dependências mudou.');
  }
}
module.exports={environmentIdentity,verifyRecipe,recipeSources};
