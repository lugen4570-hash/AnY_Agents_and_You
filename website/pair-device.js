(() => {
  const endpoint = document.querySelector('meta[name="any-cloud-endpoint"]').content;
  const consent = '2026-11-test';
  const keys = {
    pairing: 'any-pairing-code', oauth: 'any-pairing-oauth',
    token: 'any-mobile-session', installation: 'any-mobile-installation',
  };
  const messages = {
    pair_expired: '配对码已过期或已使用。请在电脑上生成新码后再扫码。',
    pair_account_mismatch: '这个账号与电脑上的账号不同。请改用与电脑相同的登录账号。',
    pair_same_device: '请在另一台设备上打开这条链接。',
    device_limit: '已达到登录设备上限。请先在电脑上将一台设备下线。',
    invalid_code: '验证码错误或已过期，请核对后再试。',
    invalid_callback: '登录授权已失效，请重新选择登录方式。',
    email_failed: '验证码未发送。请核对邮箱是否与电脑账号一致，再试一次。',
    auth_wait: '请求过于频繁，请稍后再试。',
    channel_unavailable: '设备配对暂未开放，请稍后再试。',
    cloud_unavailable: '暂时无法连接 AnY，请检查网络后重试。',
  };
  const get = id => document.getElementById(id);
  const output = get('status');
  const signIn = get('sign-in');
  const methods = get('methods');
  const logout = get('logout');
  const name = get('device-name');
  const agreed = get('consent');
  const email = get('email');
  const pairingFromLink = new URLSearchParams(location.hash.slice(1)).get('pairing');
  const callback = new URLSearchParams(location.search);
  history.replaceState(null, '', location.pathname);
  let pairing;
  let installation;
  let token;

  async function api(action, data = {}, sessionToken = '') {
    try {
      const headers = { 'Content-Type': 'application/json' };
      if (sessionToken) headers.Authorization = 'Bearer ' + sessionToken;
      const response = await fetch(endpoint, {
        method: 'POST', headers, cache: 'no-store', redirect: 'error',
        body: JSON.stringify({ action: 'pair_' + action, ...data }),
        signal: AbortSignal.timeout(20000),
      });
      return await response.json();
    } catch (_) {
      return { error: 'cloud_unavailable' };
    }
  }

  function showError(error) {
    output.textContent = messages[error] || '无法完成登录，请核对资料后再试。';
    if (error === 'pair_expired') {
      signIn.hidden = true;
      sessionStorage.removeItem(keys.pairing);
    }
  }

  async function check() {
    const result = await api('check', { pairing });
    signIn.hidden = !result.ok;
    if (result.ok) output.textContent = '配对码有效，请选择登录方式。';
    else showError(result.error);
  }

  function finish(result) {
    if (!result.token) return showError(result.error);
    localStorage.setItem(keys.token, result.token);
    token = result.token;
    sessionStorage.removeItem(keys.pairing);
    pairing = '';
    signIn.hidden = true;
    logout.hidden = false;
    output.textContent = '此设备已添加。回到电脑可刷新设备列表。';
  }

  function enrollment() {
    name.setCustomValidity(name.value.trim() ? '' : '请输入设备名称。');
    if (!name.reportValidity() || !agreed.reportValidity()) return null;
    return { consent, pairing, installation, name: name.value.trim() };
  }

  async function run(task) {
    methods.disabled = true;
    logout.disabled = true;
    try { await task(); }
    catch (_) { output.textContent = '无法保存登录状态。请在允许网站存储数据的浏览器中重试。'; }
    finally { methods.disabled = false; logout.disabled = false; }
  }

  const hex = bytes => Array.from(bytes, value => value.toString(16).padStart(2, '0')).join('');
  for (const button of document.querySelectorAll('[data-provider]')) {
    button.onclick = () => {
      const data = enrollment();
      if (!data) return;
      void run(async () => {
        const verifier = hex(crypto.getRandomValues(new Uint8Array(32)));
        const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
        const challenge = btoa(String.fromCharCode(...new Uint8Array(digest)))
          .replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
        const result = await api('oauth_start', {
          pairing, consent, provider: button.dataset.provider,
          redirect_to: location.origin + location.pathname, code_challenge: challenge,
        });
        if (!result.authorize) return showError(result.error);
        sessionStorage.setItem(keys.oauth, JSON.stringify({ verifier, name: data.name, pairing }));
        location.assign(result.authorize);
      });
    };
  }

  get('send-code').onclick = () => {
    const data = enrollment();
    if (!data || !email.reportValidity()) return;
    void run(async () => {
      const result = await api('email_send', { consent, pairing, email: email.value });
      if (result.ok) {
        output.textContent = '验证码已发送，请查收邮件。';
        get('code').focus();
      } else showError(result.error);
    });
  };
  get('email-form').onsubmit = event => {
    event.preventDefault();
    const data = enrollment();
    if (!data) return;
    void run(async () => finish(await api('email_verify', {
      ...data, email: email.value, code: get('code').value,
    })));
  };

  logout.onclick = () => void run(async () => {
    const result = await api('logout', {}, token);
    if (!result.ok && result.error !== 'signed_out') return showError(result.error);
    localStorage.removeItem(keys.token);
    token = '';
    logout.hidden = true;
    if (pairing) await check();
    else output.textContent = '已退出此设备的云账号。';
  });

  void run(async () => {
    installation = localStorage.getItem(keys.installation) || crypto.randomUUID();
    localStorage.setItem(keys.installation, installation);
    token = localStorage.getItem(keys.token);
    if (pairingFromLink) sessionStorage.setItem(keys.pairing, pairingFromLink);
    pairing = sessionStorage.getItem(keys.pairing) || '';
    const attempt = JSON.parse(sessionStorage.getItem(keys.oauth) || 'null');
    sessionStorage.removeItem(keys.oauth);
    if (token) {
      const result = await api('session', {}, token);
      if (result.error !== 'signed_out') {
        logout.hidden = false;
        if (result.ok) output.textContent = pairing ? '此设备已有账号登录。若要重新配对，请先退出。' : '此设备已登录 AnY 云账号。';
        else showError(result.error);
        return;
      }
      localStorage.removeItem(keys.token);
      token = '';
    }
    if ((callback.has('code') || callback.has('error')) && attempt?.pairing === pairing) {
      name.value = attempt.name;
      agreed.checked = true;
      if (callback.has('code')) {
        const result = await api('oauth_exchange', {
          pairing, consent, installation, name: attempt.name,
          verifier: attempt.verifier, code: callback.get('code'),
        });
        signIn.hidden = false;
        return finish(result);
      }
      await check();
      if (!signIn.hidden) output.textContent = '登录授权未完成，请重新选择登录方式。';
      return;
    }
    if (pairing) await check();
    else output.textContent = '请用手机相机扫描电脑上「我的设备」中的配对二维码。';
  });
})();
