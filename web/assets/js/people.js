/** 人员页：通过原生 dialog 新增、修改与删除 person 表记录。 */
(function () {
  'use strict';

  var dialog = document.getElementById('people-editor');
  var form = document.getElementById('person-form');
  if (!dialog || !form) return;

  var title = document.getElementById('person-form-title');
  var error = dialog.querySelector('[data-form-error]');
  var deleteButton = dialog.querySelector('[data-delete-person]');
  var picks = Array.prototype.slice.call(dialog.querySelectorAll('[data-id]'));
  var current = null;

  function field(name) {
    return form.elements.namedItem(name);
  }

  function setMember(member) {
    current = member;
    field('person_id').value = member ? member.id : '';
    field('name').value = member ? member.name : '';
    field('role').value = member ? member.role : '';
    field('expertise').value = member ? member.expertise : '';
    title.textContent = member ? '编辑成员' : '新增成员';
    deleteButton.hidden = !member;
    error.textContent = '';
    picks.forEach(function (button) {
      button.setAttribute(
        'aria-current',
        String(!!member && Number(button.dataset.id) === member.id)
      );
    });
    field('name').focus();
  }

  function request(url, options) {
    return fetch(url, options).then(function (response) {
      return response.json().catch(function () {
        return {};
      }).then(function (data) {
        if (!response.ok) throw new Error(data.detail || '操作失败');
        return data;
      });
    });
  }

  document.querySelector('[data-open-editor]').addEventListener('click', function () {
    setMember(null);
    dialog.showModal();
    field('name').focus();
  });

  Array.prototype.forEach.call(dialog.querySelectorAll('[data-close-editor]'), function (button) {
    button.addEventListener('click', function () {
      dialog.close();
    });
  });

  picks.forEach(function (button) {
    button.addEventListener('click', function () {
      setMember({
        id: Number(button.dataset.id),
        name: button.dataset.name,
        role: button.dataset.role,
        expertise: button.dataset.expertise
      });
    });
  });

  dialog.querySelector('[data-new-person]').addEventListener('click', function () {
    setMember(null);
  });

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var name = field('name').value.trim();
    if (!name) {
      error.textContent = '姓名不能为空';
      field('name').focus();
      return;
    }
    var id = field('person_id').value;
    request('/admin/api/people', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        id: id ? Number(id) : null,
        name: name,
        role: field('role').value.trim(),
        expertise: field('expertise').value.trim()
      })
    }).then(function () {
      window.location.reload();
    }).catch(function (err) {
      error.textContent = err.message;
    });
  });

  deleteButton.addEventListener('click', function () {
    if (!current) return;
    if (!window.confirm('确定删除「' + current.name + '」？')) return;
    request('/admin/api/people/' + current.id, { method: 'DELETE' }).then(function () {
      window.location.reload();
    }).catch(function (err) {
      error.textContent = err.message;
    });
  });

  dialog.addEventListener('click', function (event) {
    if (event.target === dialog) dialog.close();
  });
})();
