using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Input;
using System.Windows.Media;

namespace AnY.NativePreview
{
    internal sealed partial class PreviewWindow
    {
        private readonly ColumnDefinition navigationColumn = new ColumnDefinition { Width = new GridLength(246), MinWidth = 0, MaxWidth = 350 };
        private readonly ColumnDefinition detailColumn = new ColumnDefinition { Width = new GridLength(0) };
        private readonly TextBox search = new TextBox();
        private readonly ListBox contactsList = new ListBox();
        private readonly Button sessionsTab = MakeButton("会话");
        private readonly Button contactsTab = MakeButton("联系人");
        private readonly Button showNavigation = MakeButton("☰");
        private readonly Button hideNavigation = MakeButton("‹");
        private readonly Button detailsButton = MakeButton("会话详情");
        private readonly Button jump = MakeButton("↓");
        private readonly TextBlock navHeading = NativeStyle.Label("项目与会话", 12);
        private readonly TextBlock navEmpty = NativeStyle.Label("", 12);
        private readonly TextBlock searchHint = NativeStyle.Label("搜索项目或会话", 12);
        private readonly TextBlock projectTitle = NativeStyle.Label("", 11);
        private readonly TextBlock greeting = NativeStyle.Label("", 26, true);
        private readonly TextBlock greetingHint = NativeStyle.Label("", 13);
        private readonly TextBlock inputHint = NativeStyle.Label("", 14);
        private readonly TextBlock memberList = NativeStyle.Label("", 13);
        private readonly TextBlock connectionLabel = NativeStyle.Label("正在连接", 11);
        private readonly Border activityDot = new Border { Width = 7, Height = 7, CornerRadius = new CornerRadius(4), Margin = new Thickness(0, 0, 6, 0) };
        private readonly Dictionary<string, Contact> knownContacts = new Dictionary<string, Contact>();
        private ICollectionView roomView;
        private Room[] workspaceRooms = new Room[0];
        private bool showingContacts, navVisible = true, detailsVisible, contactsLoaded;
        private Grid workspace;
        private FrameworkElement sidebar, details, emptyView, inputCard;
        private Border activity;
        private GridSplitter navDivider;
        private double sidebarWidth = 246;
        private Task contactsWork = Task.FromResult(0), detailWork = Task.FromResult(0);
        private int detailRequest;

