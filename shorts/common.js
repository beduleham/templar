/* Shared pieces for the FastPass Shorts: easing, the dashcam scene (example data), and a tiny player.
   Each short calls FP.boot(render, DUR); render(t) must draw frame t (seconds) and nothing else. */
(function () {
  var cl = function (x, a, b) { a = a === undefined ? 0 : a; b = b === undefined ? 1 : b; return Math.min(b, Math.max(a, x)); };
  var P = function (t, a, b) { return cl((t - a) / (b - a)); };
  var eo = function (x) { return 1 - Math.pow(1 - x, 3); };
  var eio = function (x) { return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  var back = function (x) { var c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
  function A(el, o, x, y, s, r) {
    el.style.opacity = o;
    el.style.transform = 'translate(' + (x || 0) + 'px,' + (y || 0) + 'px) scale(' + (s === undefined ? 1 : s) + ') rotate(' + (r || 0) + 'deg)';
  }
  function inout(t, a, b, c, d) { return Math.min(eo(P(t, a, b)), 1 - eio(P(t, c, d))); }
  function vis(el, on) { el.style.visibility = on ? 'visible' : 'hidden'; }
  function slam(t, t0, dur) { var k = P(t, t0, t0 + (dur || 0.22)); return { o: t >= t0 ? Math.min(1, k * 3) : 0, s: t >= t0 ? 1 + 0.5 * Math.pow(1 - eo(k), 2) : 1.5 }; }
  function shake(t, times, amp) {
    var x = 0, y = 0;
    times.forEach(function (ts) {
      if (t < ts) return;
      var d = t - ts, e = Math.exp(-d * 16) * (amp || 14);
      x += Math.sin(d * 90) * e; y += Math.cos(d * 73) * e;
    });
    return [x, y];
  }

  var SCENE_SVG =
    '<defs><linearGradient id="g-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0A1230"/><stop offset="1" stop-color="#1B2650"/></linearGradient>' +
    '<linearGradient id="g-road" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#232C4E"/><stop offset="1" stop-color="#121931"/></linearGradient>' +
    '<linearGradient id="g-scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22D3EE" stop-opacity="0"/><stop offset="1" stop-color="#22D3EE" stop-opacity=".35"/></linearGradient></defs>' +
    '<rect width="640" height="360" fill="url(#g-sky)"/>' +
    '<g fill="#121A3A"><rect x="0" y="92" width="58" height="60"/><rect x="62" y="70" width="44" height="82"/><rect x="110" y="104" width="60" height="48"/><rect x="176" y="84" width="38" height="68"/><rect x="420" y="88" width="46" height="64"/><rect x="470" y="62" width="52" height="90"/><rect x="528" y="100" width="40" height="52"/><rect x="572" y="78" width="68" height="74"/></g>' +
    '<polygon points="-40,360 680,360 340,150 300,150" fill="url(#g-road)"/>' +
    '<polygon points="0,236 640,236 640,206 0,206" fill="#1C2446" opacity=".7"/>' +
    '<g stroke="#C9D1E6" stroke-width="2" stroke-dasharray="18 16" opacity=".55"><line x1="213" y1="360" x2="313" y2="150"/><line x1="427" y1="360" x2="327" y2="150"/></g>' +
    '<g fill="#C9D1E6" opacity=".5">' + [162, 186, 210, 234, 258, 282, 306, 330, 354, 378, 402, 426, 450, 474].map(function (x) { return '<rect x="' + x + '" y="238" width="12" height="10"/>'; }).join('') + '</g>' +
    '<line x1="130" y1="255" x2="510" y2="255" stroke="#E6EAF5" stroke-width="4"/>' +
    '<line class="sl-hi" x1="130" y1="255" x2="510" y2="255" stroke="#22D3EE" stroke-width="6" opacity="0"/>' +
    '<line x1="520" y1="58" x2="520" y2="236" stroke="#3A4673" stroke-width="5"/><line x1="452" y1="60" x2="520" y2="60" stroke="#3A4673" stroke-width="4"/>' +
    '<rect x="380" y="49" width="72" height="24" rx="5" fill="#0A0E1C" stroke="#3A4673"/>' +
    '<circle class="lamp-r" cx="395" cy="61" r="7" fill="#3A1218"/><circle class="lamp-y" cx="416" cy="61" r="7" fill="#3A2A12"/><circle class="lamp-g" cx="437" cy="61" r="7" fill="#22C55E"/>' +
    '<g class="car-ahead" transform="translate(320 335) scale(.83)">' +
    '<rect x="-54" y="-104" width="108" height="36" rx="12" fill="#AAB4CC"/><rect x="-45" y="-98" width="90" height="24" rx="6" fill="#18213F"/>' +
    '<rect x="-70" y="-78" width="140" height="62" rx="12" fill="#D3D9E8"/><rect x="-66" y="-66" width="24" height="10" rx="3" fill="#FF4D5E"/><rect x="42" y="-66" width="24" height="10" rx="3" fill="#FF4D5E"/>' +
    '<rect x="-24" y="-46" width="48" height="15" rx="2" fill="#F4F6FB" stroke="#6B7593"/><text x="0" y="-34.5" font-size="10" text-anchor="middle" fill="#0B1226" font-family="IBM Plex Sans KR, sans-serif" font-weight="700">12가 3456</text>' +
    '<rect x="-72" y="-22" width="144" height="10" rx="4" fill="#9AA4BD"/><rect x="-64" y="-14" width="24" height="14" rx="3" fill="#05070F"/><rect x="40" y="-14" width="24" height="14" rx="3" fill="#05070F"/></g>' +
    '<rect class="scan-glow" x="0" y="-40" width="640" height="40" fill="url(#g-scan)" opacity="0"/><rect class="scan" x="0" y="0" width="640" height="2" fill="#22D3EE" opacity="0"/>' +
    '<rect class="bb-car" x="0" y="0" width="10" height="10" fill="none" stroke="#FF4D5E" stroke-width="2.5" opacity="0"/>' +
    '<g class="bb-car-tag" opacity="0"><rect class="bb-car-tag-bg" x="254" y="162" width="132" height="19" rx="3" fill="#FF4D5E"/><text class="bb-car-tag-tx" x="320" y="175.5" font-size="11.5" text-anchor="middle" fill="#14040A" font-family="IBM Plex Sans KR, sans-serif" font-weight="700">차량 #1 · 신호위반 의심</text></g>' +
    '<rect class="bb-light" x="372" y="42" width="88" height="38" fill="none" stroke="#FFB020" stroke-width="2.5" opacity="0"/>' +
    '<path d="M0 360 Q320 322 640 360 Z" fill="#04060D"/>' +
    '<g class="hud"><g fill="none" stroke="#E6EAF5" stroke-width="2" opacity=".6"><path d="M16 36V16h20M604 16h20v20M624 324v20h-20M36 344H16v-20"/></g>' +
    '<circle cx="40" cy="38" r="5" fill="#FF4D5E"/><text x="52" y="42.5" font-size="13" fill="#E6EAF5" font-family="JetBrains Mono, monospace" font-weight="600">REC · CAM-F</text>' +
    '<text class="tc" x="600" y="42.5" font-size="13" text-anchor="end" fill="#E6EAF5" font-family="JetBrains Mono, monospace" font-weight="600">0:03.40</text>' +
    '<text x="40" y="330" font-size="11" fill="#8A93B0" font-family="JetBrains Mono, monospace">예시 영상 · 차량번호 가상</text></g>';

  var T_RED = 4.12, T_CROSS = 4.32, STOP_Y = 255;
  function carY(tc) { return STOP_Y - (tc - T_CROSS) * 86.96; }
  function carScale(y) { return Math.max(0.2, (y - 150) / 210 * 0.95); }
  function lightAt(tc) { return tc >= T_RED - 1e-6 ? 'r' : (tc >= 3.6 ? 'y' : 'g'); }
  var LAMP = { r: ['#FF4D5E', '#3A1218'], y: ['#FFB020', '#3A2A12'], g: ['#22C55E', '#0F3320'] };
  function q(svg, c) { return svg.querySelector(c); }
  function applyScene(svg, tc, o) {
    o = o || {};
    var y = carY(tc), s = carScale(y);
    q(svg, '.car-ahead').setAttribute('transform', 'translate(320 ' + y.toFixed(1) + ') scale(' + s.toFixed(4) + ')');
    var st = lightAt(tc);
    ['r', 'y', 'g'].forEach(function (k) { q(svg, '.lamp-' + k).setAttribute('fill', LAMP[k][st === k ? 0 : 1]); });
    q(svg, '.tc').textContent = '0:0' + tc.toFixed(2);
    var w = 150 * s, h = 104 * s, bb = q(svg, '.bb-car');
    bb.setAttribute('x', (320 - w / 2 - 6).toFixed(1)); bb.setAttribute('y', (y - h - 6).toFixed(1));
    bb.setAttribute('width', (w + 12).toFixed(1)); bb.setAttribute('height', (h + 12).toFixed(1));
    var ty = y - h - 30;
    q(svg, '.bb-car-tag-bg').setAttribute('y', ty.toFixed(1)); q(svg, '.bb-car-tag-tx').setAttribute('y', (ty + 13.5).toFixed(1));
    q(svg, '.bb-car').setAttribute('opacity', o.carBox ? 1 : 0);
    q(svg, '.bb-car-tag').setAttribute('opacity', o.carTag ? 1 : 0);
    q(svg, '.bb-light').setAttribute('opacity', o.lightBox ? 1 : 0);
    q(svg, '.sl-hi').setAttribute('opacity', o.stopLine || 0);
    var scan = q(svg, '.scan'), glow = q(svg, '.scan-glow');
    var sy = o.scan === undefined ? -10 : o.scan * 360;
    scan.setAttribute('y', sy.toFixed(1)); scan.setAttribute('opacity', o.scan === undefined ? 0 : 1);
    glow.setAttribute('y', (sy - 40).toFixed(1)); glow.setAttribute('opacity', o.scan === undefined ? 0 : 1);
  }
  function makeScene(host, viewBox) {
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', viewBox || '0 0 640 360');
    svg.setAttribute('aria-hidden', 'true');
    svg.innerHTML = SCENE_SVG;
    host.appendChild(svg);
    return svg;
  }

  // deterministic noise for film grain
  function grain(canvas, seed) {
    var ctx = canvas.getContext('2d'), w = canvas.width, h = canvas.height, img = ctx.createImageData(w, h), d = img.data;
    var x = (seed * 2654435761) >>> 0;
    for (var i = 0; i < d.length; i += 4) {
      x ^= x << 13; x >>>= 0; x ^= x >>> 17; x ^= x << 5; x >>>= 0;
      var v = x & 255; d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  }

  function boot(render, DUR) {
    window.renderAt = render; window.__DUR = DUR; window.__W = 1080; window.__H = 1920;
    var stage = document.getElementById('stage');
    if (window.__RENDER) { document.body.classList.add('render'); render(0); return; }
    function fit() { var k = Math.min(innerWidth / 1080, innerHeight / 1920); stage.style.transform = 'scale(' + k + ')'; }
    fit(); addEventListener('resize', fit);
    var t0 = null;
    (function loop(now) { if (t0 === null) t0 = now; render(((now - t0) / 1000) % DUR); requestAnimationFrame(loop); })(performance.now());
  }

  window.FP = { cl: cl, P: P, eo: eo, eio: eio, back: back, A: A, inout: inout, vis: vis, slam: slam, shake: shake,
    applyScene: applyScene, makeScene: makeScene, lightAt: lightAt, carY: carY, T_RED: T_RED, T_CROSS: T_CROSS, grain: grain, boot: boot };
})();
