# 고르는 고춧가루 랜딩페이지

디자인 시안(`고르는 고춧가루 랜딩페이지` 번들 HTML)을 그대로 옮긴 정적 랜딩페이지다.
빌드 도구 없이 HTML·CSS·JS 세 파일과 이미지로만 되어 있어 어느 정적 호스팅에도 올릴 수 있다.

```
landing/
├── index.html   # 본문
├── styles.css   # 스타일 (색은 :root 변수)
├── main.js      # 요리→맛 추천, 사전 신청 폼
└── images/      # 사진·히어로 이미지 (시안 번들에서 추출)
```

## 로컬에서 보기

```bash
cd landing && python3 -m http.server 8000
```

브라우저에서 `http://localhost:8000` 을 연다.

## 채워 넣어야 할 자리

| 위치 | 현재 내용 |
| --- | --- |
| 시연회 섹션 인용 카드 (`index.html` `.quote`) | `[간담회 참가자 한마디를 넣는 자리]` |
| 푸터 문의처 | `[전화번호 또는 카카오톡 채널]` |
| 사전 신청 폼 접수 주소 | `data-endpoint=""` (아래 참고) |
| `og:image` | 배포 후 절대 URL(`https://…/images/hero-five-tastes.jpg`)로 바꾸면 카카오톡·SNS 미리보기가 정확해진다 |

## 사전 신청 폼 연결

`index.html` 의 `<form id="apply-form" data-endpoint="">` 에 접수 주소를 넣으면 실제로 전송된다.
비워 두면 검증만 하고 "아직 신청 폼이 연결되지 않았습니다" 안내를 보여 준다.

전송 필드: `kind`(alarm·taster·biz), `kindLabel`, `name`, `phone`, `shop`, `agree`, `submittedAt`, `page`
(`application/x-www-form-urlencoded` POST)

### 방법 A — Google 스프레드시트 (무료, 추천)

1. 새 Google 스프레드시트를 만들고 **확장 프로그램 → Apps Script** 를 연다.
2. 아래 코드를 붙여 넣고 저장한다.

   ```js
   function doPost(e) {
     const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheets()[0];
     if (sheet.getLastRow() === 0) {
       sheet.appendRow(['접수시각', '신청종류', '이름', '휴대폰', '업소명·지역', '동의', '페이지']);
     }
     const p = e.parameter;
     sheet.appendRow([new Date(), p.kindLabel, p.name, "'" + p.phone, p.shop, p.agree, p.page]);
     return ContentService.createTextOutput('ok');
   }
   ```

3. **배포 → 새 배포 → 유형: 웹 앱**, 실행 사용자 "나", 액세스 권한 "모든 사용자"로 배포한다.
4. 나온 웹 앱 URL(`https://script.google.com/macros/s/…/exec`)을 `data-endpoint` 에 넣는다.

### 방법 B — Formspree 등 폼 서비스

Formspree에서 폼을 만들고 받은 주소(`https://formspree.io/f/xxxx`)를 `data-endpoint` 에 넣는다.

## 배포

- **GitHub Pages**: 저장소 Settings → Pages 에서 브랜치를 고르고 폴더를 지정한다.
  (Pages는 `/`(루트) 또는 `/docs` 만 고를 수 있으므로, 이 폴더 내용을 루트나 `docs/` 로 옮기거나 Actions로 `landing/` 을 배포한다.)
- **Netlify / Vercel / Cloudflare Pages**: 저장소를 연결하고 배포 폴더(publish directory)를 `landing` 으로 지정한다. 빌드 명령은 비워 둔다.

## 개인정보

폼은 이름·휴대폰 번호를 받는다. 실제 접수를 시작하기 전에 개인정보 수집·이용 동의 문구(목적·항목·보유 기간)가
운영 방식과 맞는지 확인한다. 현재 문구: "출시 안내를 위한 이름·연락처 수집과 이용에 동의한다. 정보는 출시 안내가 끝나면 삭제한다."
