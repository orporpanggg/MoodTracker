(function () {
  'use strict';
  var el = document.getElementById('stats-data');
  if (!el || typeof Chart === 'undefined') return;
  var data = JSON.parse(el.textContent);
  var css = getComputedStyle(document.documentElement);
  function token(name) { return css.getPropertyValue(name).trim(); }
  var INK = token('--ink');
  var TEXT = token('--text');
  var RULE = token('--rule');
  var MUTED = token('--muted');
  var CARD = token('--card');
  var FONT = token('--font-ui');
  var HAND = token('--font-hand');

  Chart.defaults.font.family = FONT;
  Chart.defaults.color = MUTED;
  Chart.defaults.plugins.legend.display = false;
  Chart.defaults.animation = false;
  Chart.defaults.plugins.tooltip.backgroundColor = CARD;
  Chart.defaults.plugins.tooltip.titleColor = INK;
  Chart.defaults.plugins.tooltip.bodyColor = TEXT;
  Chart.defaults.plugins.tooltip.borderColor = RULE;
  Chart.defaults.plugins.tooltip.borderWidth = 1;
  Chart.defaults.plugins.tooltip.cornerRadius = 8;
  Chart.defaults.plugins.tooltip.padding = 10;
  Chart.defaults.plugins.tooltip.titleFont = { family: HAND, size: 15, weight: 'normal' };
  Chart.defaults.plugins.tooltip.bodyFont = { family: FONT, size: 13 };
  Chart.defaults.plugins.tooltip.displayColors = false;

  var isMobile = window.matchMedia('(max-width: 767.98px)').matches;

  var lineCanvas = document.getElementById('daily-chart');
  if (lineCanvas) {
    var daily = data.daily;
    var valueLabels = {
      id: 'dailyValueLabels',
      afterDatasetsDraw: function (chart) {
        var ctx = chart.ctx;
        var points = chart.getDatasetMeta(0).data;
        ctx.save();
        ctx.font = '600 ' + (isMobile ? 11 : 13) + 'px ' + FONT;
        ctx.fillStyle = TEXT;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        points.forEach(function (point, index) {
          var value = daily[index].valence;
          if (value === null) return;
          var position = point.getProps(['x', 'y'], true);
          var label = value > 0 ? '+' + value : String(value);
          var offset = value === 2 ? 12 : -12;
          ctx.fillText(label, position.x, position.y + offset);
        });
        ctx.restore();
      }
    };
    new Chart(lineCanvas, {
      type: 'line',
      data: {
        labels: daily.map(function (d) { return d.day; }),
        datasets: [{
          data: daily.map(function (d) { return d.valence; }),
          spanGaps: false,
          clip: false,
          borderColor: INK,
          borderWidth: isMobile ? 2 : 2.5,
          tension: 0,
          pointRadius: isMobile ? 3.6 : 5.5,
          pointHoverRadius: isMobile ? 5 : 7,
          pointBorderColor: TEXT,
          pointBorderWidth: isMobile ? 1 : 1.5,
          pointBackgroundColor: daily.map(function (d) { return d.mood ? data.colors[d.mood] : 'transparent'; })
        }]
      },
      options: {
        maintainAspectRatio: false,
        layout: { padding: { top: 18, right: 12, left: 8 } },
        scales: {
          y: {
            min: -2, max: 2,
            ticks: { stepSize: isMobile ? 2 : 1, callback: function (v) { return v > 0 ? '+' + v : v; } },
            grid: { color: RULE, lineWidth: 1.5, borderDash: [4, 5] },
            border: { display: false }
          },
          x: {
            grid: { display: false },
            border: { display: false },
            ticks: {
              autoSkip: false, maxRotation: 0,
              callback: function (value, index) {
                var day = index + 1;
                var marks = isMobile ? [1, 10, 20, 30] : [1, 5, 10, 15, 20, 25, 30];
                return marks.indexOf(day) >= 0 || day === daily.length ? day : '';
              }
            }
          }
        },
        plugins: {
          tooltip: {
            callbacks: {
              title: function (items) { return 'วันที่ ' + items[0].label; },
              label: function (item) {
                var d = daily[item.dataIndex];
                return d.mood ? data.labels[d.mood] + ' (valence ' + d.valence + ')' : '';
              }
            }
          }
        }
      },
      plugins: [valueLabels]
    });
  }

})();
