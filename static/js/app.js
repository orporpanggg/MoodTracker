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
  timer = setTimeout(close, 4000);
  flash.addEventListener('mouseenter', function () { clearTimeout(timer); });
  flash.addEventListener('focusin', function () { clearTimeout(timer); });
})();

(function () {
  'use strict';
  var pop = document.querySelector('[data-sticker-pop]');
  if (!pop) return;
  if (typeof pop.showModal === 'function') {
    pop.showModal();
  } else {
    pop.setAttribute('open', '');
    pop.querySelector('form').addEventListener('submit', function (e) {
      e.preventDefault();
      pop.removeAttribute('open');
    });
  }
  pop.addEventListener('click', function (e) {
    if (e.target === pop && pop.close) pop.close();
  });
})();
