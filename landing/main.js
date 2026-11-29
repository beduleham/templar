(function () {
  'use strict';

  /* ── 요리를 누르면 어울리는 맛 표시 ── */
  var TASTE_NAMES = { 1: '순한맛', 2: '담백한맛', 3: '보통맛', 4: '매운맛', 5: '칼칼한맛' };
  var chips = document.querySelectorAll('#dish-chips .chip');
  var result = document.getElementById('pick-result');
  var tastes = document.querySelectorAll('.taste');

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      var level = chip.getAttribute('data-level');
      chips.forEach(function (c) { c.setAttribute('aria-pressed', String(c === chip)); });
      tastes.forEach(function (t) { t.classList.toggle('is-on', t.getAttribute('data-level') === level); });
      result.textContent = '';
      result.append(chip.textContent + '에는 ');
      var em = document.createElement('em');
      em.textContent = level + '단계 ' + TASTE_NAMES[level];
      result.append(em);
      result.hidden = false;
    });
  });

  /* ── 사전 신청 폼 ── */
  var form = document.getElementById('apply-form');
  if (!form) return;
  var btn = document.getElementById('submit-btn');
  var msg = document.getElementById('form-msg');
  var shopField = document.getElementById('shop-field');
  var LABELS = { alarm: '출시 알림 받기', taster: '시식단 신청하기', biz: '샘플 문의하기' };

  function currentKind() {
    var r = form.querySelector('input[name="kind"]:checked');
    return r ? r.value : 'alarm';
  }
  function setKind(kind) {
    var r = form.querySelector('input[name="kind"][value="' + kind + '"]');
    if (r) r.checked = true;
    syncKind();
  }
  function syncKind() {
    var kind = currentKind();
    btn.textContent = LABELS[kind];
    shopField.hidden = kind !== 'biz';
    msg.hidden = true;
  }
  form.querySelectorAll('input[name="kind"]').forEach(function (r) {
    r.addEventListener('change', syncKind);
  });

  // 다른 섹션의 "샘플 문의하기" 버튼은 업소 샘플을 미리 선택한다.
  document.querySelectorAll('a[data-kind]').forEach(function (a) {
    a.addEventListener('click', function () { setKind(a.getAttribute('data-kind')); });
  });

  // 휴대폰 번호 자동 하이픈
  var phone = form.elements.phone;
  phone.addEventListener('input', function () {
    var d = phone.value.replace(/\D/g, '').slice(0, 11);
    var out = d;
    if (d.length > 7) out = d.slice(0, 3) + '-' + d.slice(3, d.length - 4) + '-' + d.slice(-4);
    else if (d.length > 3) out = d.slice(0, 3) + '-' + d.slice(3);
    phone.value = out;
  });

  function showMsg(text, isError) {
    msg.textContent = text;
    msg.classList.toggle('is-error', !!isError);
    msg.hidden = false;
  }
  function mark(el, bad) { el.setAttribute('aria-invalid', bad ? 'true' : 'false'); }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var name = form.elements.name;
    var agree = form.elements.agree;
    var shop = form.elements.shop;
    var kind = currentKind();

    var nameBad = name.value.trim().length < 1;
    var phoneBad = !/^01[016789]-?\d{3,4}-?\d{4}$/.test(phone.value.trim());
    var shopBad = kind === 'biz' && shop.value.trim().length < 1;
    mark(name, nameBad); mark(phone, phoneBad); mark(shop, shopBad);
    agree.closest('.agree').classList.toggle('is-invalid', !agree.checked);

    if (nameBad) { showMsg('이름을 입력해 주세요.', true); name.focus(); return; }
    if (phoneBad) { showMsg('휴대폰 번호를 010-0000-0000 형식으로 입력해 주세요.', true); phone.focus(); return; }
    if (shopBad) { showMsg('업소명과 지역을 입력해 주세요.', true); shop.focus(); return; }
    if (!agree.checked) { showMsg('개인정보 수집·이용에 동의해 주세요.', true); agree.focus(); return; }
    if (form.elements.website.value) return; // 스팸 봇

    var endpoint = (form.getAttribute('data-endpoint') || '').trim();
    if (!endpoint) {
      showMsg('아직 신청 폼이 연결되지 않았습니다. 접수 주소를 연결하면 실제로 접수됩니다.', false);
      return;
    }

    var data = new URLSearchParams();
    data.append('kind', kind);
    data.append('kindLabel', { alarm: '출시 알림', taster: '시식단', biz: '업소 샘플' }[kind]);
    data.append('name', name.value.trim());
    data.append('phone', phone.value.trim());
    data.append('shop', kind === 'biz' ? shop.value.trim() : '');
    data.append('agree', 'Y');
    data.append('submittedAt', new Date().toISOString());
    data.append('page', location.href);

    btn.disabled = true;
    var label = btn.textContent;
    btn.textContent = '보내는 중…';

    // no-cors: Google Apps Script 웹 앱처럼 CORS 헤더가 없는 접수 주소에도 보낼 수 있다.
    fetch(endpoint, { method: 'POST', mode: 'no-cors', body: data })
      .then(function () {
        form.reset();
        syncKind();
        showMsg({
          alarm: '신청이 접수되었습니다. 출시 소식을 가장 먼저 알려 드릴게요.',
          taster: '시식단 신청이 접수되었습니다. 선정되면 연락드릴게요.',
          biz: '샘플 문의가 접수되었습니다. 곧 연락드릴게요.'
        }[kind], false);
      })
      .catch(function () {
        showMsg('전송에 실패했습니다. 잠시 후 다시 시도해 주세요.', true);
      })
      .finally(function () {
        btn.disabled = false;
        if (btn.textContent === '보내는 중…') btn.textContent = label;
      });
  });

  syncKind();
})();
