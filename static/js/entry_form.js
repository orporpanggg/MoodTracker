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

    function refresh() {
      var position = 0;
      slots.forEach(function (slot) {
        var hidden = slot.classList.contains('is-spare');
        var input = slot.querySelector('[data-url]');
        var title = slot.querySelector('.music-slot__title');
        input.disabled = title.disabled = hidden;
        if (hidden) return;
        position += 1;
        input.labels[0].textContent = 'ลิงก์เพลงที่ ' + position;
        title.labels[0].textContent = 'ชื่อเพลงที่ ' + position;
        slot.querySelector('[data-remove-music]').setAttribute('aria-label', 'ลบเพลงที่ ' + position);
      });
      if (countEl) countEl.textContent = position;
      if (!addBtn) return;
      addBtn.hidden = false;
      var full = position === slots.length;
      addBtn.disabled = full;
      if (addLabel) addLabel.textContent = full ? 'เปิดครบ ' + slots.length + ' ช่องแล้ว (สูงสุด ' + slots.length + ' เพลง)' : 'เพิ่มเพลงอีก';
      var countNote = addBtn.querySelector('.btn__count');
      if (countNote) countNote.hidden = full;
    }
    if (addBtn) {
      addBtn.addEventListener('click', function () {
        if (addBtn.disabled) return;
        var next = slots.find(function (s) { return s.classList.contains('is-spare'); });
        if (next) {
          next.classList.remove('is-spare');
          next.classList.add('is-new');
        }
        refresh();
        if (next) next.querySelector('[data-url]').focus();
      });
    }

    slots.forEach(function (slot) {
      var input = slot.querySelector('[data-url]');
      var errorEl = slot.querySelector('[data-url-error]');
      var titleInput = slot.querySelector('.music-slot__title');
      var removeBtn = slot.querySelector('[data-remove-music]');
      var previewBox = slot.querySelector('[data-preview-box]');
      var previewTimer;
      var previewRequest;
      removeBtn.hidden = false;

      function setError(message) {
        slot.classList.toggle('has-error', !!message);
        errorEl.hidden = !message;
        errorEl.querySelector('span').textContent = message || '';
        if (message) {
          input.setAttribute('aria-invalid', 'true');
          input.setAttribute('aria-describedby', errorEl.id);
        } else {
          input.removeAttribute('aria-invalid');
          input.removeAttribute('aria-describedby');
        }
      }

      function clearPreview() {
        window.clearTimeout(previewTimer);
        if (previewRequest) previewRequest.abort();
        previewBox.replaceChildren();
        previewBox.hidden = true;
      }

      async function loadPreview(url) {
        var request = new AbortController();
        previewRequest = request;
        try {
          var response = await fetch('/api/preview-music?url=' + encodeURIComponent(url), {
            signal: request.signal
          });
          var data = await response.json();
          if (request.signal.aborted) return;
          if (!response.ok) {
            setError(data.error);
            return;
          }
          previewBox.appendChild(buildCard(data, titleInput.value.trim() || data.display));
          previewBox.hidden = false;
        } catch (error) {
          if (!request.signal.aborted) setError('ตอนนี้โหลดตัวอย่างเพลงไม่ได้ ลองวางลิงก์ใหม่อีกครั้ง');
        }
      }

      input.addEventListener('input', function () {
        clearPreview();
        setError('');
        var url = input.value.trim();
        if (url && input.validity.valid) {
          previewTimer = window.setTimeout(function () { loadPreview(url); }, 300);
        }
      });

      if (input.value.trim() && errorEl.hidden) loadPreview(input.value.trim());

      removeBtn.addEventListener('click', function () {
        var index = slots.indexOf(slot);
        clearPreview();
        setError('');
        input.value = titleInput.value = '';
        slot.classList.remove('is-new');
        slot.classList.add('is-spare');
        addBtn.before(slot);
        slots.splice(index, 1);
        slots.push(slot);
        refresh();
        var next = slots[index];
        if (next && !next.classList.contains('is-spare')) {
          next.querySelector('[data-url]').focus();
        } else {
          addBtn.focus();
        }
      });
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
    card.querySelector('.music-card__title').textContent = title;
    card.querySelector('.music-card__meta').textContent = data.platform;
    card.querySelector('.chip--platform').textContent = data.platform;
    return card;
  }
})();
