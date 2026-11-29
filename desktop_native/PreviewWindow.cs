using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Threading;

namespace AnY.NativePreview
{
    internal sealed partial class PreviewWindow : Window
    {
        private readonly LocalCore core;
        private readonly ListBox rooms = new ListBox();
        private readonly ListBox messages = new ListBox();
        private readonly TextBox composer = new TextBox { AcceptsReturn = true, TextWrapping = TextWrapping.Wrap, MinHeight = 70 };
        private readonly TextBlock historyTitle = new TextBlock { FontSize = 19, FontWeight = FontWeights.SemiBold };
        private readonly TextBlock status = new TextBlock { TextWrapping = TextWrapping.Wrap };
        private readonly TextBlock progress = new TextBlock { TextWrapping = TextWrapping.Wrap };
        private readonly ScrollViewer progressPane = new ScrollViewer { MaxHeight = 145, VerticalScrollBarVisibility = ScrollBarVisibility.Auto };
        private readonly Button refresh = MakeButton("重新连接");
        private readonly Button create = MakeButton("新建会话");
        private readonly Button members = MakeButton("管理本会话成员");
        private readonly Button browser = MakeButton("在浏览器打开");
        private readonly Button stop = MakeButton("停止本会话任务");
        private readonly Button send = MakeButton("发送");
        private readonly Button attach = MakeButton("添加附件");
        private readonly Button clearAttachments = MakeButton("清空附件");
        private readonly TextBlock attachmentNames = new TextBlock { TextTrimming = TextTrimming.CharacterEllipsis, VerticalAlignment = VerticalAlignment.Center };
        private ObservableCollection<Message> rows = new ObservableCollection<Message>();
        private readonly Dictionary<string, string> drafts = new Dictionary<string, string>();
        private readonly Dictionary<string, List<Attachment>> attachments = new Dictionary<string, List<Attachment>>();
        private readonly DispatcherTimer timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(650) };
        private readonly CancellationTokenSource lifetime = new CancellationTokenSource();
        private readonly SemaphoreSlim navigation = new SemaphoreSlim(1);
        private Task connection = Task.FromResult(0), poll = Task.FromResult(0), heartbeat = Task.FromResult(0), mutation = Task.FromResult(0);
        private DateTime nextHeartbeat;
        private Room active;
        private int generation, cursor;
        private bool connected, loadingRooms, composing, busy, leased, closing, canClose;
        private bool follow = true;

        internal PreviewWindow(int port)
        {
            core = new LocalCore(port);
            Title = "AnY";
            Width = 1160;
            Height = 760;
            MinWidth = 590;
            MinHeight = 470;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            FontSize = 14;
            FontFamily = new System.Windows.Media.FontFamily("Segoe UI, Microsoft YaHei UI");
            Background = NativeStyle.Canvas;
            UseLayoutRounding = true;
            Content = BuildWorkspace();
            WireWorkspace();
            SetControls();
            Loaded += (sender, args) => { connection = ConnectAsync(); timer.Start(); };
            refresh.Click += (sender, args) => { if (connection.IsCompleted) connection = ConnectAsync(); };
            create.Click += (sender, args) => { if (mutation.IsCompleted) mutation = CreateAsync(); };
            members.Click += (sender, args) => { if (mutation.IsCompleted) mutation = EditMembersAsync(); };
            send.Click += (sender, args) => { if (mutation.IsCompleted) mutation = SendAsync(); };
            attach.Click += (sender, args) => { if (mutation.IsCompleted) mutation = AttachAsync(); };
            clearAttachments.Click += (sender, args) =>
            {
                attachments.Remove(active.id);
                SetControls();
            };
            stop.Click += (sender, args) => { if (mutation.IsCompleted) mutation = StopAsync(); };
            browser.Click += (sender, args) => OpenBrowser();
            composer.TextChanged += (sender, args) => SetControls();
            rooms.SelectionChanged += async (sender, args) =>
            {
                if (!loadingRooms && !closing && rooms.SelectedItem is Room)
                    await SelectAsync((Room)rooms.SelectedItem, true);
            };
            timer.Tick += (sender, args) =>
            {
                if (!connected || closing) return;
                if (heartbeat.IsCompleted && DateTime.UtcNow >= nextHeartbeat) heartbeat = HeartbeatAsync();
                if (poll.IsCompleted && active != null) poll = ReadAsync();
            };
            Closing += CloseAsync;
        }

