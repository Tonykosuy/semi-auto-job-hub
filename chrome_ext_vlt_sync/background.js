/* Service Worker: forward user-revealed phone numbers to local Job Hub server. */
const ENDPOINTS = [
  "http://127.0.0.1:8787/api/vieclamtot/save-phone",
  "http://localhost:8787/api/vieclamtot/save-phone"
];

async function postPhoneToJobHub(payload) {
  let lastErr = "Không kết nối được server Job Hub (127.0.0.1:8787).";
  for (const url of ENDPOINTS) {
    try {
      const resp = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.ok && data && data.ok) {
        return { ok: true, data };
      }
      lastErr = (data && data.error) || `HTTP ${resp.status}`;
    } catch (err) {
      lastErr = err && err.message ? err.message : String(err);
    }
  }
  return { ok: false, error: lastErr };
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!msg || msg.type !== "SAVE_VLT_PHONE") return false;
  postPhoneToJobHub(msg.payload || {})
    .then(sendResponse)
    .catch((err) => sendResponse({ ok: false, error: String(err) }));
  return true;
});
