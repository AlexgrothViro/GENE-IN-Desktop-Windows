// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('geneinFiles', {
  pickEvidenceFile: kind => ipcRenderer.invoke('pick-evidence-file', kind),
  showSetup: () => ipcRenderer.invoke('dashboard-show-setup'),
});
