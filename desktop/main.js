const { app, BrowserWindow, dialog } = require("electron");
const { spawn } = require("child_process");
const path = require("path");
const fs = require("fs");
const http = require("http");

let mainWindow = null;
let backendProcess = null;
const BACKEND_PORT = process.env.ULTRON_PORT || "8765";
const BACKEND_HEALTH_URL = `http://127.0.0.1:${BACKEND_PORT}/api/v1/health`;

function waitForBackend(timeoutMs = 20000) {
  const start = Date.now();
  return new Promise((resolve, reject) => {
    const check = () => {
      const req = http.get(BACKEND_HEALTH_URL, (res) => {
        res.resume();
        if (res.statusCode === 200) {
          resolve(true);
        } else {
          retry();
        }
      });
      req.on("error", retry);
      req.setTimeout(2000, () => {
        req.destroy();
        retry();
      });
    };
    const retry = () => {
      if (Date.now() - start > timeoutMs) {
        reject(new Error("Backend did not respond within 20s timeout."));
      } else {
        setTimeout(check, 400);
      }
    };
    check();
  });
}

function startBackend() {
  const userDataDir = path.join(app.getPath("userData"), "data");
  fs.mkdirSync(userDataDir, { recursive: true });

  const env = {
    ...process.env,
    ULTRON_DATA_DIR: userDataDir,
    ULTRON_DB_PATH: path.join(userDataDir, "ultron.db"),
    ULTRON_WORKSPACE_DIR: path.join(userDataDir, "workspace"),
    ULTRON_PORT: BACKEND_PORT,
    ULTRON_HOST: "127.0.0.1",
  };

  if (app.isPackaged) {
    const backendExe = path.join(process.resourcesPath, "backend", "ultron-backend.exe");
    if (!fs.existsSync(backendExe)) {
      dialog.showErrorBox("ULTRON AI Backend Missing", `Expected backend executable at:\n${backendExe}`);
      return;
    }
    backendProcess = spawn(backendExe, [], { windowsHide: true, env });
  } else {
    const backendDir = path.join(__dirname, "..", "backend");
    const pythonExe =
      process.platform === "win32"
        ? path.join(backendDir, ".venv", "Scripts", "python.exe")
        : path.join(backendDir, ".venv", "bin", "python");
    backendProcess = spawn(pythonExe, ["run_backend.py"], {
      cwd: backendDir,
      windowsHide: true,
      env,
    });
  }

  backendProcess.on("error", (err) => {
    dialog.showErrorBox("ULTRON AI Backend Error", `Failed to start local backend:\n${err.message}`);
  });
}

function stopBackend() {
  if (!backendProcess || backendProcess.killed) return;
  const pid = backendProcess.pid;
  backendProcess = null;
  if (!pid) return;
  try {
    if (process.platform === "win32") {
      spawn("taskkill", ["/pid", String(pid), "/T", "/F"], { windowsHide: true });
    } else {
      process.kill(pid, "SIGTERM");
    }
  } catch {
    // Process may already have exited
  }
}

async function createWindow() {
  const iconPath = path.join(__dirname, "assets", process.platform === "win32" ? "ultron.ico" : "ultron.png");
  mainWindow = new BrowserWindow({
    width: 1360,
    height: 860,
    minWidth: 960,
    minHeight: 640,
    backgroundColor: "#08090C",
    title: "ULTRON AI",
    icon: fs.existsSync(iconPath) ? iconPath : undefined,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  startBackend();
  try {
    await waitForBackend();
  } catch (err) {
    dialog.showErrorBox("ULTRON AI Startup Warning", `Backend health check timed out:\n${err.message}`);
  }

  if (app.isPackaged) {
    const rendererIndex = path.join(__dirname, "renderer", "index.html");
    const fallbackIndex = path.join(__dirname, "..", "frontend", "dist", "index.html");
    await mainWindow.loadFile(fs.existsSync(rendererIndex) ? rendererIndex : fallbackIndex);
  } else {
    await mainWindow.loadURL(process.env.ULTRON_UI_URL || "http://127.0.0.1:5173");
  }

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

app.whenReady().then(createWindow);

app.on("window-all-closed", () => {
  stopBackend();
  if (process.platform !== "darwin") app.quit();
});

app.on("before-quit", stopBackend);
