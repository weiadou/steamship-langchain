(function () {
  const apiBaseEl = document.getElementById('apiBase');
  const apiKeyEl = document.getElementById('apiKey');
  const signPathEl = document.getElementById('signPath');
  const saveBtn = document.getElementById('save');

  function restore() {
    chrome.storage.sync.get({ apiBase: '', apiKey: '', signPath: '/sign' }, (cfg) => {
      apiBaseEl.value = cfg.apiBase || '';
      apiKeyEl.value = cfg.apiKey || '';
      signPathEl.value = cfg.signPath || '/sign';
    });
  }

  function save() {
    chrome.storage.sync.set({
      apiBase: apiBaseEl.value.trim(),
      apiKey: apiKeyEl.value.trim(),
      signPath: signPathEl.value.trim() || '/sign',
    }, () => {
      saveBtn.textContent = 'Saved!';
      setTimeout(() => (saveBtn.textContent = 'Save'), 1200);
    });
  }

  document.addEventListener('DOMContentLoaded', restore);
  saveBtn.addEventListener('click', save);
})();
