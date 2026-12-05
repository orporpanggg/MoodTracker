(function () {
  'use strict';

  document.querySelectorAll('[data-journal]').forEach(function (textarea) {
    var counter = textarea.parentElement.querySelector('[data-counter]');
    var max = parseInt(textarea.getAttribute('maxlength'), 10) || 500;
    function update() {
      counter.textContent = textarea.value.length + ' / ' + max;
      counter.classList.toggle('is-over', textarea.value.length >= max);
    }
    textarea.addEventListener('input', update);
    update();
  });

  document.querySelectorAll('.mood-picker__list').forEach(function (list) {
    var checked = list.querySelector('input:checked');
    if (checked && list.scrollWidth > list.clientWidth) {
      var option = checked.closest('.mood-option');
      list.scrollLeft += option.getBoundingClientRect().left - list.getBoundingClientRect().left - 20;
    }
  });

  document.querySelectorAll('[data-entry-form]').forEach(function (form) {
    var slots = Array.prototype.slice.call(form.querySelectorAll('[data-slot]'));
    var addBtn = form.querySelector('[data-add-music]');
    var addLabel = form.querySelector('[data-add-label]');
    var countEl = form.querySelector('[data-music-count]');

    function filledCount() {
      return slots.filter(function (s) { return s.querySelector('[data-url]').value.trim(); }).length;
    }
    function refresh() {
      var spare = slots.filter(function (s) { return s.classList.contains('is-spare'); });
      if (countEl) countEl.textContent = filledCount();
      if (!addBtn) return;
      addBtn.hidden = false;
      var full = spare.length === 0;
      addBtn.setAttribute('aria-disabled', full ? 'true' : 'false');
      if (addLabel) addLabel.textContent = full ? 'เปิดครบ ' + slots.length + ' ช่องแล้ว (สูงสุด ' + slots.length + ' เพลง)' : 'เพิ่มเพลงอีก';
      var countNote = addBtn.querySelector('.btn__count');
      if (countNote) countNote.hidden = full;
    }
    if (addBtn) {
      addBtn.addEventListener('click', function () {
        if (addBtn.getAttribute('aria-disabled') === 'true') return;
        var next = slots.find(function (s) { return s.classList.contains('is-spare'); });
        if (next) {
          next.classList.remove('is-spare');
          next.classList.add('is-new');
          next.querySelector('[data-url]').focus();
        }
        refresh();
      });
    }

    slots.forEach(function (slot) {
      var input = slot.querySelector('[data-url]');
      var btn = slot.querySelector('[data-preview]');
      var box = slot.querySelector('[data-preview-box]');
      var errorEl = slot.querySelector('[data-url-error]');
      var loadingTpl = slot.querySelector('template[data-loading]');
      var titleInput = slot.querySelector('.music-slot__title');
      var request = 0;
      btn.hidden = false;

      function setError(message) {
        slot.classList.toggle('has-error', !!message);
        errorEl.hidden = !message;
        errorEl.querySelector('span').textContent = message || '';
        if (message) {
          input.setAttribute('aria-invalid', 'true');
          input.setAttribute('aria-describedby', errorEl.id);
          errorEl.style.animation = 'none'; void errorEl.offsetWidth; errorEl.style.animation = '';
        } else {
          input.removeAttribute('aria-invalid');
          input.removeAttribute('aria-describedby');
        }
      }
      function setLoading(on) {
        btn.disabled = on;
        btn.setAttribute('aria-busy', on ? 'true' : 'false');
        slot.setAttribute('aria-busy', on ? 'true' : 'false');
        if (on) {
          box.innerHTML = '';
          box.appendChild(loadingTpl.content.cloneNode(true));
          box.hidden = false;
        }
      }

      function preview() {
        var url = input.value.trim();
        var mine = ++request;
        box.innerHTML = '';
        if (!url) { box.hidden = true; setError(''); refresh(); return; }
        setLoading(true);
        fetch('/api/preview-music?url=' + encodeURIComponent(url))
          .then(function (res) { return res.json().then(function (data) { return { ok: res.ok, data: data }; }); })
          .then(function (r) {
            if (mine !== request) return;
            box.innerHTML = '';
            if (!r.ok) {
              box.hidden = true;
              setError(r.data.error || 'อ่านลิงก์เพลงนี้ไม่ได้ ลองกดแชร์ในแอปเพลงแล้วคัดลอกลิงก์มาใหม่');
              return;
            }
            setError('');
            box.hidden = false;
            box.appendChild(buildCard(r.data, (titleInput && titleInput.value.trim()) || r.data.display));
          })
          .catch(function () {
            if (mine !== request) return;
            box.innerHTML = ''; box.hidden = true;
            setError('ตอนนี้โหลดตัวอย่างไม่ได้ (ไม่มีอินเทอร์เน็ต?) แต่ยังบันทึกลิงก์ได้นะ');
          })
          .then(function () { if (mine === request) setLoading(false); });
        refresh();
      }
      btn.addEventListener('click', preview);
      input.addEventListener('change', preview);
      input.addEventListener('input', refresh);
      if (input.value.trim() && errorEl.hidden) preview();
    });
    refresh();

    var submit = form.querySelector('[data-submit]');
    form.addEventListener('submit', function (event) {
      if (submit.classList.contains('is-loading')) { event.preventDefault(); return; }
      submit.classList.add('is-loading');
      submit.setAttribute('aria-busy', 'true');
      submit.setAttribute('aria-label', 'กำลังบันทึก');
    });
    window.addEventListener('pageshow', function () {
      submit.classList.remove('is-loading');
      submit.removeAttribute('aria-busy');
      submit.removeAttribute('aria-label');
    });
  });

  function buildCard(data, title) {
    var card = document.createElement('div');
    card.className = 'music-card tape-host';
    card.setAttribute('data-music', '');
    card.innerHTML =
      '<span class="tape tape--0" aria-hidden="true"></span>' +
      '<div class="music-card__inner">' +
      '<div class="music-card__player"></div>' +
      '<div class="music-card__row">' +
      '<span class="music-card__icon"><svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18V5l11-2v13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="6" cy="18" r="3" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17" cy="16" r="3" fill="none" stroke="currentColor" stroke-width="2"/></svg></span>' +
      '<span class="music-card__text"><span class="music-card__title"></span><span class="music-card__meta"></span></span>' +
      '<span class="chip chip--platform"></span>' +
      '</div></div>';
    card.querySelector('.music-card__player').innerHTML = data.embed_html;
    card.classList.add('is-playing');
    card.querySelector('.music-card__title').textContent = title;
    card.querySelector('.music-card__meta').textContent = data.platform;
    card.querySelector('.chip--platform').textContent = data.platform;
    return card;
  }

  document.querySelectorAll('[data-toggle-player]').forEach(function (btn) {
    btn.addEventListener('click', function (event) {
      var card = btn.closest('[data-music]');
      if (!card || !card.querySelector('[data-player] iframe')) return;
      event.preventDefault();
      card.classList.toggle('is-playing');
    });
  });
})();
