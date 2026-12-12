// Load classic scripts in order so their dependencies are ready and a proxy sees one download at a time.
addEventListener('DOMContentLoaded', async () => {
  for (const dependency of document.querySelectorAll('script[type="application/x-any-workspace"][data-src]')) {
    let loaded = false;
    for (let attempt = 0; attempt < 3 && !loaded; attempt++) {
      if (attempt) await new Promise(resolve => setTimeout(resolve, 300 * attempt));
      loaded = await new Promise(resolve => {
        const script = document.createElement('script');
        script.src = dependency.dataset.src;
        script.onload = () => resolve(true);
        script.onerror = () => {
          script.remove();
          resolve(false);
        };
        document.head.append(script);
      });
    }
    if (loaded || dependency.dataset.src.split('?')[0].endsWith('/vendor/katex/katex.min.js')) continue;

    document.getElementById('feed').innerHTML =
      '<div class="workspace-empty" role="status"><h2>AnY 页面加载不完整</h2>'
      + '<p>重新加载后再打开项目和会话。</p><button type="button" id="retryWorkspace">重新加载</button></div>';
    document.getElementById('retryWorkspace').onclick = () => location.reload();
    return;
  }
}, { once: true });
