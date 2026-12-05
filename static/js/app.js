(function () {
  'use strict';
  var flash = document.querySelector('[data-flash]');
  if (!flash) return;
  var closeBtn = flash.querySelector('[data-flash-close]');
  var timer;
  function close() {
    clearTimeout(timer);
    flash.classList.add('is-leaving');
    var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    setTimeout(function () { flash.remove(); }, reduce ? 0 : 160);
  }
  closeBtn.hidden = false;
  closeBtn.addEventListener('click', close);
  timer = setTimeout(close, flash.querySelector('.flash__badge') ? 6000 : 4000);
  flash.addEventListener('mouseenter', function () { clearTimeout(timer); });
  flash.addEventListener('focusin', function () { clearTimeout(timer); });
})();
