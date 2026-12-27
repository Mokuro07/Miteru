// Miteru launcher - menjalankan miteru\miteru.ps1 (PowerShell 5.1)
// Dibangun dengan csc.exe (Framework 4.x), ikon di-embed dari logo\icon.ico
using System;
using System.Diagnostics;
using System.IO;
using System.Text;

static class Miteru
{
    static int Main(string[] args)
    {
        try { Console.OutputEncoding = Encoding.UTF8; } catch { }
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        string ps1 = Path.Combine(dir, @"miteru\miteru.ps1");
        if (!File.Exists(ps1))
        {
            Console.WriteLine("[X] miteru\\miteru.ps1 tidak ditemukan di:");
            Console.WriteLine("    " + dir);
            Console.WriteLine("    Ekstrak ulang folder Miteru dengan lengkap.");
            return 1;
        }
        var psi = new ProcessStartInfo("powershell.exe");
        string a = "-NoProfile -ExecutionPolicy Bypass -File \"" + ps1 + "\"";
        foreach (string s in args) a += " \"" + s.Replace("\"", "\\\"") + "\"";
        psi.Arguments = a;
        psi.UseShellExecute = false;
        var p = Process.Start(psi);
        p.WaitForExit();
        return p.ExitCode;
    }
}
