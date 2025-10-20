async function getConfig() {
  return new Promise((resolve) => {
    chrome.storage.sync.get({ apiBase: '', apiKey: '', signPath: '/sign' }, (cfg) => resolve(cfg));
  });
}

async function signUrl(url) {
  const cfg = await getConfig();
  if (!cfg.apiBase) {
    return null;
  }
  const endpoint = cfg.apiBase.replace(/\/$/, '') + (cfg.signPath || '/sign');
  const qs = '?url=' + encodeURIComponent(url);
  const headers = {};
  if (cfg.apiKey) headers['x-api-key'] = cfg.apiKey;

  try {
    const res = await fetch(endpoint + qs, { headers, credentials: 'omit', mode: 'cors' });
    if (!res.ok) return null;
    const data = await res.json().catch(() => ({}));
    return data.signed || data.url || null;
  } catch (e) {
    return null;
  }
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg && msg.type === 'SIGN_URL' && msg.url) {
    signUrl(msg.url).then(sendResponse);
    // Keep the message channel open for async response
    return true;
  }
});
