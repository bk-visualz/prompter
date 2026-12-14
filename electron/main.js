const { app, BrowserWindow, screen, session, desktopCapturer, ipcMain, Menu, shell, systemPreferences, dialog } = require('electron');
const path = require('path');

if (!app.requestSingleInstanceLock()) app.quit();

let control = null, display = null;

function externalDisplay() {
  const primary = screen.getPrimaryDisplay();
  return screen.getAllDisplays().find(d => d.id !== primary.id) || null;
}

function sendDisplayToExternal() {
  if (!display || display.isDestroyed()) return;
  const ext = externalDisplay();
  if (!ext) {
    dialog.showMessageBox(control, { type: 'info', message: 'No second screen found', detail: 'Connect the iPad (Sidecar over the cable) and try again. You can also drag the display window there yourself and press F.' });
    return;
  }
  const go = () => { display.setBounds(ext.bounds); display.setFullScreen(true); };
  if (display.isFullScreen()) { display.once('leave-full-screen', go); display.setFullScreen(false); } else go();
}

function createControl() {
  control = new BrowserWindow({
    width: 1400, height: 880, minWidth: 1000, minHeight: 640,
    title: 'Prompter', backgroundColor: '#0e1014', show: false,
    webPreferences: { backgroundThrottling: false, contextIsolation: true }
  });
  control.once('ready-to-show', () => control.show());
  control.loadFile(path.join(__dirname, 'prompter.html'));

  control.webContents.setWindowOpenHandler(({ url }) => {
    if (url.includes('#talent')) {
      const area = (externalDisplay() || screen.getPrimaryDisplay()).workArea;
      return {
        action: 'allow',
        overrideBrowserWindowOptions: {
          x: area.x + 40, y: area.y + 40,
          width: Math.min(1024, area.width - 80), height: Math.min(768, area.height - 80),
          title: 'Prompter — Display', backgroundColor: '#000000',
          webPreferences: { backgroundThrottling: false }
        }
      };
    }
    shell.openExternal(url);
    return { action: 'deny' };
  });

  control.webContents.on('did-create-window', win => {
    display = win;
    win.on('closed', () => { display = null; });
    // Put the prompter straight onto the iPad, fullscreen, when it's connected.
    if (externalDisplay()) win.once('ready-to-show', () => sendDisplayToExternal());
    setTimeout(() => { if (externalDisplay() && win && !win.isDestroyed() && !win.isFullScreen()) sendDisplayToExternal(); }, 800);
  });

  control.on('close', e => {
    if (triggersReset) return;
    e.preventDefault(); triggersReset = true;
    Promise.race([control.webContents.executeJavaScript('window.__resetTriggers ? window.__resetTriggers() : null', true), new Promise(r => setTimeout(r, 400))])
      .catch(() => {}).finally(() => { if (control && !control.isDestroyed()) control.destroy(); });
  });
  control.on('closed', () => { control = null; app.quit(); });
}

/* ---------- window picker for Live window blocks ---------- */
let pickerResolve = null, pickerList = [];
function pickSource(list) {
  return new Promise(resolve => {
    pickerList = list; pickerResolve = resolve;
    const win = new BrowserWindow({
      parent: control, modal: true, width: 820, height: 600, title: 'Choose a window to show',
      backgroundColor: '#0e1014', resizable: true,
      webPreferences: { preload: path.join(__dirname, 'picker-preload.js'), contextIsolation: true }
    });
    win.removeMenu && win.removeMenu();
    win.loadFile(path.join(__dirname, 'picker.html'));
    win.on('closed', () => { if (pickerResolve) { pickerResolve(null); pickerResolve = null; } });
    ipcMain.removeAllListeners('picker:choose');
    ipcMain.once('picker:choose', (_e, id) => { const r = pickerResolve; pickerResolve = null; r && r(id); if (!win.isDestroyed()) win.close(); });
  });
}
ipcMain.handle('picker:list', () => pickerList);

