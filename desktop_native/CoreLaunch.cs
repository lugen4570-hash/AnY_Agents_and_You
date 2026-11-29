using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Threading.Tasks;

namespace AnY.NativePreview
{
    internal static class CoreLaunch
    {
        internal static async Task<RuntimeInfo> ConnectAsync(LocalCore core, CancellationToken cancel)
        {
            var customData = Environment.GetEnvironmentVariable("ROUNDTABLE_LOG_DIR");
            var explicitCore = Environment.GetEnvironmentVariable("ROUNDTABLE_CORE");
            var info = await core.ProbeAsync(cancel).ConfigureAwait(false);
            var program = String.IsNullOrWhiteSpace(explicitCore) ? null : Path.GetFullPath(explicitCore);
            var expectedData = String.IsNullOrWhiteSpace(customData) ? null : Path.GetFullPath(customData);
            if (expectedData == null && program != null)
                expectedData = Path.Combine(Path.GetDirectoryName(program), "data");

            if (info == null)
            {
                program = program ?? FindCore();
                if (program == null || !File.Exists(program))
                    throw new InvalidOperationException("找不到 AnYCore.exe。请先启动 AnY，或将预览放到已安装的 AnYCore.exe 旁边。");
                expectedData = expectedData ?? Path.Combine(Path.GetDirectoryName(program), "data");

                using (var process = Start(program, expectedData, core.Address.Port))
                {
                    var timer = Stopwatch.StartNew();
                    while (timer.Elapsed < TimeSpan.FromSeconds(30))
                    {
                        cancel.ThrowIfCancellationRequested();
                        info = await core.ProbeAsync(cancel).ConfigureAwait(false);
                        if (info != null) break;
                        // A competing launcher can win the port and still be starting.
                        if (process.HasExited && timer.Elapsed > TimeSpan.FromSeconds(5)) break;
                        await Task.Delay(200, cancel).ConfigureAwait(false);
                    }
                }
                if (info == null)
                    throw new InvalidOperationException("AnY 后台没有启动成功。日志：" + Path.Combine(expectedData, "any.log"));
            }

            await core.AuthenticateAsync(cancel).ConfigureAwait(false);
            var runtime = await core.RuntimeAsync(cancel).ConfigureAwait(false);
            if (runtime == null || String.IsNullOrWhiteSpace(runtime.data))
                throw new InvalidOperationException("AnY 后台未返回当前数据目录。");
            if (expectedData != null && !PathKey(runtime.data).Equals(PathKey(expectedData), StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("这个端口使用另一份数据：" + runtime.data + "。预览请求的数据目录：" + expectedData);
            return runtime;
        }

        private static string PathKey(string path)
        {
            if (path.StartsWith(@"\\?\UNC\", StringComparison.OrdinalIgnoreCase)) path = @"\\" + path.Substring(8);
            else if (path.StartsWith(@"\\?\", StringComparison.Ordinal)) path = path.Substring(4);
            return Path.GetFullPath(path).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
        }

        private static string FindCore()
        {
            var programs = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs");
            foreach (var dir in new[] { AppDomain.CurrentDomain.BaseDirectory, Path.Combine(programs, "AnY"), Path.Combine(programs, "Cojam") })
                foreach (var name in new[] { "AnYCore.exe", "CojamCore.exe" })
                {
                    var path = Path.Combine(dir, name);
                    if (File.Exists(path)) return path;
                }
            return null;
        }

        private static Process Start(string program, string data, int port)
        {
            var source = Path.GetExtension(program).Equals(".py", StringComparison.OrdinalIgnoreCase);
            var python = Environment.GetEnvironmentVariable("ROUNDTABLE_PYTHON");
            var start = new ProcessStartInfo
            {
                FileName = source ? (String.IsNullOrWhiteSpace(python) ? "pythonw.exe" : python) : program,
                Arguments = source ? "\"" + program + "\"" : "",
                WorkingDirectory = Path.GetDirectoryName(program),
                UseShellExecute = false,
                CreateNoWindow = true
            };
            start.EnvironmentVariables["ROUNDTABLE_PORT"] = port.ToString();
            start.EnvironmentVariables["ROUNDTABLE_LOG_DIR"] = data;
            start.EnvironmentVariables["ROUNDTABLE_NO_BROWSER"] = "1";
            start.EnvironmentVariables["ROUNDTABLE_OWNER_LIFECYCLE"] = "1";
            start.EnvironmentVariables["ROUNDTABLE_NATIVE_LAUNCH"] = "1";
            return Process.Start(start);
        }
    }
}
