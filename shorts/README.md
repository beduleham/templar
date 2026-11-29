# 고르는 고춧가루 쇼츠

세로 1080×1920, 30fps, 32.5초. 장면마다 단색 배경에 마스코트·문구·카드가 순서대로 튀어나오는 모션그래픽.

| 시간 | 장면 |
| --- | --- |
| 0–5초 | 질문: 요리는 다 다른데, 고춧가루는 왜 한 가지 맛일까요? |
| 5–11초 | 문제: 고를 맛이 없다 / 한 봉지가 너무 크다 / 맛을 보고 살 수 없다 |
| 11–15.6초 | 해결: 색깔은 하나, 맛은 다섯 — 고르는 고춧가루 |
| 15.6–22.6초 | 다섯 가지 맛 (1~5단계, 어울리는 요리, 품종) |
| 22.6–27.8초 | 믿고 고를 수 있는 이유 (시연회 사진, 국산 100%, 15년, 3g 밀봉) |
| 27.8–32.5초 | 마무리: 출시 알림 받기, 2027년 6월 출시, 사이트 주소 |

- `shorts.html` — 장면·문구·타이밍 (`data-t` = 장면 안에서 등장하는 초)
- `music.py` — 배경음악과 효과음을 직접 합성 (저작권 걱정 없음)
- `render.js` — 프레임을 찍어 MP4로 묶음

다시 만들기:

```bash
node shorts/render.js /tmp/shorts-build shorts/gochugaru-shorts.mp4
```

## 밝은 버전 (`shorts-bright.html` → `gochugaru-shorts-bright.mp4`)

23.4초, 132BPM. 노랑·흰색·빨강·연노랑·민트·노랑 배경, 통통 튀는 등장, 박자에 맞춰 뛰는 마스코트,
"맛은 다섯!"과 마지막 장면에 꽃가루. 음악 설정은 HTML의 `window.MUSIC`(bpm, transpose, shaker, glock).

```bash
node shorts/render.js /tmp/shorts-build2 shorts/gochugaru-shorts-bright.mp4 shorts-bright.html
```
