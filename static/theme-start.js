// Apply the saved theme before the browser paints the workspace.
// Light is the product default; an explicit system/light/dark choice wins.
(() => {
  let theme = '';
  try {
    const stored = [localStorage.getItem('any_theme'), localStorage.getItem('cojam_theme')];
    theme = stored.find(value => value === 'light' || value === 'dark' || value === 'system') || '';
  } catch {}
  if (!theme) theme = 'light';

  const el = document.documentElement;
  if (theme === 'system') delete el.dataset.theme;
  else el.dataset.theme = theme;

  const colorScheme = document.querySelector('meta[name="color-scheme"]');
  if (colorScheme) colorScheme.content = theme === 'system' ? 'light dark' : theme;
  document.querySelectorAll('meta[name="theme-color"][data-system-media]').forEach(tag => {
    tag.media = theme === 'system' ? tag.dataset.systemMedia : theme === tag.dataset.theme ? 'all' : 'not all';
  });
})();
