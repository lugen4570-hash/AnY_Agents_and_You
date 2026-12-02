// Classic scripts share globals. Reload the whole workspace once if a dependency fails to download.
(() => {
  const retryKey = 'any_workspace_startup_retried';
  let scriptFailed = false;
  addEventListener('error', event => {
    const asset = event.target;
    if (asset?.tagName === 'SCRIPT' && asset.getAttribute('src')?.startsWith('/static/')) {
      scriptFailed = true;
    }
  }, true);

  addEventListener('DOMContentLoaded', () => {
    if (!scriptFailed) {
      try { sessionStorage.removeItem(retryKey); } catch {}
      return;
    }

    document.getElementById('feed').innerHTML =
      '<div class="workspace-empty" role="status"><h2>AnY 页面加载不完整</h2>'
      + '<p>重新加载后再打开项目和会话。</p><button type="button" id="retryWorkspace">重新加载</button></div>';
    document.getElementById('retryWorkspace').onclick = () => {
      try { sessionStorage.removeItem(retryKey); } catch {}
      location.reload();
    };

    try {
      if (sessionStorage.getItem(retryKey)) return;
      sessionStorage.setItem(retryKey, '1');
    } catch {
      return;
    }
    location.reload();
  }, { once: true });
})();
