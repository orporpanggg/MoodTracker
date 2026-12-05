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
        layout: { padding: { top: 10, right: 10, left: 4 } },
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
      }
    });
  }

  var mapCanvas = document.getElementById('mood-map');
  if (mapCanvas) {
    var counts = {};
    data.points.forEach(function (p) {
      var c = counts[p.mood] || (counts[p.mood] = { n: 0, v: p.valence, a: p.arousal });
      c.n += 1;
    });
    var moods = Object.keys(counts);
    var maxN = Math.max.apply(null, moods.map(function (m) { return counts[m].n; }).concat([1]));
    function jitter(seed) { return ((seed * 9301 + 49297) % 233280) / 233280 * 0.16 - 0.08; }
    var points = moods.map(function (m, i) {
      return { x: counts[m].v + jitter(i + 1), y: counts[m].a + jitter(i + 7), r: 6 + 16 * Math.sqrt(counts[m].n / maxN), mood: m, n: counts[m].n };
    });

    var quadrantPlugin = {
      id: 'quadrants',
      beforeDatasetsDraw: function (chart) {
        var ctx = chart.ctx, a = chart.chartArea, xs = chart.scales.x, ys = chart.scales.y;
        var cx = xs.getPixelForValue(0), cy = ys.getPixelForValue(0);
        ctx.save();
        ctx.strokeStyle = RULE; ctx.lineWidth = 1.5; ctx.setLineDash([4, 5]);
        ctx.beginPath(); ctx.moveTo(cx, a.top + 8); ctx.lineTo(cx, a.bottom - 8);
        ctx.moveTo(a.left + 8, cy); ctx.lineTo(a.right - 8, cy); ctx.stroke();
        ctx.setLineDash([]);
        ctx.strokeRect(a.left, a.top, a.right - a.left, a.bottom - a.top);
        ctx.fillStyle = MUTED; ctx.font = '12px ' + FONT;
        ctx.textAlign = 'right'; ctx.fillText('บวก · พลังสูง', a.right - 12, cy - 10); ctx.fillText('บวก · พลังต่ำ', a.right - 12, cy + 18);
        ctx.textAlign = 'left'; ctx.fillText('ลบ · พลังสูง', a.left + 12, cy - 10); ctx.fillText('ลบ · พลังต่ำ', a.left + 12, cy + 18);
        ctx.restore();
      }
    };

    new Chart(mapCanvas, {
      type: 'bubble',
      data: {
        datasets: [{
          data: points,
          backgroundColor: points.map(function (p) { return data.colors[p.mood] + 'D9'; }),
          borderColor: TEXT,
          borderWidth: 1.5
        }]
      },
      options: {
        aspectRatio: 1,
        scales: {
          x: { min: -2.6, max: 2.6, display: false },
          y: { min: -2.6, max: 2.6, display: false }
        },
        plugins: {
          tooltip: {
            callbacks: {
              label: function (item) { var p = item.raw; return data.labels[p.mood] + ' ' + p.n + ' วัน'; }
            }
          }
        }
      },
      plugins: [quadrantPlugin]
    });
  }
})();
