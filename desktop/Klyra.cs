using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Threading;

class Klyra {
  [STAThread]
  static int Main() {
    bool first;
    using (var guard = new Mutex(true, @"Local\KlyraBusinessWindows", out first)) {
      if (!first) {
        MessageBox.Show("Klyra allaqachon ochilgan.", "Klyra Business");
        return 0;
      }
      try {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        var info = new ProcessStartInfo(Path.Combine(root, @"python\python.exe"), "-m backend.launch");
        info.UseShellExecute = false;
        info.CreateNoWindow = true;
        info.WorkingDirectory = Path.Combine(root,"app");
        var env = info.EnvironmentVariables;
        env["PYTHONUTF8"] = "1";
        env["KLYRA_PORTABLE"] = "1";
        env["KLYRA_OFFLINE"] = "1";
        env["ALLOW_LAN"] = "0";
        env["KLYRA_NO_CAMERA"] = "1";
        env["DATABASE_URL"] = "";
        if (String.IsNullOrEmpty(env["KLYRA_STATE"])) {
          env["KLYRA_STATE"] = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Klyra","Business");
        }
        using (var worker = Process.Start(info)) {
          worker.WaitForExit();
          if (worker.ExitCode != 0) throw new Exception("Klyra ishlamadi. ZIP faylni toʻliq chiqaring va qaytadan oching.");
        }
        return 0;
      } catch(Exception error) {
        MessageBox.Show(error.Message, "Klyra Business", MessageBoxButtons.OK, MessageBoxIcon.Error);
        return 1;
      }
    }
  }
}
