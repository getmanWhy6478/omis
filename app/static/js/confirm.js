(() => {
  // Универсальное подтверждение для форм с атрибутом data-confirm
  document.addEventListener('submit', (e) => {
    const form = e.target;
    if (form.dataset.confirmed === 'true') return;   // уже подтверждено — пропускаем
    const message = form.dataset.confirm;
    if (!message) return;
    e.preventDefault();
    openConfirm(message).then((ok) => {
      if (ok) {
        form.dataset.confirmed = 'true';
        form.requestSubmit();                          // повторная отправка без перехвата
      }
    });
  });

  function openConfirm(message) {
    return new Promise((resolve) => {
      const overlay = document.createElement('div');
      overlay.className = 'confirm-overlay';
      overlay.innerHTML = `
        <div class="confirm-card" role="dialog" aria-modal="true">
          <div class="confirm-title">Подтверждение</div>
          <div class="confirm-text">${message}</div>
          <div class="confirm-actions">
            <button type="button" class="confirm-cancel">Отмена</button>
            <button type="button" class="confirm-ok">Подтвердить</button>
          </div>
        </div>`;
      document.body.appendChild(overlay);
      requestAnimationFrame(() => overlay.classList.add('show'));

      const close = (result) => {
        overlay.classList.remove('show');
        setTimeout(() => overlay.remove(), 150);
        resolve(result);
      };
      overlay.querySelector('.confirm-cancel').onclick = () => close(false);
      overlay.querySelector('.confirm-ok').onclick = () => close(true);
      overlay.addEventListener('click', (ev) => { if (ev.target === overlay) close(false); });
      document.addEventListener('keydown', function esc(ev) {
        if (ev.key === 'Escape') { close(false); document.removeEventListener('keydown', esc); }
      });
    });
  }
})();