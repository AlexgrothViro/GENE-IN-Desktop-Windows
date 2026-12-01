// SPDX-License-Identifier: GPL-3.0-or-later
const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('genein',{
  status:()=>ipcRenderer.invoke('status'),
  prepare:()=>ipcRenderer.invoke('prepare'),
  cancelPrepare:()=>ipcRenderer.invoke('cancel-prepare'),
  stopPanel:()=>ipcRenderer.invoke('stop-panel'),
  backup:()=>ipcRenderer.invoke('backup'),
  open:()=>ipcRenderer.invoke('open'),
  installWsl:()=>ipcRenderer.invoke('install-wsl'),
  importPair:(sample,single=false)=>ipcRenderer.invoke('import',sample,single),
  graph:()=>ipcRenderer.invoke('graph'),
  job:id=>ipcRenderer.invoke('job',id),
  cancel:id=>ipcRenderer.invoke('cancel',id),
  openData:()=>ipcRenderer.invoke('open-data'),
  saveLog:()=>ipcRenderer.invoke('save-log'),
  chooseLocation:()=>ipcRenderer.invoke('choose-location'),
  cleanup:()=>ipcRenderer.invoke('cleanup'),
  installBuilder:()=>ipcRenderer.invoke('install-builder'),
  onLog:callback=>{ipcRenderer.on('setup-log',(_event,text)=>callback(text));}
});
