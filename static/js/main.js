/**
 * Global UI behaviors: one-click copy-to-clipboard for short links.
 */
(function () {
  document.addEventListener("click", function (event) {
    const btn = event.target.closest(".copy-btn");
    if (!btn) return;

    const text = btn.getAttribute("data-copy");
    if (!text) return;

    navigator.clipboard.writeText(text).then(function () {
      const original = btn.innerHTML;
      btn.innerHTML = '<i class="bi bi-check2"></i> Copied!';
      btn.disabled = true;
      setTimeout(function () {
        btn.innerHTML = original;
        btn.disabled = false;
      }, 1500);
    }).catch(function () {
      // Fallback for browsers without clipboard API permissions.
      const textarea = document.createElement("textarea");
      textarea.value = text;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
    });
  });
})();
