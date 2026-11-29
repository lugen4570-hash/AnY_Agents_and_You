using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace AnY.NativePreview
{
    internal static class NativeStyle
    {
        internal static readonly Brush Canvas = ColorOf(0xf0f4f8), Side = ColorOf(0xe2e9f0),
            Surface = ColorOf(0xf9fbfd), Ink = ColorOf(0x202b37), Muted = ColorOf(0x4d5d6f),
            Line = ColorOf(0xbac8d6), Hover = ColorOf(0xd9e4ee), Soft = ColorOf(0xe5ecf3),
            Primary = ColorOf(0x25374a), OnPrimary = ColorOf(0xf7fbff), Accent = ColorOf(0x315673),
            User = ColorOf(0xe3edf5), UserLine = ColorOf(0x8297ab), Green = ColorOf(0x17765a),
            Amber = ColorOf(0x794d0a), AvatarFill = ColorOf(0xdae7f2);
        private static readonly Brush Clear = Brushes.Transparent;
        private static readonly BitmapImage Logo = LoadLogo();

        private static Brush ColorOf(int rgb)
        {
            var brush = new SolidColorBrush(Color.FromRgb((byte)(rgb >> 16), (byte)(rgb >> 8), (byte)rgb));
            brush.Freeze();
            return brush;
        }

        private static BitmapImage LoadLogo()
        {
            using (var stream = typeof(NativeStyle).Assembly.GetManifestResourceStream("AnY.Logo"))
            {
                var bitmap = new BitmapImage();
                bitmap.BeginInit();
                bitmap.CacheOption = BitmapCacheOption.OnLoad;
                bitmap.StreamSource = stream;
                bitmap.EndInit();
                bitmap.Freeze();
                return bitmap;
            }
        }

        internal static Image Mark(int size)
        {
            return new Image { Source = Logo, Width = size, Height = size };
        }

        internal static TextBlock Label(string value, double size = 13, bool strong = false)
        {
            return new TextBlock { Text = value, FontSize = size, Foreground = strong ? Ink : Muted,
                FontWeight = strong ? FontWeights.SemiBold : FontWeights.Normal, VerticalAlignment = VerticalAlignment.Center };
        }

        internal static Border Card(UIElement child, Brush fill, Brush edge, int radius)
        {
            return new Border { Child = child, Background = fill, BorderBrush = edge,
                BorderThickness = new Thickness(1), CornerRadius = new CornerRadius(radius) };
        }

        internal static FrameworkElementFactory Rounded(Brush fill, Brush edge, int radius, Thickness padding)
        {
            var border = new FrameworkElementFactory(typeof(Border));
            border.SetValue(Border.BackgroundProperty, fill);
            border.SetValue(Border.BorderBrushProperty, edge);
            border.SetValue(Border.BorderThicknessProperty, new Thickness(1));
            border.SetValue(Border.CornerRadiusProperty, new CornerRadius(radius));
            border.SetValue(Border.PaddingProperty, padding);
            return border;
        }

        internal static void Dress(Button button, bool primary = false, bool flat = false)
        {
            button.Background = primary ? Primary : flat ? Clear : Surface;
            button.Foreground = primary ? OnPrimary : Ink;
            button.BorderBrush = primary || flat ? Clear : Line;
            button.BorderThickness = new Thickness(1);
            button.MinHeight = 32;
            button.FontWeight = FontWeights.SemiBold;
            var border = Rounded(Clear, Clear, 8, new Thickness());
            border.Name = "Chrome";
            border.SetValue(Border.BackgroundProperty, new TemplateBindingExtension(Control.BackgroundProperty));
            border.SetValue(Border.BorderBrushProperty, new TemplateBindingExtension(Control.BorderBrushProperty));
            border.SetValue(Border.PaddingProperty, new TemplateBindingExtension(Control.PaddingProperty));
            var presenter = new FrameworkElementFactory(typeof(ContentPresenter));
            presenter.SetValue(FrameworkElement.HorizontalAlignmentProperty, HorizontalAlignment.Center);
            presenter.SetValue(FrameworkElement.VerticalAlignmentProperty, VerticalAlignment.Center);
            border.AppendChild(presenter);
            var template = new ControlTemplate(typeof(Button)) { VisualTree = border };
            var hover = new Trigger { Property = UIElement.IsMouseOverProperty, Value = true };
            hover.Setters.Add(new Setter(Border.BackgroundProperty, primary ? Accent : Hover, "Chrome"));
            template.Triggers.Add(hover);
            var focus = new Trigger { Property = UIElement.IsKeyboardFocusedProperty, Value = true };
            focus.Setters.Add(new Setter(Border.BorderBrushProperty, primary ? OnPrimary : Accent, "Chrome"));
            template.Triggers.Add(focus);
            var disabled = new Trigger { Property = UIElement.IsEnabledProperty, Value = false };
            disabled.Setters.Add(new Setter(UIElement.OpacityProperty, 0.45, "Chrome"));
            template.Triggers.Add(disabled);
            button.Template = template;
        }

        internal static void List(ListBox list, bool selection)
        {
            list.Background = Clear;
            list.BorderThickness = new Thickness(0);
            list.Padding = new Thickness(0);
            list.HorizontalContentAlignment = HorizontalAlignment.Stretch;
            ScrollViewer.SetHorizontalScrollBarVisibility(list, ScrollBarVisibility.Disabled);
            ScrollViewer.SetCanContentScroll(list, true);
            VirtualizingPanel.SetIsVirtualizing(list, true);
            VirtualizingPanel.SetVirtualizationMode(list, VirtualizationMode.Recycling);
            var border = Rounded(Clear, Clear, 8, selection ? new Thickness(8, 7, 8, 7) : new Thickness());
            border.Name = "Row";
            var presenter = new FrameworkElementFactory(typeof(ContentPresenter));
            border.AppendChild(presenter);
            var template = new ControlTemplate(typeof(ListBoxItem)) { VisualTree = border };
            if (selection)
            {
                var hover = new Trigger { Property = UIElement.IsMouseOverProperty, Value = true };
                hover.Setters.Add(new Setter(Border.BackgroundProperty, Hover, "Row"));
                template.Triggers.Add(hover);
                var active = new Trigger { Property = ListBoxItem.IsSelectedProperty, Value = true };
                active.Setters.Add(new Setter(Border.BackgroundProperty, Surface, "Row"));
                active.Setters.Add(new Setter(Border.BorderBrushProperty, Line, "Row"));
                template.Triggers.Add(active);
            }
            list.ItemContainerStyle = new Style(typeof(ListBoxItem));
            list.ItemContainerStyle.Setters.Add(new Setter(Control.TemplateProperty, template));
            if (!selection)
            {
                list.ItemContainerStyle.Setters.Add(new Setter(UIElement.FocusableProperty, false));
                list.ItemContainerStyle.Setters.Add(new Setter(FrameworkElement.FocusVisualStyleProperty, null));
            }
        }

        internal static DataTemplate TextRow(Type type, string text, string detail = null)
        {
            var row = new FrameworkElementFactory(typeof(StackPanel));
            var name = new FrameworkElementFactory(typeof(TextBlock));
            name.SetBinding(TextBlock.TextProperty, new Binding(text));
            name.SetValue(TextBlock.TextTrimmingProperty, TextTrimming.CharacterEllipsis);
            name.SetValue(TextBlock.ForegroundProperty, Ink);
            row.AppendChild(name);
            if (detail != null)
            {
                var meta = new FrameworkElementFactory(typeof(TextBlock));
                meta.SetBinding(TextBlock.TextProperty, new Binding(detail));
                meta.SetValue(TextBlock.TextTrimmingProperty, TextTrimming.CharacterEllipsis);
                meta.SetValue(TextBlock.FontSizeProperty, 11.0);
                meta.SetValue(TextBlock.ForegroundProperty, Muted);
                row.AppendChild(meta);
            }
            return new DataTemplate(type) { VisualTree = row };
        }
    }
}
