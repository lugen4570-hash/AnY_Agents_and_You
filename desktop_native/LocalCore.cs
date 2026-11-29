using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

namespace AnY.NativePreview
{
    internal sealed class LocalCore : IDisposable
    {
        private readonly HttpClient http;
        private readonly string tab = Guid.NewGuid().ToString("N");
        private string ownerToken;

        internal LocalCore(int port)
        {
            http = new HttpClient(new HttpClientHandler
            {
                AllowAutoRedirect = false, UseCookies = false, UseProxy = false
            });
            http.BaseAddress = new Uri("http://127.0.0.1:" + port + "/");
            http.Timeout = TimeSpan.FromSeconds(5);
            http.DefaultRequestHeaders.CacheControl = new System.Net.Http.Headers.CacheControlHeaderValue { NoCache = true };
        }

        internal Uri Address { get { return http.BaseAddress; } }
        internal bool MembersSupported { get; private set; }

        internal async Task<ServerInfo> ProbeAsync(CancellationToken cancel)
        {
            try
            {
                var info = await RequestAsync<ServerInfo>("api/server/info", null, cancel, false).ConfigureAwait(false);
                if (info == null || info.app != "AI Bridge")
                    throw new InvalidOperationException("这个端口由其他程序占用。");
                if (info.api_revision != 3)
                    throw new InvalidOperationException("这个 AnY 后台的接口版本与原生预览不兼容。");
                MembersSupported = info.native_members_supported;
                return info;
            }
            catch (HttpRequestException error)
            {
                for (var cause = error.InnerException; cause != null; cause = cause.InnerException)
                {
                    var socket = cause as SocketException;
                    var web = cause as WebException;
                    if ((socket != null && socket.SocketErrorCode == SocketError.ConnectionRefused) ||
                        (web != null && web.Status == WebExceptionStatus.ConnectFailure && IsPortFree()))
                        return null;
                }
                throw;
            }
            catch (TaskCanceledException)
            {
                cancel.ThrowIfCancellationRequested();
                if (IsPortFree()) return null;
                throw;
            }
        }

        private bool IsPortFree()
        {
            using (var socket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp))
            {
                socket.ExclusiveAddressUse = true;
                try { socket.Bind(new IPEndPoint(IPAddress.Loopback, Address.Port)); return true; }
                catch (SocketException) { return false; }
            }
        }

        internal async Task AuthenticateAsync(CancellationToken cancel)
        {
            using (var request = new HttpRequestMessage(HttpMethod.Head, "/"))
            using (var response = await http.SendAsync(request, cancel).ConfigureAwait(false))
            {
                response.EnsureSuccessStatusCode();
                IEnumerable<string> cookies;
                if (response.Headers.TryGetValues("Set-Cookie", out cookies))
                {
                    foreach (var header in cookies)
                    {
                        var cookie = header.Split(';')[0];
                        const string prefix = "rt_owner=";
                        if (cookie.StartsWith(prefix, StringComparison.Ordinal) && cookie.Length > prefix.Length)
                        {
                            ownerToken = cookie.Substring(prefix.Length);
                            return;
                        }
                    }
                }
            }
            throw new InvalidOperationException("本机后台未返回会话凭证。");
        }

        internal Task<RuntimeInfo> RuntimeAsync(CancellationToken cancel)
        {
            return RequestAsync<RuntimeInfo>("api/server/runtime", null, cancel);
        }

        internal Task<RoomList> RoomsAsync(CancellationToken cancel)
        {
            return RequestAsync<RoomList>("api/rooms", null, cancel);
        }

        internal Task<Contacts> ContactsAsync(CancellationToken cancel)
        {
            return RequestAsync<Contacts>("api/agents?summary=1", null, cancel);
        }

        internal Task<RoomHistory> HistoryAsync(string room, int cursor, CancellationToken cancel)
        {
            return RequestAsync<RoomHistory>(RoomPath(room, "messages?live=1&since=" + cursor), null, cancel);
        }

        internal Task<RoomState> StateAsync(string room, CancellationToken cancel)
        {
            return RequestAsync<RoomState>(RoomPath(room, "state"), null, cancel);
        }

