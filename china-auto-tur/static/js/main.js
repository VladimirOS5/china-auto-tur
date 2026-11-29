// бургер и мобильное меню
var burger = document.getElementById('burger');
var mob = document.getElementById('mobile-menu') || document.getElementById('mobmenu');
var menuClose = document.getElementById('menu-close');
function toggleMobMenu(open) {
  if (!mob) return;
  var state = typeof open === 'boolean' ? open : !mob.classList.contains('open');
  mob.classList.toggle('open', state);
  if (burger) burger.classList.toggle('open', state);
  document.body.classList.toggle('no-scroll', state);
}
if (burger && mob) {
  burger.onclick = function () { toggleMobMenu(); };
}
if (menuClose) {
  menuClose.onclick = function () { toggleMobMenu(false); };
}
if (mob) {
  mob.querySelectorAll('a, [data-modal-open]').forEach(function (el) {
    el.addEventListener('click', function () { toggleMobMenu(false); });
  });
}

// модалки
function openM(id) {
  var m = document.getElementById('modal-' + id);
  if (m) m.classList.add('open');
}
function closeM(m) {
  if (m) m.classList.remove('open');
}
document.querySelectorAll('[data-modal-open], [data-open]').forEach(function (b) {
  b.onclick = function () {
    openM(b.dataset.modalOpen || b.dataset.open);
  };
});
document.querySelectorAll('.modal').forEach(function (m) {
  m.addEventListener('click', function (e) {
    if (e.target === m) closeM(m);
  });
  m.querySelectorAll('[data-modal-close], [data-close]').forEach(function (b) {
    b.onclick = function () { closeM(m); };
  });
});
document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') document.querySelectorAll('.modal.open').forEach(closeM);
});

// заявка из модалки
var rf = document.getElementById('request-form') || document.getElementById('reqform');
if (rf) rf.onsubmit = function (e) {
  e.preventDefault();
  var token = rf.querySelector('[name=csrfmiddlewaretoken]').value;
  fetch(rf.action, { method: 'POST', body: new FormData(rf), headers: { 'X-CSRFToken': token } })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      closeM(document.getElementById('modal-request') || document.getElementById('modal-req'));
      if (d.ok) {
        rf.reset();
        openM(document.getElementById('modal-success') ? 'success' : 'ok');
      } else {
        var errEl = document.getElementById('error-text') || document.getElementById('errtext');
        if (errEl && d.error) errEl.textContent = d.error;
        openM(document.getElementById('modal-error') ? 'error' : 'err');
      }
    })
    .catch(function () {
      closeM(document.getElementById('modal-request') || document.getElementById('modal-req'));
      openM(document.getElementById('modal-error') ? 'error' : 'err');
    });
};

// итог на странице заказа
var trim = document.getElementById('trim');
if (trim) {
  var total = document.getElementById('total');
  var recount = function () {
    var sum = parseFloat(trim.dataset.base) + parseFloat(trim.selectedOptions[0].dataset.extra || 0);
    document.querySelectorAll('input[name=options]:checked').forEach(function (c) { sum += parseFloat(c.dataset.price); });
    total.textContent = Math.round(sum).toLocaleString('ru-RU') + ' ¥';
  };
  document.querySelectorAll('#trim, input[name=options]').forEach(function (el) { el.onchange = recount; });
  recount();
}

// живой калькулятор
var cf = document.getElementById('cf');
if (cf) {
  var fmt = function (v) { return Math.round(parseFloat(v)).toLocaleString('ru-RU'); };
  var t = null;
  var run = function () {
    var p = new URLSearchParams(new FormData(cf));
    fetch('/calc/api/?' + p).then(function (r) { return r.json(); }).then(function (d) {
      if (!d.ok) return;
      document.getElementById('r_total').textContent = fmt(d.r.total) + ' ₽';
      ['price', 'duty', 'excise', 'vat', 'util', 'extra'].forEach(function (k) {
        document.getElementById('r_' + k).textContent = fmt(d.r[k]);
      });
      document.getElementById('c_pay').textContent = fmt(d.c.pay) + ' ₽';
      document.getElementById('c_down').textContent = fmt(d.c.down) + ' ₽';
      document.getElementById('c_over').textContent = fmt(d.c.over) + ' ₽';
      document.getElementById('sbody').innerHTML = d.c.rows.map(function (r) {
        return '<tr><td>' + r[0] + '</td><td>' + fmt(r[1]) + '</td><td>' + fmt(r[2]) + '</td><td>' + fmt(r[3]) + '</td><td>' + fmt(r[4]) + '</td></tr>';
      }).join('');
    });
  };
  cf.addEventListener('input', function (e) {
    if (e.target.name === 'down') document.getElementById('dl').textContent = e.target.value + '%';
    if (e.target.name === 'months') document.getElementById('ml').textContent = e.target.value + ' мес';
    if (e.target.name === 'annual') document.getElementById('al').textContent = e.target.value + '%';
    clearTimeout(t); t = setTimeout(run, 200);
  });
  var pick = document.getElementById('pick');
  pick.onchange = function () {
    var o = pick.selectedOptions[0];
    if (!o.dataset.price) return;
    document.getElementById('price').value = Math.round(parseFloat(o.dataset.price));
    document.getElementById('power').value = o.dataset.power;
    document.getElementById('engine').value = o.dataset.engine;
    run();
  };
  var st = document.getElementById('stoggle'), sc = document.getElementById('sched');
  st.onclick = function () { sc.hidden = !sc.hidden; st.textContent = sc.hidden ? 'Показать график платежей' : 'Скрыть график платежей'; };
  run();
}