        private static Button MakeButton(string title)
        {
            return new Button { Content = title, Padding = new Thickness(11, 5, 11, 5), Margin = new Thickness(0, 0, 6, 0) };
        }

        private void SetControls()
        {
            refresh.IsEnabled = !closing && !loadingRooms && !composing;
            create.IsEnabled = connected && !closing && !composing;
            members.Visibility = core.MembersSupported ? Visibility.Visible : Visibility.Collapsed;
            members.IsEnabled = connected && !closing && !composing && !busy && active != null && !active.archived;
            rooms.IsEnabled = connected && !closing && !composing;
            browser.IsEnabled = connected && !closing;
            stop.IsEnabled = connected && !closing && !composing && active != null && busy;
            composer.IsEnabled = connected && !closing && active != null && !active.archived;
            var pending = PendingAttachments();
            send.IsEnabled = composer.IsEnabled && !composing && (pending.Length > 0 || !String.IsNullOrWhiteSpace(composer.Text));
            attach.IsEnabled = composer.IsEnabled && !composing && pending.Length < 10;
            clearAttachments.IsEnabled = composer.IsEnabled && !composing && pending.Length > 0;
            attachmentNames.Text = String.Join("、", pending.Select(item => item.name));
            UpdateWorkspaceControls();
        }

        private Attachment[] PendingAttachments()
        {
            List<Attachment> pending;
            return active != null && attachments.TryGetValue(active.id, out pending) ? pending.ToArray() : new Attachment[0];
        }

