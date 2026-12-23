const { app, BrowserWindow, globalShortcut, ipcMain, screen } = require('electron');
const path = require('path');

let mainWindow;

function createWindow() {
  // 1. Detect Multiple Monitors (Security Violation)
  const displays = screen.getAllDisplays();
  if (displays.length > 1) {
    console.log("CRITICAL: Multiple monitors detected. Exam blocked.");
    // In a real app, show a 'Disconnect other monitors' message
  }

  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    fullscreen: true, // ENABLED for production security
    kiosk: true,      // ENABLED for production security
    alwaysOnTop: true, // ENABLED for production security
    frame: false,       // DISABLED for production security
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      devTools: false // DISABLED for production security
    }
  });

  // Load the Flask App
  mainWindow.loadURL('http://localhost:5000');

  // 2. Disable Right Click
  mainWindow.webContents.on('context-menu', (e) => e.preventDefault());

  // 3. Prevent DevTools
  mainWindow.webContents.on('devtools-opened', () => {
    mainWindow.webContents.closeDevTools();
  });

  // 4. Block OS Shortcuts
  globalShortcut.register('CommandOrControl+Shift+I', () => false);
  globalShortcut.register('Alt+Tab', () => false);
  globalShortcut.register('CommandOrControl+R', () => false);
  globalShortcut.register('F5', () => false);

  mainWindow.on('blur', () => {
    // Notify Flask server of window focus loss
    mainWindow.webContents.send('window-blur');
    // Aggressive Re-focus: ENABLED for production security
    setTimeout(() => {
      if (mainWindow) mainWindow.focus();
    }, 100);
  });

  mainWindow.on('closed', function () {
    mainWindow = null;
  });
}

app.on('ready', createWindow);

app.on('window-all-closed', function () {
  if (process.platform !== 'darwin') app.quit();
});

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
});