        internal Task<Result> SessionAsync(string action, CancellationToken cancel)
        {
            return RequestAsync<Result>("api/ui/session", new { tab, instance = tab, action }, cancel);
        }

        internal Task<Result> CreateAsync(string title, string[] participants, CancellationToken cancel)
        {
            return RequestAsync<Result>("api/rooms/new", new { title, participants }, cancel);
        }

        internal Task<Result> OpenAsync(string room, CancellationToken cancel)
        {
            return RequestAsync<Result>(RoomPath(room, "open"), new { }, cancel);
        }

        internal Task<Result> SetParticipantsAsync(string room, string[] expected, string[] participants, CancellationToken cancel)
        {
            return RequestAsync<Result>(RoomPath(room, "participants/compare"), new { expected, participants }, cancel);
        }

        internal Task<Result> SendAsync(string room, string message, Attachment[] attachments, CancellationToken cancel)
        {
            return RequestAsync<Result>(RoomPath(room, "send"),
                new { text = message, attachments = attachments.Select(item => new { item.path, item.kind }).ToArray() }, cancel);
        }

        internal async Task<Attachment> UploadAsync(string room, string file, CancellationToken cancel)
        {
            using (var stream = File.OpenRead(file))
            {
                if (stream.Length == 0 || stream.Length > 25 * 1024 * 1024)
                    throw new InvalidOperationException("附件大小应大于 0 字节，且不超过 25 MB。");
                var path = RoomPath(room, "upload?name=" + Uri.EscapeDataString(Path.GetFileName(file)));
                using (var body = new StreamContent(stream))
                {
                    body.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue("application/octet-stream");
                    return await RequestAsync<Attachment>(path, body, cancel).ConfigureAwait(false);
                }
            }
        }