        private async Task ConnectAsync()
        {
            connected = false;
            loadingRooms = true;
            generation++;
            SetControls();
            status.Text = "正在连接本机 AnY 后台…";
            try
            {
                await heartbeat;
                var runtime = await CoreLaunch.ConnectAsync(core, lifetime.Token);
                leased = true;
                await core.SessionAsync("open", lifetime.Token);
                nextHeartbeat = DateTime.UtcNow.AddSeconds(20);
                search.Clear();
                await LoadRoomsAsync(active == null ? null : active.id);
                if (closing) return;
                status.Text = "本机数据  " + runtime.data;
                connected = true;
                if (contactsWork.IsCompleted) contactsWork = LoadContactsAsync();
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing) status.Text = Describe(error);
            }
            finally
            {
                loadingRooms = false;
                SetControls();
            }
        }

        private async Task LoadRoomsAsync(string preferred)
        {
            var listing = await core.RoomsAsync(lifetime.Token);
            if (closing) return;
            loadingRooms = true;
            try
            {
                var current = SetRoomListing(listing);
                rooms.SelectedItem = current.FirstOrDefault(room => room.id == (preferred ?? listing.last))
                    ?? current.FirstOrDefault(room => !room.archived) ?? current.FirstOrDefault();
            }
            finally { loadingRooms = false; }
            await SelectAsync(rooms.SelectedItem as Room, preferred != null);
        }

        private async Task SelectAsync(Room room, bool markOpen)
        {
            if (active != null) drafts[active.id] = composer.Text;
            var current = ++generation;
            active = room;
            cursor = 0;
            busy = false;
            follow = true;
            rows.Clear();
            progress.Text = "";
            historyTitle.Text = room == null ? "会话" : room.DisplayName;
            UpdateWorkspaceRoom();
            string draft;
            composer.Text = room != null && drafts.TryGetValue(room.id, out draft) ? draft : "";
            SetControls();
            if (room == null) return;
            try
            {
                if (markOpen)
                {
                    await navigation.WaitAsync(lifetime.Token);
                    try
                    {
                        if (current != generation) return;
                        await core.OpenAsync(room.id, lifetime.Token);
                    }
                    finally { navigation.Release(); }
                }
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing && current == generation) status.Text = Describe(error);
            }
        }

        private async Task ReadAsync()
        {
            var room = active;
            var current = generation;
            try
            {
                var batch = await core.HistoryAsync(room.id, cursor, lifetime.Token);
                if (closing || current != generation) return;
                if (batch.next < cursor)
                {
                    rows.Clear();
                    cursor = 0;
                    return;
                }

                var recalled = new HashSet<int>(batch.recalled ?? new int[0]);
                foreach (var id in recalled)
                {
                    if (id < 0 || id >= rows.Count) continue;
                    var row = rows[id];
                    if (row.id == id && !row.recalled)
                        rows[id] = new Message { id = row.id, speaker = row.speaker, time = row.time,
                            Author = row.Author, text = row.text, recalled = true };
                }
                var incoming = batch.messages ?? new Message[0];
                foreach (var row in incoming)
                {
                    row.recalled |= recalled.Contains(row.id);
                    row.Author = ContactName(row.speaker);
                }
                if (cursor == 0 && incoming.Length > 0)
                {
                    rows = new ObservableCollection<Message>(incoming);
                    messages.ItemsSource = rows;
                }
                else
                {
                    foreach (var row in incoming) rows.Add(row);
                }
                cursor = batch.next;
                if (incoming.Length > 0 && follow) messages.ScrollIntoView(rows[rows.Count - 1]);

                RoomState live = batch;
                if (batch.live == null && (batch.queued > 0 || (batch.running ?? new string[0]).Length > 0))
                    live = await core.StateAsync(room.id, lifetime.Token);
                if (!closing && current == generation) ShowProgress(live);
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing && current == generation) status.Text = Describe(error);
            }
        }

        private void ShowProgress(RoomState state)
        {
            var lines = new List<string>();
            foreach (var id in state.running ?? new string[0])
            {
                LiveReply reply = null;
                if (state.live != null) state.live.TryGetValue(id, out reply);
                var value = reply == null ? "" : (String.IsNullOrWhiteSpace(reply.answer) ? reply.text : reply.answer);
                lines.Add(ContactName(id) + "  " + (String.IsNullOrWhiteSpace(value) ? "正在处理…" : value));
            }
            if (state.queued > 0) lines.Add(state.queued + " 项排队中");
            busy = lines.Count > 0;
            var text = String.Join("\n\n", lines);
            if (progress.Text != text)
            {
                progress.Text = text;
                progressPane.ScrollToEnd();
            }
            SetControls();
        }

        private async Task StopAsync()
        {
            var room = active;
            if (room == null || MessageBox.Show(this, "停止这场会话里正在运行和排队的任务？",
                "停止本会话任务", MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes) return;
            composing = true;
            SetControls();
            try
            {
                var result = await core.StopAsync(room.id, CancellationToken.None);
                if (!closing) status.Text = result.msg;
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing) status.Text = Describe(error);
            }
            finally { composing = false; SetControls(); }
        }

        private async Task HeartbeatAsync()
        {
            nextHeartbeat = DateTime.UtcNow.AddSeconds(20);
            try { await core.SessionAsync("open", lifetime.Token); }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing) status.Text = Describe(error);
            }
        }

        private async Task CreateAsync()
        {
            composing = true;
            SetControls();
            try
            {
                var contacts = await core.ContactsAsync(lifetime.Token);
                if (closing) return;
                var dialog = new CreateRoomWindow(contacts) { Owner = this };
                if (dialog.ShowDialog() != true) return;
                var result = await core.CreateAsync(dialog.RoomTitle, dialog.Participants, CancellationToken.None);
                ShowContacts(false);
                await LoadRoomsAsync(result.id);
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing) status.Text = Describe(error);
            }
            finally { composing = false; SetControls(); }
        }

        private async Task SendAsync()
        {
            var room = active;
            if (room == null || room.archived) return;
            var original = composer.Text;
            var pending = PendingAttachments();
            if (String.IsNullOrWhiteSpace(original) && pending.Length == 0) return;
            composing = true;
            SetControls();
            try
            {
                await core.SendAsync(room.id, original.Trim(), pending, CancellationToken.None);
                attachments.Remove(room.id);
                if (active == room && composer.Text == original) composer.Clear();
                follow = true;
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing) status.Text = Describe(error) + " 草稿已保留。";
            }
            finally { composing = false; SetControls(); }
        }

        private async Task EditMembersAsync()
        {
            var room = active;
            if (room == null || room.archived || busy) return;
            composing = true;
            SetControls();
            try
            {
                var people = core.ContactsAsync(lifetime.Token);
                var details = core.StateAsync(room.id, lifetime.Token);
                await Task.WhenAll(people, details);
                if (closing) return;
                var contacts = await people;
                var expected = (await details).participants ?? new string[0];
                var available = new HashSet<string>((contacts.agents ?? new Contact[0]).Where(item => item.enabled).Select(item => item.id));
                if (!expected.All(available.Contains))
                    throw new InvalidOperationException("会话包含外部或停用的成员，请在浏览器管理。");
                var dialog = new CreateRoomWindow(contacts, room, expected) { Owner = this };
                if (dialog.ShowDialog() != true) return;
                await core.SetParticipantsAsync(room.id, expected, dialog.Participants, CancellationToken.None);
                if (!closing)
                {
                    status.Text = "已保存会话成员。";
                    if (detailsVisible) detailWork = LoadDetailsAsync(detailWork);
                }
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing) status.Text = Describe(error);
            }
            finally { composing = false; SetControls(); }
        }

        private async Task DownloadAsync(Attachment file)
        {
            var picker = new Microsoft.Win32.SaveFileDialog
            {
                Title = "保存会话附件", FileName = file.name, OverwritePrompt = true
            };
            composing = true;
            SetControls();
            try
            {
                if (picker.ShowDialog(this) != true) return;
                await core.DownloadAsync(file, picker.FileName, lifetime.Token);
                if (!closing) status.Text = "附件已保存到 " + picker.FileName;
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing) status.Text = "保存附件失败。" + Describe(error);
            }
            finally { composing = false; SetControls(); }
        }

        private async Task AttachAsync()
        {
            var room = active;
            if (room == null || room.archived || PendingAttachments().Length >= 10) return;
            var picker = new Microsoft.Win32.OpenFileDialog { Title = "选择要添加的附件", CheckFileExists = true };
            if (picker.ShowDialog(this) != true) return;
            composing = true;
            SetControls();
            try
            {
                var item = await core.UploadAsync(room.id, picker.FileName, CancellationToken.None);
                List<Attachment> pending;
                if (!attachments.TryGetValue(room.id, out pending))
                    attachments.Add(room.id, pending = new List<Attachment>());
                pending.Add(item);
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing) status.Text = "添加附件失败。" + Describe(error);
            }
            finally { composing = false; SetControls(); }
        }

        private void OpenBrowser()
        {
            try
            {
                var url = active == null ? core.Address : new Uri(core.Address, "?r=" + Uri.EscapeDataString(active.id));
                Process.Start(new ProcessStartInfo(url.AbsoluteUri) { UseShellExecute = true });
            }
            catch (Win32Exception error) { status.Text = "无法打开系统浏览器。" + error.Message; }
        }

        private async void CloseAsync(object sender, CancelEventArgs args)
        {
            if (canClose) return;
            args.Cancel = true;
            if (closing) return;
            closing = true;
            SetControls();
            timer.Stop();
            lifetime.Cancel();
            await Task.Yield();
            await Task.WhenAll(connection, heartbeat, mutation, poll);
            await Task.WhenAll(contactsWork, detailWork);
            if (leased)
            {
                try { await core.SessionAsync("close", CancellationToken.None); }
                catch (Exception error) { if (!IsClientError(error)) throw; }
            }
            core.Dispose();
            lifetime.Dispose();
            canClose = true;
            Close();
        }

        private static bool IsClientError(Exception error)
        {
            return error is HttpRequestException || error is OperationCanceledException ||
                error is InvalidOperationException || error is ArgumentException ||
                error is IOException || error is Win32Exception;
        }

        private static string Describe(Exception error)
        {
            if (error is OperationCanceledException) return "本机后台响应超时，请重试。";
            if (error is HttpRequestException) return "无法连接本机 AnY 后台，请重新连接。";
            return error.Message;
        }

        [STAThread]
        private static int Main()
        {
            int port;
            if (!Int32.TryParse(Environment.GetEnvironmentVariable("ROUNDTABLE_PORT"), out port) || port < 1 || port > 65535)
                port = 8765;
            return new Application().Run(new PreviewWindow(port));
        }
    }

    internal sealed class CreateRoomWindow : Window
    {
        private readonly TextBox title = new TextBox { Margin = new Thickness(0, 6, 0, 14),
            Padding = new Thickness(9, 7, 9, 7), BorderBrush = NativeStyle.Line, Background = NativeStyle.Surface };
        private readonly List<CheckBox> selections = new List<CheckBox>();
        internal string RoomTitle { get { return title.Text.Trim(); } }
        internal string[] Participants
        {
            get { return selections.Where(box => box.IsChecked == true).Select(box => (string)box.Tag).ToArray(); }
        }

        internal CreateRoomWindow(Contacts contacts, Room room = null, string[] participants = null)
        {
            Title = room == null ? "新建会话" : "管理本会话成员";
            Width = 420;
            SizeToContent = SizeToContent.Height;
            ResizeMode = ResizeMode.NoResize;
            WindowStartupLocation = WindowStartupLocation.CenterOwner;
            Background = NativeStyle.Canvas;
            FontSize = 14;
            var panel = new StackPanel { Margin = new Thickness(22) };
            if (room == null)
            {
                panel.Children.Add(new Label { Content = "会话名称", Target = title, Padding = new Thickness(0), Foreground = NativeStyle.Ink });
                AutomationProperties.SetName(title, "会话名称");
                panel.Children.Add(title);
            }
            else
            {
                var heading = NativeStyle.Label(room.DisplayName, 18, true);
                heading.TextWrapping = TextWrapping.Wrap;
                heading.Margin = new Thickness(0, 0, 0, 12);
                panel.Children.Add(heading);
            }
            var caption = NativeStyle.Label("会话联系人", 13, true);
            caption.Margin = new Thickness(0, 0, 0, 7);
            panel.Children.Add(caption);
            var available = new StackPanel();
            var defaults = new HashSet<string>(participants ?? contacts.default_participants ?? new string[0]);
            foreach (var contact in (contacts.agents ?? new Contact[0]).Where(item => item.enabled))
            {
                var box = new CheckBox
                {
                    Content = contact.DisplayName, Tag = contact.id, IsChecked = defaults.Contains(contact.id),
                    Foreground = NativeStyle.Ink, Margin = new Thickness(0, 4, 0, 4)
                };
                selections.Add(box);
                available.Children.Add(box);
            }
            if (selections.Count == 0)
            {
                var empty = NativeStyle.Label("还没有启用的联系人。可以先创建会话，之后在浏览器设置。");
                empty.TextWrapping = TextWrapping.Wrap;
                available.Children.Add(empty);
            }
            var list = NativeStyle.Card(new ScrollViewer { Content = available, MaxHeight = 220,
                VerticalScrollBarVisibility = ScrollBarVisibility.Auto }, NativeStyle.Surface, NativeStyle.Line, 9);
            list.Padding = new Thickness(10, 6, 10, 6);
            list.Margin = new Thickness(0, 0, 0, 14);
            panel.Children.Add(list);
            var actions = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right };
            var cancel = new Button { Content = "取消", IsCancel = true, MinWidth = 72, Margin = new Thickness(0, 0, 8, 0) };
            var submit = new Button { Content = room == null ? "创建" : "保存", IsDefault = true, MinWidth = 72 };
            NativeStyle.Dress(cancel);
            NativeStyle.Dress(submit, primary: true);
            submit.Click += (sender, args) => DialogResult = true;
            actions.Children.Add(cancel);
            actions.Children.Add(submit);
            panel.Children.Add(actions);
            Content = panel;
            if (room == null) Loaded += (sender, args) => title.Focus();
        }
    }
}
