/** 站点交互：代码复制、标签筛选与站内搜索（当前为前端过滤，后续接服务端搜索）。 */
(function () {
  'use strict';

  function initCopy() {
    var buttons = document.querySelectorAll('[data-copy]');
    Array.prototype.forEach.call(buttons, function (button) {
      button.addEventListener('click', function () {
        var block = button.closest('.code');
        var pre = block ? block.querySelector('pre') : null;
        if (!pre) return;
        var text = pre.textContent;
        var done = function () {
          button.textContent = '已复制';
          window.setTimeout(function () {
            button.textContent = '复制';
          }, 1600);
        };
        if (navigator.clipboard && window.isSecureContext) {
          navigator.clipboard.writeText(text).then(done);
        } else {
          var area = document.createElement('textarea');
          area.value = text;
          area.setAttribute('readonly', '');
          area.style.position = 'fixed';
          area.style.opacity = '0';
          document.body.appendChild(area);
          area.select();
          document.execCommand('copy');
          document.body.removeChild(area);
          done();
        }
      });
    });
  }

  initCopy();

  var list = document.querySelector('[data-note-list]');
  if (!list) return;

  var notes = Array.prototype.slice.call(list.querySelectorAll('.note'));
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip'));
  var status = document.querySelector('[data-filter-status]');
  var empty = document.querySelector('[data-empty]');
  var reset = document.querySelector('[data-reset]');
  var form = document.getElementById('search-form');
  var input = document.getElementById('q');
  var activeTag = 'all';

  function pad(value) {
    return value < 10 ? '0' + value : String(value);
  }

  function apply() {
    var query = (input && input.value ? input.value : '').trim().toLowerCase();
    var visible = 0;

    notes.forEach(function (note) {
      var tags = (note.dataset.tags || '').split(/\s+/);
      var text = (note.dataset.text || '') + ' ' + note.textContent;
      var matchTag = activeTag === 'all' || tags.indexOf(activeTag) !== -1;
      var matchQuery = !query || text.toLowerCase().indexOf(query) !== -1;
      var show = matchTag && matchQuery;

      note.hidden = !show;
      if (show) visible++;
    });

    if (status) {
      status.textContent = '显示 ' + pad(visible) + ' / ' + pad(notes.length) + ' 篇';
    }
    if (empty) {
      empty.hidden = visible !== 0;
    }
  }

  function setTag(tag) {
    activeTag = tag;
    chips.forEach(function (chip) {
      var on = chip.dataset.filter === tag;
      chip.classList.toggle('is-active', on);
      chip.setAttribute('aria-pressed', String(on));
    });
  }

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      setTag(chip.dataset.filter);
      apply();
    });
  });

  if (input) {
    input.addEventListener('input', apply);
  }

  if (form) {
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      apply();
      var notesSection = document.getElementById('notes');
      if (notesSection) {
        var behavior = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
        notesSection.scrollIntoView({ behavior: behavior, block: 'start' });
      }
    });
  }

  if (reset) {
    reset.addEventListener('click', function () {
      if (input) input.value = '';
      setTag('all');
      apply();
      if (input) input.focus();
    });
  }

  // 按 “/” 快速聚焦搜索，输入框内不拦截。
  document.addEventListener('keydown', function (event) {
    if (event.key !== '/' || event.metaKey || event.ctrlKey || event.altKey) return;
    var tag = document.activeElement ? document.activeElement.tagName : '';
    if (tag === 'INPUT' || tag === 'TEXTAREA') return;
    event.preventDefault();
    if (input) input.focus();
  });

  apply();
})();
