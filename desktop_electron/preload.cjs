const { contextBridge, ipcRenderer } = require('electron');

if (process.isMainFrame) {
  contextBridge.exposeInMainWorld('anyDesktop', {
    kind: 'electron',
    nativeHeartbeat: true,
    canChooseWorkdir: () => true,
    canChooseAgentFile: () => true,
    ready: callback => callback(),
    getStatus: () => ipcRenderer.invoke('desktop:status'),
    onStatus: callback => {
      const listener = (_event, status) => callback(status);
      ipcRenderer.on('desktop:status', listener);
      return () => ipcRenderer.removeListener('desktop:status', listener);
    },
    retry: () => ipcRenderer.invoke('desktop:retry'),
    openLogs: () => ipcRenderer.invoke('desktop:logs'),
    showDownloadedUpdate: () => ipcRenderer.invoke('desktop:show-downloaded-update'),
    chooseWorkdir: () => ipcRenderer.invoke('desktop:workdir'),
    chooseAgentFile: () => ipcRenderer.invoke('desktop:agent-file'),
    close: () => ipcRenderer.invoke('desktop:close'),
  });
  contextBridge.exposeInMainWorld('__ANY_NATIVE_HEARTBEAT__', true);
}
