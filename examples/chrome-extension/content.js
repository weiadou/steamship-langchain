(function () {
  const DEFAULT_EXTS = [".zip", ".rar", ".7z", ".mp4", ".mp3", ".pdf"];

  function isDownloadLink(href, allowedExts) {
    try {
      const url = new URL(href, location.href);
      const path = (url.pathname || "").toLowerCase();
      return allowedExts.some((ext) => path.endsWith(ext));
    } catch (e) {
      return false;
    }
  }

  function unique(arr) {
    return Array.from(new Set(arr));
  }

  async function processLinks() {
    const anchors = Array.from(document.querySelectorAll('a[href]'));
    const allowed = DEFAULT_EXTS;

    // Map of href -> [elements]
    const buckets = new Map();
    for (const a of anchors) {
      const href = a.getAttribute('href');
      if (!href) continue;
      const abs = new URL(href, location.href).toString();
      if (!isDownloadLink(abs, allowed)) continue;
      if (!buckets.has(abs)) buckets.set(abs, []);
      buckets.get(abs).push(a);
    }

    const urls = Array.from(buckets.keys());
    if (urls.length === 0) return;

    // Sign links sequentially to be gentle; can batch in background if you control the API
    for (const url of urls) {
      try {
        const signed = await chrome.runtime.sendMessage({ type: 'SIGN_URL', url });
        if (!signed) continue;
        for (const el of buckets.get(url) || []) {
          el.setAttribute('href', signed);
          el.setAttribute('data-signed', '1');
        }
      } catch (e) {
        // Ignore failures to avoid breaking pages
      }
    }
  }

  // Run once after page settles
  if (document.readyState === 'complete' || document.readyState === 'interactive') {
    setTimeout(processLinks, 300);
  } else {
    window.addEventListener('DOMContentLoaded', () => setTimeout(processLinks, 300));
  }
})();