// битая картинка -> заглушка
document.addEventListener('error', function (e) {
  var i = e.target;
  if (!i || i.tagName !== 'IMG' || i.dataset.fb) return;
  i.dataset.fb = 1;
  i.src = 'data:image/svg+xml;utf8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="384" height="220"><rect width="384" height="220" fill="#1d1d25"/><path d="M96 140h192l-24-38c-6-9-15-14-26-14h-92c-11 0-20 5-26 14z" fill="#2a2a33"/><circle cx="140" cy="146" r="14" fill="#4d7cfe"/><circle cx="244" cy="146" r="14" fill="#ff6a00"/></svg>');
}, true);

// фильтр марок на главной
var brandFilter = document.getElementById('brand-filter');
var homeGrid = document.getElementById('home-cars-grid');
if (brandFilter && homeGrid) {
  brandFilter.addEventListener('click', function (e) {
    var btn = e.target.closest('.brand-item');
    if (!btn) return;
    brandFilter.querySelectorAll('.brand-item').forEach(function (b) {
      b.classList.remove('active');
    });
    btn.classList.add('active');
    var brandId = btn.dataset.brand;
    homeGrid.querySelectorAll('.home-car-card').forEach(function (card) {
      card.style.display = (brandId === 'all' || card.dataset.brand === brandId) ? '' : 'none';
    });
  });
}

// маска и проверка телефона: только цифры, максимум 11
function formatPhone(val) {
  var d = val.replace(/\D/g, '');
  if (!d) return '';
  if (d[0] === '8') d = '7' + d.slice(1);
  if (d[0] !== '7') d = '7' + d;
  d = d.slice(0, 11);
  var res = '+7';
  if (d.length > 1) res += ' (' + d.slice(1, 4);
  if (d.length > 4) res += ') ' + d.slice(4, 7);
  if (d.length > 7) res += '-' + d.slice(7, 9);
  if (d.length > 9) res += '-' + d.slice(9, 11);
  return res;
}

document.querySelectorAll('input[name="phone"]').forEach(function (inp) {
  inp.addEventListener('input', function (e) {
    if (e.inputType === 'deleteContentBackward' && inp.value.replace(/\D/g, '').length <= 1) {
      inp.value = '';
    } else {
      inp.value = formatPhone(inp.value);
    }
    var digits = inp.value.replace(/\D/g, '');
    inp.setCustomValidity(digits.length === 11 ? '' : 'Введите 11 цифр номера телефона');
  });
  if (inp.value) inp.value = formatPhone(inp.value);
});

// голосование на главной
var pollForm = document.getElementById('poll-form');
if (pollForm) {
  pollForm.addEventListener('submit', function (e) {
    e.preventDefault();
    var errEl = document.getElementById('poll-error');
    var resEl = document.getElementById('poll-results');
    var token = pollForm.querySelector('[name=csrfmiddlewaretoken]').value;
    if (errEl) errEl.hidden = true;
    fetch(pollForm.action, {
      method: 'POST',
      body: new FormData(pollForm),
      headers: { 'X-CSRFToken': token }
    })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (!d.ok && !d.options) {
          if (errEl) {
            errEl.textContent = d.error || 'Не удалось сохранить голос';
            errEl.hidden = false;
          }
          return;
        }
        if (d.options && resEl) {
          resEl.innerHTML = d.options.map(function (o) {
            return '<div class="poll-res-item">' +
              '<div class="poll-res-head"><span>' + o.text + '</span><b>' + o.pct + '% (' + o.votes + ')</b></div>' +
              '<div class="poll-bar"><div class="poll-bar__fill" style="width:' + o.pct + '%"></div></div>' +
              '</div>';
          }).join('') + '<p class="muted poll-total">Всего голосов: ' + d.total + '</p>';
          pollForm.hidden = true;
          resEl.hidden = false;
        }
      })
      .catch(function () {
        if (errEl) {
          errEl.textContent = 'Ошибка сети, попробуйте ещё раз';
          errEl.hidden = false;
        }
      });
  });
}
