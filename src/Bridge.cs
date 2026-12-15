// Portable plugin commands must be contained within the plugin directory.
// Relay stdin/stdout; never interpret shell fragments or accept token mode.
using System;
using System.Diagnostics;
using System.IO;
using System.Threading;

internal static class Bridge {
    static int Main(string[] args) {
        try {
            if (args.Length != 2 || !Path.IsPathRooted(args[0]) ||
                !Path.IsPathRooted(args[1]) || args[1].Contains("\"") ||
                Path.GetFileName(args[0]) != "CMSHost.exe") return 2;
            var start = new ProcessStartInfo(args[0], "mcp \"" + Path.Combine(args[1], ".") + "\"") {
                UseShellExecute = false, CreateNoWindow = true,
                RedirectStandardInput = true, RedirectStandardOutput = true,
                WorkingDirectory = Path.GetDirectoryName(args[0])
            };
            using (var process = Process.Start(start)) {
                var input = new Thread(delegate() {
                    try {
                        Pump(Console.OpenStandardInput(), process.StandardInput.BaseStream);
                        process.StandardInput.Close();
                    } catch { }
                });
                input.IsBackground = true;
                input.Start();
                Pump(process.StandardOutput.BaseStream, Console.OpenStandardOutput());
                process.WaitForExit();
                return process.ExitCode;
            }
        } catch { return 1; }
    }
    static void Pump(Stream source, Stream dest) {
        var buffer = new byte[8192];
        int n;
        while ((n = source.Read(buffer, 0, buffer.Length)) > 0) {
            dest.Write(buffer, 0, n);
            dest.Flush();
        }
    }
}
