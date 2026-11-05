const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('genein',{
  status:()=>ipcRenderer.invoke('status'),
  prepare:()=>ipcRenderer.invoke('prepare'),
  open:()=>ipcRenderer.invoke('open'),
  installWsl:()=>ipcRenderer.invoke('install-wsl'),
  importPair:sample=>ipcRenderer.invoke('import',sample),
  graph:()=>ipcRenderer.invoke('graph'),
  job:id=>ipcRenderer.invoke('job',id),
  openData:()=>ipcRenderer.invoke('open-data'),
  saveLog:()=>ipcRenderer.invoke('save-log'),
  onLog:callback=>{ipcRenderer.on('setup-log',(_event,text)=>callback(text));}
});
