// Faqat iHujjat jarayonlari. Token bu yerda yo'q: u secrets/ihujjat.env ichida.
const path = require("path");
const app = (name, file) => ({
  name,
  script: path.join(__dirname, "run.sh"),
  args: file,
  interpreter: "bash",
  cwd: __dirname,
  autorestart: true,
  restart_delay: 5000,
  max_restarts: 1000,
  max_memory_restart: "400M",
  out_file: path.join(__dirname, "logs", name + ".out.log"),
  error_file: path.join(__dirname, "logs", name + ".err.log"),
});
module.exports = {
  apps: [
    app("ihujjat-mini", "mini_server.py"),
    app("ihujjat-bot", "run_local.py"),
    app("ihujjat-monitor", "monitor.py"),
  ],
};