function screenAccessOK() {
  if (process.platform !== 'darwin') return true;
  const st = systemPreferences.getMediaAccessStatus('screen');
  return st === 'granted' || st === 'not-determined';
}

function setupCapture() {
  session.defaultSession.setDisplayMediaRequestHandler(async (_req, callback) => {
    try {
      if (!screenAccessOK()) {
        const r = await dialog.showMessageBox(control, {
          type: 'warning', buttons: ['Open System Settings', 'Cancel'], defaultId: 0,
          message: 'Prompter needs Screen Recording permission',
          detail: 'Turn on Prompter under Privacy & Security → Screen & System Audio Recording, then quit and reopen Prompter.'
        });
        if (r.response === 0) shell.openExternal('x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture');
        return callback({});
      }
      const sources = await desktopCapturer.getSources({ types: ['window', 'screen'], thumbnailSize: { width: 360, height: 225 } });
      const usable = sources.filter(s => !/^Prompter/.test(s.name));
      const list = usable.map(s => ({ id: s.id, name: s.name, screen: s.id.startsWith('screen'), thumb: s.thumbnail.isEmpty() ? '' : s.thumbnail.toDataURL() }));
      const id = await pickSource(list);
      const src = usable.find(s => s.id === id);
      callback(src ? { video: src } : {});
    } catch (e) {
      console.error(e);
      callback({});
    }
  }, { useSystemPicker: true }); // macOS 15+: use Apple's own picker; older macOS falls back to the picker above
}

/* ---------- DualSense over HID (adaptive triggers) ---------- */
const SONY = 0x054c;
function setupHID() {
  const ses = session.defaultSession;
  // Let the page talk to Sony controllers without a browser-style chooser.
  ses.setDevicePermissionHandler(d => d.deviceType === 'hid' && d.device && d.device.vendorId === SONY);
  ses.on('select-hid-device', (event, details, callback) => {
    event.preventDefault();
    const d = details.deviceList.find(x => x.vendorId === SONY);
    callback(d ? d.deviceId : '');
  });
}

/* ---------- menu ---------- */
function buildMenu() {
  const isMac = process.platform === 'darwin';
  const template = [
    ...(isMac ? [{ role: 'appMenu' }] : []),
    { role: 'fileMenu' },
    { role: 'editMenu' },
    {
      label: 'Display',
      submenu: [
        { label: 'Open Prompter Window', accelerator: 'CmdOrCtrl+Shift+O', click: () => control && control.webContents.executeJavaScript('typeof openTalent==="function"&&openTalent()', true) },
        { label: 'Send Prompter Window to iPad', accelerator: 'CmdOrCtrl+Shift+D', click: sendDisplayToExternal },
        { label: 'Toggle Prompter Fullscreen', accelerator: 'CmdOrCtrl+Shift+F', click: () => display && !display.isDestroyed() && display.setFullScreen(!display.isFullScreen()) }
      ]
    },
    {
      label: 'View',
      submenu: [{ role: 'reload' }, { role: 'toggleDevTools' }, { type: 'separator' }, { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' }]
    },
    { role: 'windowMenu' }
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

app.on('second-instance', () => { if (control) { if (control.isMinimized()) control.restore(); control.focus(); } });
app.whenReady().then(() => {
  buildMenu();
  setupCapture();
  setupHID();
  createControl();
  screen.on('display-added', () => { if (display && !display.isDestroyed() && !display.isFullScreen()) setTimeout(sendDisplayToExternal, 1000); });
});
// Put the trigger motors back to normal before quitting.
let triggersReset = false;
app.on('before-quit', e => {
  if (triggersReset || !control || control.isDestroyed()) return;
  e.preventDefault();
  triggersReset = true;
  const done = () => app.quit();
  Promise.race([
    control.webContents.executeJavaScript('window.__resetTriggers ? window.__resetTriggers() : null', true),
    new Promise(r => setTimeout(r, 400))
  ]).catch(() => {}).finally(done);
});
app.on('window-all-closed', () => app.quit());
