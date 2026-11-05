'use strict';
async function request(session,route,body,{timeoutMs}={}){
  const control=['api/desktop/shutdown','api/desktop/ack-interrupted'].includes(route);
  const response=await fetch(session.url+route,{method:body?'POST':'GET',headers:{'X-GeneIn-Session':session.token,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(timeoutMs??(control?5000:body?600000:10000))});
  const text=await response.text();let result;
  try{result=JSON.parse(text);}catch{result={};}
  if(!response.ok){const error=new Error(result.error||`Falha na operação (HTTP ${response.status}).`);error.status=response.status;throw error;}
  return result;
}
async function acknowledge(session,log=()=>{},options={}){
  try{
    const result=await request(session,'api/desktop/ack-interrupted',{},options);
    for(const warning of result.warnings||[])log('Revisão de arquivos: '+warning+'\n');
    return result;
  }catch(error){
    if(error.status===404)return {legacy:true};
    log('O painel continuará aberto; não foi possível reconhecer todos os avisos: '+error.message+'\n');
    return {warnings:[error.message]};
  }
}
async function closeFailedSession(session,log=()=>{},options={}){
  try{await request(session,'api/desktop/shutdown',{},options);}
  catch(error){log('Encerramento após falha de abertura: '+error.message+'\n');}
  finally{session.child.stdin.end();}
}
module.exports={request,acknowledge,closeFailedSession};
