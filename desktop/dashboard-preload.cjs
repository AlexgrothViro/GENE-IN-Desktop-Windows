'use strict';
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('geneinFiles', {
  pickEvidenceFile: kind => ipcRenderer.invoke('pick-evidence-file', kind),
});
