const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  onWindowBlur: (callback) => ipcRenderer.on('window-blur', callback),
  reportViolation: (type, detail) => {
    // Send violation back to Flask via Fetch from the renderer
    console.log(`[SECURITY] Violation: ${type} - ${detail}`);
  }
});

// 5. Disable Copy/Paste/Cut in the DOM
window.addEventListener('copy', (e) => e.preventDefault());
window.addEventListener('cut', (e) => e.preventDefault());
window.addEventListener('paste', (e) => e.preventDefault());

// 6. Disable PrintScreen and Screenshots
window.addEventListener('keyup', (e) => {
  if (e.key === 'PrintScreen') {
    navigator.clipboard.writeText(''); // Clear clipboard immediately
    alert('Screenshots are disabled during the exam.');
  }
});
