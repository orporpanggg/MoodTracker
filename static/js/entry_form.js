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
      removeBtn.hidden = false;
      input.addEventListener('input', refresh);
      removeBtn.addEventListener('click', function () {
        var index = slots.indexOf(slot);
        input.value = titleInput.value = '';
        input.removeAttribute('aria-invalid');
        input.removeAttribute('aria-describedby');
        errorEl.hidden = true;
        slot.classList.remove('has-error', 'is-new');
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
})();
