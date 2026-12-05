(function () {
  'use strict';
  var btn = document.querySelector('[data-pw-toggle]');
  if (!btn) return;
  var input = document.getElementById(btn.getAttribute('aria-controls'));
  btn.hidden = false;
  btn.addEventListener('click', function () {
    var show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    btn.setAttribute('aria-pressed', String(show));
    btn.setAttribute('aria-label', show ? 'ซ่อนรหัสผ่าน' : 'แสดงรหัสผ่าน');
    btn.querySelector('[data-eye-show]').hidden = show;
    btn.querySelector('[data-eye-hide]').hidden = !show;
    input.focus();
  });
})();
