using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class AgentPortfolioTrackerLauncher
{
    [STAThread]
    private static void Main()
    {
        string baseDir = AppDomain.CurrentDomain.BaseDirectory;
        string pythonwPath = Path.Combine(baseDir, "runtime", "pythonw.exe");
        string appPath = Path.Combine(baseDir, "app.pyc");

        if (!File.Exists(pythonwPath) || !File.Exists(appPath))
        {
            MessageBox.Show(
                "فایل‌های لازم برای اجرای Agent Portfolio Tracker پیدا نشدند.",
                "Agent Portfolio Tracker",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error
            );
            return;
        }

        var startInfo = new ProcessStartInfo
        {
            FileName = pythonwPath,
            Arguments = "\"" + appPath + "\"",
            WorkingDirectory = baseDir,
            UseShellExecute = false,
            CreateNoWindow = true,
        };

        try
        {
            Process.Start(startInfo);
        }
        catch (Exception exc)
        {
            MessageBox.Show(
                "اجرای برنامه ناموفق بود:\n" + exc.Message,
                "Agent Portfolio Tracker",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error
            );
        }
    }
}