        internal async Task DownloadAsync(Attachment attachment, string destination, CancellationToken cancel)
        {
            Uri uri;
            if (String.IsNullOrEmpty(attachment.url) || !Uri.TryCreate(Address, attachment.url, out uri) ||
                uri.Authority != Address.Authority || uri.Scheme != Address.Scheme ||
                !uri.AbsolutePath.StartsWith("/files/", StringComparison.Ordinal))
                throw new InvalidOperationException("这个附件没有可用的本机下载地址。");

            using (var request = new HttpRequestMessage(HttpMethod.Get, uri))
            {
                request.Headers.Add("X-RT-Token", ownerToken);
                using (var response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, cancel).ConfigureAwait(false))
                {
                    response.EnsureSuccessStatusCode();
                    var temporary = Path.Combine(Path.GetDirectoryName(destination), Guid.NewGuid().ToString("N") + ".part");
                    try
                    {
                        using (var input = await response.Content.ReadAsStreamAsync().ConfigureAwait(false))
                        using (var output = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None, 65536, true))
                        {
                            await input.CopyToAsync(output, 65536, cancel).ConfigureAwait(false);
                            var length = response.Content.Headers.ContentLength;
                            if (length.HasValue && output.Length != length.Value)
                                throw new IOException("附件下载未完成，请重试。");
                        }
                        if (File.Exists(destination)) File.Replace(temporary, destination, null);
                        else File.Move(temporary, destination);
                    }
                    finally { if (File.Exists(temporary)) File.Delete(temporary); }
                }
            }
        }

        internal Task<Result> StopAsync(string room, CancellationToken cancel)
        {
            return RequestAsync<Result>(RoomPath(room, "stop"), new { }, cancel);
        }

        private static string RoomPath(string room, string action)
        {
            return "api/r/" + Uri.EscapeDataString(room) + "/" + action;
        }

        private async Task<T> RequestAsync<T>(string path, object body, CancellationToken cancel, bool authenticate = true)
        {
            var json = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
            using (var request = new HttpRequestMessage(body == null ? HttpMethod.Get : HttpMethod.Post, path))
            {
                if (authenticate)
                {
                    if (ownerToken == null) throw new InvalidOperationException("请先连接本机后台。");
                    request.Headers.Add("X-RT-Token", ownerToken);
                }
                if (body != null)
                    request.Content = body as HttpContent ?? new StringContent(json.Serialize(body), Encoding.UTF8, "application/json");
                using (var response = await http.SendAsync(request, cancel).ConfigureAwait(false))
                {
                    var content = await response.Content.ReadAsStringAsync().ConfigureAwait(false);
                    if (!response.IsSuccessStatusCode)
                    {
                        var detail = "";
                        try
                        {
                            var result = json.Deserialize<Result>(content);
                            if (result != null) detail = result.error;
                        }
                        catch (ArgumentException) { }
                        catch (InvalidOperationException) { }
                        throw new InvalidOperationException(String.IsNullOrWhiteSpace(detail)
                            ? "后台请求失败（HTTP " + (int)response.StatusCode + "）。" : detail);
                    }
                    return json.Deserialize<T>(content);
                }
            }
        }

        public void Dispose() { http.Dispose(); }
    }

    internal sealed class ServerInfo
    {
        public string app { get; set; }
        public string version { get; set; }
        public int api_revision { get; set; }
        public bool native_members_supported { get; set; }
    }

    internal sealed class RuntimeInfo
    {
        public string data { get; set; }
    }

    internal sealed class RoomList
    {
        public Room[] rooms { get; set; }
        public Project[] projects { get; set; }
        public string last { get; set; }
    }

    internal sealed class Project
    {
        public string id { get; set; }
        public string name { get; set; }
    }

    internal sealed class Room
    {
        private static readonly Project Standalone = new Project { name = "独立会话" };
        private static readonly Project Archive = new Project { name = "已归档" };
        public string id { get; set; }
        public string title { get; set; }
        public bool archived { get; set; }
        public string project { get; set; }
        public Project ProjectInfo { get; set; }
        public string ProjectName { get { return ProjectInfo == null ? null : ProjectInfo.name; } }
        public Project Group { get { return archived ? Archive : ProjectInfo ?? Standalone; } }
        public string DisplayName { get { return String.IsNullOrWhiteSpace(title) ? id : title; } }
    }

    internal class RoomState
    {
        public string[] running { get; set; }
        public int queued { get; set; }
        public string[] participants { get; set; }
        public Dictionary<string, LiveReply> live { get; set; }
    }

    internal sealed class RoomHistory : RoomState
    {
        public Message[] messages { get; set; }
        public int[] recalled { get; set; }
        public int next { get; set; }
    }

    internal sealed class LiveReply
    {
        public string text { get; set; }
        public string answer { get; set; }
    }

    internal sealed class Result
    {
        public string id { get; set; }
        public string error { get; set; }
        public string msg { get; set; }
    }

    internal sealed class Contacts
    {
        public Contact[] agents { get; set; }
        public string[] default_participants { get; set; }
    }

    internal sealed class Contact
    {
        public string id { get; set; }
        public string label { get; set; }
        public string driver { get; set; }
        public bool enabled { get; set; }
        public string DisplayName { get { return label + "  ·  " + id; } }
        public string Name { get { return String.IsNullOrWhiteSpace(label) ? id : label; } }
        public string Summary { get { return enabled ? (driver ?? id) : "已停用"; } }
    }

    internal sealed class Message
    {
        public int id { get; set; }
        public string speaker { get; set; }
        public string text { get; set; }
        public string time { get; set; }
        public bool recalled { get; set; }
        public Attachment[] attachments { get; set; }
        public bool IsMine { get { return speaker == "你"; } }
        public bool IsSystem { get { return speaker == "系统"; } }
        public string Author { get; set; }
        public string Avatar { get { return String.IsNullOrEmpty(Author) ? "·" : System.Globalization.StringInfo.GetNextTextElement(Author).ToUpperInvariant(); } }
        public Attachment[] VisibleAttachments { get { return recalled ? null : attachments; } }
        public string DisplayText { get { return recalled ? "消息已撤回" : text; } }
    }

    internal sealed class Attachment
    {
        public string path { get; set; }
        public string kind { get; set; }
        public string name { get; set; }
        public string url { get; set; }
        public bool CanDownload { get { return !String.IsNullOrEmpty(url); } }
    }
}