        private UIElement BuildWorkspace()
        {
            workspace = new Grid { Background = NativeStyle.Canvas };
            workspace.ColumnDefinitions.Add(navigationColumn);
            workspace.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(5) });
            workspace.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            workspace.ColumnDefinitions.Add(detailColumn);
            sidebar = BuildSidebar();
            workspace.Children.Add(sidebar);
            navDivider = new GridSplitter { Width = 5, HorizontalAlignment = HorizontalAlignment.Stretch,
                VerticalAlignment = VerticalAlignment.Stretch, Background = NativeStyle.Side,
                ResizeDirection = GridResizeDirection.Columns, ResizeBehavior = GridResizeBehavior.PreviousAndNext };
            navDivider.DragCompleted += (sender, args) => { sidebarWidth = navigationColumn.ActualWidth; ArrangeDetails(); };
            Grid.SetColumn(navDivider, 1);
            workspace.Children.Add(navDivider);
            var chat = BuildChat();
            Grid.SetColumn(chat, 2);
            workspace.Children.Add(chat);
            details = BuildDetails();
            workspace.Children.Add(details);
            return workspace;
        }

        private FrameworkElement BuildSidebar()
        {
            var side = new DockPanel { Margin = new Thickness(13, 12, 10, 10) };
            var top = new StackPanel();
            var brand = new DockPanel { Margin = new Thickness(2, 0, 0, 12) };
            NativeStyle.Dress(hideNavigation, flat: true);
            hideNavigation.Margin = new Thickness();
            NameControl(hideNavigation, "收起侧栏");
            DockPanel.SetDock(hideNavigation, Dock.Right);
            brand.Children.Add(hideNavigation);
            var identity = new StackPanel { Orientation = Orientation.Horizontal };
            identity.Children.Add(NativeStyle.Mark(28));
            var wordmark = NativeStyle.Label("AnY", 21, true);
            wordmark.Margin = new Thickness(8, 0, 0, 0);
            identity.Children.Add(wordmark);
            brand.Children.Add(identity);
            top.Children.Add(brand);
            NativeStyle.Dress(create, primary: true);
            create.Content = "＋  新建会话";
            NameControl(create, "新建会话");
            create.Margin = new Thickness(0, 0, 0, 8);
            top.Children.Add(create);

            search.Background = Brushes.Transparent;
            search.Foreground = NativeStyle.Ink;
            search.BorderThickness = new Thickness(0);
            search.Padding = new Thickness(7, 5, 7, 5);
            var box = new Grid();
            searchHint.Margin = new Thickness(8, 0, 0, 0);
            searchHint.IsHitTestVisible = false;
            box.Children.Add(search);
            box.Children.Add(searchHint);
            search.TextChanged += (sender, args) => { searchHint.Visibility = search.Text.Length == 0 ? Visibility.Visible : Visibility.Collapsed; FilterNavigation(); };
            NameControl(search, "搜索项目或会话");
            search.PreviewKeyDown += (sender, args) =>
            {
                if (args.Key != Key.Enter || showingContacts || search.Text.Trim().Length == 0
                    || rooms.Items.Count == 0 || !rooms.IsEnabled) return;
                rooms.SelectedIndex = 0;
                rooms.ScrollIntoView(rooms.SelectedItem);
                if (composer.IsEnabled) composer.Focus();
                args.Handled = true;
            };
            var searchCard = NativeStyle.Card(box, NativeStyle.Surface, NativeStyle.Line, 8);
            searchCard.Margin = new Thickness(0, 0, 0, 8);
            top.Children.Add(searchCard);

            var tabs = new System.Windows.Controls.Primitives.UniformGrid { Columns = 2, Margin = new Thickness(3) };
            tabs.Children.Add(sessionsTab);
            tabs.Children.Add(contactsTab);
            var tabCard = NativeStyle.Card(tabs, NativeStyle.Soft, NativeStyle.Line, 9);
            tabCard.Margin = new Thickness(0, 0, 0, 12);
            top.Children.Add(tabCard);
            navHeading.Margin = new Thickness(6, 0, 0, 6);
            top.Children.Add(navHeading);
            DockPanel.SetDock(top, Dock.Top);
            side.Children.Add(top);

            var foot = new StackPanel { Margin = new Thickness(0, 6, 0, 0) };
            foot.Children.Add(new Border { Height = 1, Background = NativeStyle.Line, Margin = new Thickness(0, 0, 0, 7) });
            var account = new DockPanel();
            var user = NativeStyle.Card(NativeStyle.Label("本", 12, true), NativeStyle.Surface, NativeStyle.Line, 8);
            user.Padding = new Thickness(8, 5, 8, 5);
            user.Margin = new Thickness(3, 0, 9, 0);
            account.Children.Add(user);
            var accountText = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            accountText.Children.Add(NativeStyle.Label("本机用户", 13, true));
            accountText.Children.Add(connectionLabel);
            account.Children.Add(accountText);
            foot.Children.Add(account);
            var commands = new WrapPanel { Margin = new Thickness(0, 6, 0, 0) };
            foreach (var button in new[] { refresh, browser })
            {
                NativeStyle.Dress(button, flat: true);
                button.Padding = new Thickness(6, 3, 6, 3);
                button.FontSize = 11;
                commands.Children.Add(button);
            }
            foot.Children.Add(commands);
            DockPanel.SetDock(foot, Dock.Bottom);
            side.Children.Add(foot);

            var listings = new Grid();
            NativeStyle.List(rooms, true);
            rooms.ItemTemplate = NativeStyle.TextRow(typeof(Room), "DisplayName");
            var groupHeader = new FrameworkElementFactory(typeof(TextBlock));
            groupHeader.SetBinding(TextBlock.TextProperty, new Binding("Name.name"));
            groupHeader.SetValue(TextBlock.ForegroundProperty, NativeStyle.Accent);
            groupHeader.SetValue(TextBlock.FontWeightProperty, FontWeights.SemiBold);
            groupHeader.SetValue(TextBlock.FontSizeProperty, 12.0);
            groupHeader.SetValue(FrameworkElement.MarginProperty, new Thickness(7, 10, 0, 3));
            rooms.GroupStyle.Add(new GroupStyle { HeaderTemplate = new DataTemplate { VisualTree = groupHeader } });
            VirtualizingPanel.SetIsVirtualizingWhenGrouping(rooms, true);
            NameControl(rooms, "会话列表");
            listings.Children.Add(rooms);
            NativeStyle.List(contactsList, true);
            contactsList.ItemTemplate = NativeStyle.TextRow(typeof(Contact), "Name", "Summary");
            NameControl(contactsList, "联系人列表");
            listings.Children.Add(contactsList);
            navEmpty.TextWrapping = TextWrapping.Wrap;
            navEmpty.VerticalAlignment = VerticalAlignment.Top;
            navEmpty.Margin = new Thickness(6, 8, 4, 0);
            navEmpty.IsHitTestVisible = false;
            listings.Children.Add(navEmpty);
            side.Children.Add(listings);
            return new Border { Child = side, Background = NativeStyle.Side };
        }

        private FrameworkElement BuildChat()
        {
            var chat = new DockPanel();
            var top = new DockPanel { Margin = new Thickness(12, 8, 12, 8), MinHeight = 36 };
            NativeStyle.Dress(detailsButton);
            DockPanel.SetDock(detailsButton, Dock.Right);
            top.Children.Add(detailsButton);
            NativeStyle.Dress(showNavigation, flat: true);
            NameControl(showNavigation, "展开侧栏");
            top.Children.Add(showNavigation);
            historyTitle.FontSize = 17;
            historyTitle.Foreground = NativeStyle.Ink;
            historyTitle.TextTrimming = TextTrimming.CharacterEllipsis;
            historyTitle.Text = "会话";
            var heading = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            heading.Children.Add(projectTitle);
            heading.Children.Add(historyTitle);
            top.Children.Add(heading);
            var header = new Border { Child = top, Background = NativeStyle.Surface,
                BorderBrush = NativeStyle.Line, BorderThickness = new Thickness(0, 0, 0, 1) };
            DockPanel.SetDock(header, Dock.Top);
            chat.Children.Add(header);

            var footer = new StackPanel { MaxWidth = 824, Margin = new Thickness(22, 4, 22, 10) };
            var liveBar = new DockPanel { Margin = new Thickness(0, 0, 0, 6) };
            var liveHeader = new DockPanel { Margin = new Thickness(0, 0, 0, 4) };
            NativeStyle.Dress(stop, flat: true);
            stop.Padding = new Thickness(6, 2, 6, 2);
            stop.FontSize = 11;
            DockPanel.SetDock(stop, Dock.Right);
            liveHeader.Children.Add(stop);
            var liveLabel = NativeStyle.Label("●  正在处理", 12, true);
            liveLabel.Foreground = NativeStyle.Amber;
            liveHeader.Children.Add(liveLabel);
            DockPanel.SetDock(liveHeader, Dock.Top);
            liveBar.Children.Add(liveHeader);
            progress.Foreground = NativeStyle.Ink;
            progress.FontSize = 13;
            progressPane.Content = progress;
            progressPane.MaxHeight = 125;
            progressPane.Visibility = Visibility.Visible;
            AutomationProperties.SetAutomationId(progress, "LiveReply");
            liveBar.Children.Add(progressPane);
            activity = NativeStyle.Card(liveBar, NativeStyle.Surface, NativeStyle.Line, 10);
            activity.Padding = new Thickness(10, 2, 10, 3);
            activity.Margin = new Thickness(0, 0, 0, 7);
            footer.Children.Add(activity);

            var input = new DockPanel();
            var tools = new DockPanel();
            NativeStyle.Dress(send, primary: true);
            send.Content = "↑";
            send.FontSize = 20;
            send.Padding = new Thickness(10, 0, 10, 0);
            NameControl(send, "发送");
            send.ToolTip = "发送 (Ctrl+Enter)";
            DockPanel.SetDock(send, Dock.Right);
            tools.Children.Add(send);
            NativeStyle.Dress(attach, flat: true);
            attach.Content = "＋";
            attach.FontSize = 18;
            NameControl(attach, "添加附件");
            tools.Children.Add(attach);
            NativeStyle.Dress(clearAttachments, flat: true);
            clearAttachments.FontSize = 11;
            tools.Children.Add(clearAttachments);
            attachmentNames.Foreground = NativeStyle.Muted;
            attachmentNames.FontSize = 12;
            tools.Children.Add(attachmentNames);
            DockPanel.SetDock(tools, Dock.Bottom);
            input.Children.Add(tools);
            var editor = new Grid();
            composer.Background = Brushes.Transparent;
            composer.Foreground = NativeStyle.Ink;
            composer.BorderThickness = new Thickness(0);
            composer.Padding = new Thickness(4, 6, 4, 6);
            composer.MinHeight = 58;
            composer.MaxHeight = 140;
            composer.VerticalScrollBarVisibility = ScrollBarVisibility.Auto;
            NameControl(composer, "消息输入");
            editor.Children.Add(composer);
            inputHint.IsHitTestVisible = false;
            inputHint.Margin = new Thickness(6, 9, 0, 0);
            inputHint.VerticalAlignment = VerticalAlignment.Top;
            editor.Children.Add(inputHint);
            input.Children.Add(editor);
            var card = NativeStyle.Card(input, NativeStyle.Surface, NativeStyle.Line, 14);
            card.Padding = new Thickness(8, 2, 8, 7);
            composer.GotKeyboardFocus += (sender, args) => card.BorderBrush = NativeStyle.Accent;
            composer.LostKeyboardFocus += (sender, args) => card.BorderBrush = NativeStyle.Line;
            inputCard = card;
            footer.Children.Add(card);

            var meta = new DockPanel { Margin = new Thickness(0, 6, 0, 0) };
            var shortcut = NativeStyle.Label("Ctrl+Enter 发送", 11);
            DockPanel.SetDock(shortcut, Dock.Right);
            meta.Children.Add(shortcut);
            status.FontSize = 11;
            status.Foreground = NativeStyle.Muted;
            status.TextWrapping = TextWrapping.NoWrap;
            status.TextTrimming = TextTrimming.CharacterEllipsis;
            status.VerticalAlignment = VerticalAlignment.Center;
            status.SetBinding(ToolTipProperty, new Binding("Text") { Source = status });
            meta.Children.Add(status);
            footer.Children.Add(meta);
            DockPanel.SetDock(footer, Dock.Bottom);
            chat.Children.Add(footer);

            var feed = new Grid();
            NativeStyle.List(messages, false);
            messages.ItemTemplate = ChatMessageTemplate();
            messages.ItemsSource = rows;
            messages.Padding = new Thickness(14, 16, 14, 14);
            messages.AddHandler(ScrollViewer.ScrollChangedEvent, new ScrollChangedEventHandler((sender, args) =>
            {
                if (args.VerticalChange != 0 && args.ExtentHeightChange == 0)
                {
                    follow = args.VerticalOffset + args.ViewportHeight >= args.ExtentHeight - 1;
                    UpdateWorkspaceControls();
                }
            }));
            messages.AddHandler(Button.ClickEvent, new RoutedEventHandler((sender, args) =>
            {
                var button = args.OriginalSource as Button;
                var file = button == null ? null : button.DataContext as Attachment;
                if (file != null && mutation.IsCompleted) mutation = DownloadAsync(file);
            }));
            NameControl(messages, "会话消息");
            feed.Children.Add(messages);
            var welcome = new StackPanel { HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center,
                Margin = new Thickness(18) };
            welcome.Children.Add(NativeStyle.Mark(47));
            foreach (var label in new[] { greeting, greetingHint })
            {
                label.TextAlignment = TextAlignment.Center;
                label.TextWrapping = TextWrapping.Wrap;
                label.Margin = new Thickness(0, 8, 0, 0);
                welcome.Children.Add(label);
            }
            emptyView = welcome;
            feed.Children.Add(welcome);
            NativeStyle.Dress(jump);
            NameControl(jump, "跳到最新消息");
            jump.HorizontalAlignment = HorizontalAlignment.Right;
            jump.VerticalAlignment = VerticalAlignment.Bottom;
            jump.Margin = new Thickness(0, 0, 22, 8);
            feed.Children.Add(jump);
            chat.Children.Add(feed);
            return chat;
        }

        private FrameworkElement BuildDetails()
        {
            var close = MakeButton("×");
            NameControl(close, "关闭会话详情");
            NativeStyle.Dress(close, flat: true);
            close.Click += (sender, args) => ToggleDetails(false);
            var top = new DockPanel { Margin = new Thickness(0, 0, 0, 12) };
            DockPanel.SetDock(close, Dock.Right);
            top.Children.Add(close);
            top.Children.Add(NativeStyle.Label("会话详情", 16, true));
            var list = new StackPanel { Margin = new Thickness(14) };
            list.Children.Add(top);
            var activeLabel = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 0, 0, 18) };
            activeLabel.Children.Add(activityDot);
            activeLabel.Children.Add(NativeStyle.Label("本机 AnY 后台"));
            list.Children.Add(activeLabel);
            list.Children.Add(NativeStyle.Label("成员", 13, true));
            memberList.TextWrapping = TextWrapping.Wrap;
            memberList.Margin = new Thickness(0, 6, 0, 12);
            list.Children.Add(memberList);
            NativeStyle.Dress(members);
            list.Children.Add(members);
            return new Border { Background = NativeStyle.Surface, BorderBrush = NativeStyle.Line, BorderThickness = new Thickness(1, 0, 0, 0),
                Child = new ScrollViewer { Content = list, VerticalScrollBarVisibility = ScrollBarVisibility.Auto } };
        }

        private static DataTemplate ChatMessageTemplate()
        {
            var stack = new FrameworkElementFactory(typeof(DockPanel));
            stack.SetValue(FrameworkElement.MaxWidthProperty, 796.0);
            stack.SetValue(FrameworkElement.MarginProperty, new Thickness(7, 2, 7, 14));
            var avatar = NativeStyle.Rounded(NativeStyle.AvatarFill, NativeStyle.Line, 8, new Thickness());
            avatar.Name = "Avatar";
            avatar.SetValue(DockPanel.DockProperty, Dock.Left);
            avatar.SetValue(FrameworkElement.WidthProperty, 28.0);
            avatar.SetValue(FrameworkElement.HeightProperty, 28.0);
            avatar.SetValue(FrameworkElement.VerticalAlignmentProperty, VerticalAlignment.Top);
            avatar.SetValue(FrameworkElement.MarginProperty, new Thickness(0, 0, 9, 0));
            var letter = new FrameworkElementFactory(typeof(TextBlock));
            letter.SetBinding(TextBlock.TextProperty, new Binding("Avatar"));
            letter.SetValue(TextBlock.ForegroundProperty, NativeStyle.Accent);
            letter.SetValue(TextBlock.FontWeightProperty, FontWeights.Bold);
            letter.SetValue(FrameworkElement.HorizontalAlignmentProperty, HorizontalAlignment.Center);
            letter.SetValue(FrameworkElement.VerticalAlignmentProperty, VerticalAlignment.Center);
            avatar.AppendChild(letter);
            stack.AppendChild(avatar);
            var bubble = NativeStyle.Rounded(NativeStyle.Surface, NativeStyle.Line, 12, new Thickness(13, 9, 13, 10));
            bubble.Name = "Bubble";
            bubble.SetValue(FrameworkElement.HorizontalAlignmentProperty, HorizontalAlignment.Left);
            var contents = new FrameworkElementFactory(typeof(StackPanel));
            var byline = new FrameworkElementFactory(typeof(StackPanel));
            byline.Name = "Byline";
            byline.SetValue(StackPanel.OrientationProperty, Orientation.Horizontal);
            var author = new FrameworkElementFactory(typeof(TextBlock));
            author.SetBinding(TextBlock.TextProperty, new Binding("Author"));
            author.SetValue(TextBlock.FontWeightProperty, FontWeights.SemiBold);
            author.SetValue(TextBlock.ForegroundProperty, NativeStyle.Ink);
            byline.AppendChild(author);
            var time = new FrameworkElementFactory(typeof(TextBlock));
            time.SetBinding(TextBlock.TextProperty, new Binding("time"));
            time.SetValue(TextBlock.ForegroundProperty, NativeStyle.Muted);
            time.SetValue(TextBlock.FontSizeProperty, 11.0);
            time.SetValue(FrameworkElement.MarginProperty, new Thickness(8, 2, 0, 0));
            byline.AppendChild(time);
            contents.AppendChild(byline);
            var body = new FrameworkElementFactory(typeof(TextBox));
            body.Name = "Body";
            body.SetBinding(TextBox.TextProperty, new Binding("DisplayText") { Mode = BindingMode.OneWay });
            body.SetValue(TextBox.IsReadOnlyProperty, true);
            body.SetValue(TextBox.TextWrappingProperty, TextWrapping.Wrap);
            body.SetValue(TextBox.BorderThicknessProperty, new Thickness(0));
            body.SetValue(TextBox.BackgroundProperty, Brushes.Transparent);
            body.SetValue(TextBox.ForegroundProperty, NativeStyle.Ink);
            body.SetValue(FrameworkElement.MarginProperty, new Thickness(-2, 3, -2, 0));
            contents.AppendChild(body);
            var file = new FrameworkElementFactory(typeof(Button));
            file.SetBinding(ContentControl.ContentProperty, new Binding("name") { StringFormat = "保存 {0}" });
            file.SetBinding(UIElement.IsEnabledProperty, new Binding("CanDownload"));
            file.SetValue(FrameworkElement.HorizontalAlignmentProperty, HorizontalAlignment.Left);
            file.SetValue(FrameworkElement.MarginProperty, new Thickness(0, 4, 0, 0));
            file.SetValue(Control.PaddingProperty, new Thickness(6, 2, 6, 2));
            var files = new FrameworkElementFactory(typeof(ItemsControl));
            files.SetBinding(ItemsControl.ItemsSourceProperty, new Binding("VisibleAttachments"));
            files.SetValue(ItemsControl.ItemTemplateProperty, new DataTemplate(typeof(Attachment)) { VisualTree = file });
            contents.AppendChild(files);
            bubble.AppendChild(contents);
            stack.AppendChild(bubble);
            var template = new DataTemplate(typeof(Message)) { VisualTree = stack };
            var mine = new DataTrigger { Binding = new Binding("IsMine"), Value = true };
            mine.Setters.Add(new Setter(UIElement.VisibilityProperty, Visibility.Collapsed, "Avatar"));
            mine.Setters.Add(new Setter(FrameworkElement.HorizontalAlignmentProperty, HorizontalAlignment.Right, "Bubble"));
            mine.Setters.Add(new Setter(Border.BackgroundProperty, NativeStyle.User, "Bubble"));
            mine.Setters.Add(new Setter(Border.BorderBrushProperty, NativeStyle.UserLine, "Bubble"));
            template.Triggers.Add(mine);
            var system = new DataTrigger { Binding = new Binding("IsSystem"), Value = true };
            system.Setters.Add(new Setter(UIElement.VisibilityProperty, Visibility.Collapsed, "Avatar"));
            system.Setters.Add(new Setter(UIElement.VisibilityProperty, Visibility.Collapsed, "Byline"));
            system.Setters.Add(new Setter(FrameworkElement.HorizontalAlignmentProperty, HorizontalAlignment.Center, "Bubble"));
            system.Setters.Add(new Setter(Border.BackgroundProperty, NativeStyle.Soft, "Bubble"));
            system.Setters.Add(new Setter(Control.ForegroundProperty, NativeStyle.Muted, "Body"));
            system.Setters.Add(new Setter(Control.FontSizeProperty, 12.0, "Body"));
            template.Triggers.Add(system);
            return template;
        }

        private static void NameControl(FrameworkElement control, string name)
        {
            AutomationProperties.SetName(control, name);
            if (control is Button) control.ToolTip = name;
        }

        private void WireWorkspace()
        {
            sessionsTab.Click += (sender, args) => ShowContacts(false);
            contactsTab.Click += (sender, args) => ShowContacts(true);
            hideNavigation.Click += (sender, args) => ToggleNavigation(false);
            showNavigation.Click += (sender, args) => ToggleNavigation(true);
            detailsButton.Click += (sender, args) => ToggleDetails(!detailsVisible);
            SizeChanged += (sender, args) => ArrangeDetails();
            jump.Click += (sender, args) =>
            {
                follow = true;
                if (rows.Count > 0) messages.ScrollIntoView(rows[rows.Count - 1]);
                UpdateWorkspaceControls();
            };
            PreviewKeyDown += (sender, args) =>
            {
                if (args.Key == Key.Escape && detailsVisible)
                {
                    ToggleDetails(false);
                    detailsButton.Focus();
                    args.Handled = true;
                }
                if (Keyboard.Modifiers != ModifierKeys.Control) return;
                if (args.Key == Key.K)
                {
                    ToggleNavigation(true);
                    search.Focus();
                    search.SelectAll();
                    args.Handled = true;
                }
                if (args.Key == Key.Enter && composer.IsKeyboardFocusWithin && send.IsEnabled && mutation.IsCompleted)
                {
                    mutation = SendAsync();
                    args.Handled = true;
                }
            };
            ToggleNavigation(true);
            ToggleDetails(false);
            ShowContacts(false);
            UpdateWorkspaceRoom();
        }

        private void ToggleNavigation(bool open)
        {
            if (navVisible && navigationColumn.ActualWidth >= 150) sidebarWidth = navigationColumn.ActualWidth;
            navVisible = open;
            navigationColumn.MinWidth = open ? 150 : 0;
            navigationColumn.Width = new GridLength(open ? sidebarWidth : 0);
            workspace.ColumnDefinitions[1].Width = new GridLength(open ? 5 : 0);
            sidebar.Visibility = navDivider.Visibility = open ? Visibility.Visible : Visibility.Collapsed;
            showNavigation.Visibility = open ? Visibility.Collapsed : Visibility.Visible;
            ArrangeDetails();
        }

        private void ArrangeDetails()
        {
            var width = ActualWidth > 0 ? ActualWidth : Width;
            var overlay = width < (navVisible ? Math.Max(sidebarWidth, navigationColumn.ActualWidth) + 630 : 700);
            detailColumn.Width = new GridLength(detailsVisible && !overlay ? 232 : 0);
            Grid.SetColumn(details, overlay ? 2 : 3);
            details.Width = overlay ? 232 : Double.NaN;
            details.HorizontalAlignment = overlay ? HorizontalAlignment.Right : HorizontalAlignment.Stretch;
        }

        private void ToggleDetails(bool open)
        {
            detailsVisible = open;
            details.Visibility = open ? Visibility.Visible : Visibility.Collapsed;
            detailsButton.Content = open ? "收起详情" : "会话详情";
            ArrangeDetails();
            if (open) detailWork = LoadDetailsAsync(detailWork);
            else detailRequest++;
        }

        private void UpdateWorkspaceRoom()
        {
            var group = active == null ? null : active.ProjectName;
            projectTitle.Text = group ?? "";
            projectTitle.Visibility = group == null ? Visibility.Collapsed : Visibility.Visible;
            greeting.Text = active == null ? "今天想和谁一起推进？" : "开始这场会话";
            greetingHint.Text = active == null ? "创建会话后，就可以邀请成员一起协作。" :
                active.archived ? "这场会话已归档。" : "写下要讨论的问题，输入 @ 点名成员。";
            if (active != null && active.archived) greeting.Text = "会话已归档";
            if (detailsVisible) detailWork = LoadDetailsAsync(detailWork);
        }

        private async Task LoadDetailsAsync(Task previous)
        {
            var request = ++detailRequest;
            var room = active;
            memberList.Text = room == null ? "选择会话后查看成员。" : "正在读取成员…";
            try
            {
                await previous;
                if (room == null || request != detailRequest || closing) return;
                await contactsWork;
                var state = await core.StateAsync(room.id, lifetime.Token);
                if (request != detailRequest || closing) return;
                var names = (state.participants ?? new string[0]).Select(ContactName).ToArray();
                memberList.Text = names.Length == 0 ? "这场会话还没有成员。" : String.Join("\n", names);
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing && request == detailRequest) memberList.Text = Describe(error);
            }
        }

        private Room[] SetRoomListing(RoomList listing)
        {
            var projects = (listing.projects ?? new Project[0]).ToDictionary(project => project.id);
            workspaceRooms = listing.rooms ?? new Room[0];
            foreach (var room in workspaceRooms)
            {
                Project project;
                if (room.project != null && projects.TryGetValue(room.project, out project)) room.ProjectInfo = project;
            }
            var arranged = workspaceRooms.OrderBy(room => room.archived ? 2 : room.ProjectName == null ? 0 : 1).ToArray();
            roomView = new ListCollectionView(arranged);
            roomView.GroupDescriptions.Add(new PropertyGroupDescription("Group"));
            roomView.Filter = item => Matches((Room)item);
            rooms.ItemsSource = roomView;
            RefreshNavigationHint();
            return workspaceRooms;
        }

        private bool Matches(Room room)
        {
            return ContainsQuery(room.DisplayName) || ContainsQuery(room.Group.name);
        }

        private bool ContainsQuery(string value)
        {
            return value != null && value.IndexOf(search.Text.Trim(), StringComparison.CurrentCultureIgnoreCase) >= 0;
        }

        private void FilterNavigation()
        {
            if (showingContacts)
                contactsList.ItemsSource = knownContacts.Values.Where(contact => ContainsQuery(contact.Name) || ContainsQuery(contact.id))
                    .OrderByDescending(contact => contact.enabled).ThenBy(contact => contact.Name).ToArray();
            else if (roomView != null)
            {
                var prior = loadingRooms;
                loadingRooms = true;
                try
                {
                    roomView.Refresh();
                    rooms.SelectedItem = active;
                }
                finally { loadingRooms = prior; }
            }
            RefreshNavigationHint();
        }

        private void RefreshNavigationHint()
        {
            var count = showingContacts ? contactsList.Items.Count : rooms.Items.Count;
            navEmpty.Visibility = count > 0 ? Visibility.Collapsed : Visibility.Visible;
            navEmpty.Text = showingContacts && !contactsLoaded ? "正在读取联系人…" :
                search.Text.Trim().Length > 0 ? "没有匹配的结果" : showingContacts ? "暂无联系人" : "暂无会话";
        }

        private void ShowContacts(bool show)
        {
            showingContacts = show;
            NativeStyle.Dress(sessionsTab, flat: show);
            NativeStyle.Dress(contactsTab, flat: !show);
            sessionsTab.Margin = new Thickness(0, 0, 3, 0);
            contactsTab.Margin = new Thickness();
            rooms.Visibility = show ? Visibility.Collapsed : Visibility.Visible;
            contactsList.Visibility = show ? Visibility.Visible : Visibility.Collapsed;
            navHeading.Text = show ? "全部联系人" : "项目与会话";
            searchHint.Text = show ? "搜索联系人" : "搜索项目或会话";
            search.ToolTip = show ? "搜索联系人" : "搜索项目或会话";
            NameControl(search, (string)search.ToolTip);
            search.Clear();
            FilterNavigation();
            if (show && connected && contactsWork.IsCompleted) contactsWork = LoadContactsAsync();
        }

        private async Task LoadContactsAsync()
        {
            try
            {
                var result = await core.ContactsAsync(lifetime.Token);
                if (closing) return;
                knownContacts.Clear();
                foreach (var contact in result.agents ?? new Contact[0])
                    if (!String.IsNullOrEmpty(contact.id)) knownContacts[contact.id] = contact;
                contactsLoaded = true;
                if (showingContacts) FilterNavigation();
                for (var i = 0; i < rows.Count; i++)
                {
                    var item = rows[i];
                    var name = ContactName(item.speaker);
                    if (item.Author != name)
                        rows[i] = new Message { id = item.id, time = item.time, speaker = item.speaker, Author = name,
                            text = item.text, recalled = item.recalled, attachments = item.attachments };
                }
            }
            catch (Exception error)
            {
                if (!IsClientError(error)) throw;
                if (!closing && showingContacts) navEmpty.Text = Describe(error);
            }
        }

        private string ContactName(string id)
        {
            Contact contact;
            return id != null && knownContacts.TryGetValue(id, out contact) ? contact.Name : id;
        }

        private void UpdateWorkspaceControls()
        {
            connectionLabel.Text = connected ? "本机已连接" : loadingRooms ? "正在连接" : "尚未连接";
            activityDot.Background = connected ? NativeStyle.Green : NativeStyle.Muted;
            activity.Visibility = busy ? Visibility.Visible : Visibility.Collapsed;
            emptyView.Visibility = rows.Count == 0 && !busy ? Visibility.Visible : Visibility.Collapsed;
            inputCard.Visibility = active != null && !active.archived ? Visibility.Visible : Visibility.Collapsed;
            inputHint.Text = "有什么新想法？@ 指定成员";
            inputHint.Visibility = composer.Text.Length == 0 ? Visibility.Visible : Visibility.Collapsed;
            clearAttachments.Visibility = PendingAttachments().Length > 0 ? Visibility.Visible : Visibility.Collapsed;
            jump.Visibility = !follow && rows.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
            contactsTab.IsEnabled = connected && !closing;
        }
    }
}
