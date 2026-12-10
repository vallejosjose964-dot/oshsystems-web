'use strict';
(() => {
  const button = document.getElementById('wx-copy');
  const id = document.getElementById('wx-id');
  const note = document.getElementById('wx-note');
  const zh = document.documentElement.lang.startsWith('zh');
  button.hidden = false;
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(id.textContent);
      note.textContent = zh ? '微信号已复制。' : 'WeChat ID copied.';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(id);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      note.textContent = zh ? '请复制选中的微信号。' : 'Copy the selected WeChat ID.';
    }
  });
})();
