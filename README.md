# 케어핏 - 전국 건강검진 비교 (CareFit) · 공개 웹사이트

**전국 건강검진 비교·국가검진 항목 조회**를 표방하며, 현재 **수도권(서울·경기·인천) 실제 건강검진기관 74곳**(서울 41곳 · 경기 25곳 · 인천 8곳, 21개 권역)의 공개 가격·이벤트·운영시간·공식 예약 링크를 정리한 **무료 정적 웹사이트**입니다. 다른 지역은 차례로 확대할 예정입니다.
GitHub Pages에서 무료로 바로 배포할 수 있도록 외부 서버·빌드 의존성 없이 완성된 정적 파일로 구성되어 있습니다.

- 기준 확인일: **2026-12-24** (기존 서울 41곳 상세 확인일 2026-12-23)
- 공개 주소: **https://care-fithealth.com/** (GitHub Pages · https://github.com/chounggeonlee-ship-it/carefit)
- 원칙: 공식 홈페이지에 공개된 정보만 수록 · 가격 미공개 기관은 추정하지 않고 `홈페이지 문의`로 표시 · 광고·제휴 아님 · 예약·결제는 각 병원 공식 페이지/전화에서 진행(알선·중개 아님)

## 1. 파일 구성

| 파일 | 설명 |
| --- | --- |
| `index.html` | 메인 정적 페이지 (수도권 74곳 카드·상세·비교·이벤트·이용가이드·FAQ, SEO 메타, JSON-LD 포함) |
| `404.html` | GitHub Pages 404 페이지 (메인으로 돌아가기 링크) |
| `robots.txt` | 검색엔진 크롤링 허용 + sitemap 주소 |
| `sitemap.xml` | 사이트맵 |
| `manifest.webmanifest` | PWA 매니페스트 (홈 화면 추가용) |
| `favicon.svg` | SVG 파비콘 |
| `icons/` | `icon-192.png`, `icon-512.png`, `apple-touch-icon.png` |
| `og-image.png` | Open Graph/Twitter 공유 미리보기 이미지 (1200×630) |
| `.nojekyll` | GitHub Pages Jekyll 처리 비활성화 |
| `CNAME` | GitHub Pages 커스텀 도메인 지정 (`care-fithealth.com`) |
| `_build/` | 이전 버전(2026-12-23) 생성·검증용 소스(`build_site.py`, `verify.py`, `centers_all.json`, `static_parts.json`, `extract_centers.py`, `centers_new.json`) — 아카이브이며 사이트에서 링크하지 않습니다. 2026-12-24 이후의 화면·SEO 변경은 `index.html`과 `mini-apps/carefit-seoul/index.html`에 직접 반영하므로 이 스크립트로 재생성하지 마세요. |

## 2. GitHub Pages 배포 절차 (무료)

1. GitHub에 새 저장소를 만듭니다. (예: `carefit`, Public)
2. 이 폴더(`websites/carefit/`)의 파일 전체를 저장소 루트(`index.html`이 루트에 오도록)에 업로드/푸시합니다.
   ```bash
   cd websites/carefit
   git init && git add . && git commit -m "케어핏 서울 전지역 건강검진 비교 공개 웹사이트"
   git branch -M main
   git remote add origin https://github.com/chounggeonlee-ship-it/carefit.git
   git push -u origin main
   ```
3. 저장소 **Settings → Pages → Build and deployment**에서
   - Source: **Deploy from a branch**
   - Branch: **main** / **(root)**
   - **Save**
4. 1~2분 뒤 `https://care-fithealth.com/` 에서 공개됩니다. (저장소 루트 `CNAME` 파일로 커스텀 도메인 `care-fithealth.com`이 지정되어 있고, 도메인 DNS 레코드 연결 후 HTTPS가 활성화됩니다.)

## 3. D0 체크리스트 (공개 URL 오픈 당일)

- [ ] (선택) **분석 도구 연동**: 화면에는 보이지 않는 `cfTrack(name, params)` 훅만 남겨 두었습니다. 페이지에 분석 도구의 `gtag` 함수가 정의돼 있을 때만 이벤트가 넘어가며, 없으면 아무 일도 하지 않습니다.
- [x] **실제 URL로 치환(완료)**: 커스텀 도메인 `https://care-fithealth.com/` 기준으로 `index.html`의 `canonical`·`og:url`·`og:image`·`twitter:image`·`JSON-LD(@id·url·target)`·`rel="alternate"` RSS, `robots.txt`의 `Sitemap`, `sitemap.xml`의 `loc`, `rss.xml`의 채널·아이템 링크·이미지 주소를 반영했습니다. (사이트 내부 링크는 모두 상대 경로 `./`라 루트(`/`) 제공 시에도 그대로 동작합니다.)
- [ ] **Google Search Console** 등록 → 속성 추가(URL 접두어: `https://care-fithealth.com/`) → 소유확인(HTML 태그) → `sitemap.xml`·`rss.xml` 제출
      → 발급받은 코드를 `index.html`의 `<!-- [D0] 검색엔진 소유확인 ... -->` 주석 안 `<meta name="google-site-verification" ...>`에 넣고 주석을 풉니다(임의 코드 금지).
- [ ] **네이버 서치어드바이저** 등록 → 사이트 소유확인(HTML 태그) → `sitemap.xml`·`rss.xml` 제출 → 수집 요청
      → 발급받은 코드를 같은 주석 안 `<meta name="naver-site-verification" ...>`에 넣고 주석을 풉니다. `robots.txt`에 `Yeti`·`Googlebot` 허용과 `Sitemap:`이 이미 들어 있습니다.
- [x] **커스텀 도메인 연결(`care-fithealth.com`)**:
      1. 저장소 루트 `CNAME` 파일(`care-fithealth.com` 한 줄)로 GitHub Pages 커스텀 도메인을 지정했습니다(저장소 Settings → Pages → Custom domain에도 반영됨).
      2. 도메인 DNS(Cloudflare)에 아래 5개 레코드를 추가해야 실제 접속·HTTPS가 활성화됩니다.
         - 루트 도메인 `A` 레코드 4개: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
         - `www` 서브도메인 `CNAME` 레코드 1개: `chounggeonlee-ship-it.github.io`
      3. DNS 반영 후 저장소 Settings → Pages에서 HTTPS(Enforce HTTPS)를 켭니다.
      4. `canonical`·`og:url`·`sitemap.xml`·`robots.txt`·`rss.xml` 주소는 이미 `https://care-fithealth.com/` 기준으로 맞췄습니다.
- [ ] (선택) 공개 전 보건의료·표시광고 전문 변호사 검토

## 4. 데이터 수정·갱신 방법

> ⚠️ 2026-12-24의 SEO·소비자용 화면 변경(헤드 메타·JSON-LD·`rss.xml`·하단 안내/FAQ·국가검진 조회 UI·타이틀·정리된 JS)은 `index.html`과 `mini-apps/carefit-seoul/index.html`에 직접 반영했습니다. `_build/build_site.py`는 2026-12-23 이전 버전의 생성기(아카이브)이므로 실행하면 이 변경분이 사라집니다.

- `index.html`은 완성된 정적 HTML입니다. 가격·이벤트·기관 정보를 고칠 때는 `index.html`과 `mini-apps/carefit-seoul/index.html`의 해당 부분을 직접 수정합니다.
- **확인일 갱신**: `index.html`의 `확인일 2026-12-23` 표기들을 새 확인일로 맞추고, 바뀐 가격·이벤트는 공식 홈페이지에서 재확인해 반영합니다.
- `_build/extract_centers.py`는 이전 버전(41곳 전체 HTML)에서 `centers_all.json`·`static_parts.json`을 1회 추출한 마이그레이션 기록입니다(재실행 불필요).
- **피클 미니앱 링크 한도 대응**: 피클 미니앱은 서로 다른 링크 주소 100개까지만 탭해서 열립니다. 미니앱 빌드에서는 ① 각 상세 패널의 공식 예약 버튼 줄을 문서 앞쪽에 배치(CSS `order`로 시각 위치는 맨 아래 유지)하고, ② 보조 출처·추가 안내 링크는 탭되지 않는 라벨 텍스트로 표시합니다. 공개 웹(`websites/carefit/index.html`)은 모든 출처·보조 링크를 정적 `<a href>`로 그대로 유지합니다. 결과적으로 미니앱은 고유 주소 93개로 41곳 공식 예약(CTA)·전화·국가검진 조회 링크가 모두 한도 안에 들어옵니다.

## 5. SEO 세팅 및 국가검진(공단검진) 항목 조회 (2026-12-24 추가)

- **헤드 메타**: `<title>케어핏 - 전국 건강검진 비교</title>`(브라우저 탭 표기), `og:title`·`twitter:title`·`manifest.webmanifest`의 `name`·`WebSite` JSON-LD `name`을 같은 문구로 맞췄습니다. description·keywords·`og:description`에는 `건강검진`, `건강검진 비교`, `국가검진 항목 조회`, `서울건강검진` 등 핵심 키워드를 유지하고, "현재 서울 41개 검진센터를 정리했고 다른 지역도 차례로 확대 중"이라는 사실을 함께 적었습니다. `canonical`, OpenGraph(`og:url`·`og:image`(1200×630)·`og:locale=ko_KR`), Twitter Card, `link rel="alternate"` RSS 포함.
- **robots.txt**: `*`·`Googlebot`·`Yeti`(네이버)·`Bingbot` 허용 + `Sitemap:` 절대 URL.
- **sitemap.xml**: `lastmod 2026-12-24`, 정식 URL 1건. **rss.xml**: 네이버 서치어드바이저 RSS 제출용(RSS 2.0, 항목 5건).
- **JSON-LD**: `WebSite` + `CollectionPage`(이 페이지) + `FAQPage`(11문항, 화면 FAQ와 동일) + `ItemList`(41곳, 이름·주소·전화·공식 URL).
- **시맨틱 구조**: `<header>`, `<main>`, 히어로 `<h1 class="hero-title">올해 내 국가검진, 서울 병원 41곳을 한눈에</h1>`(헤더 브랜드 서브는 `전국 건강검진 비교 · 서울 41곳`), 하단 안내 `h2`, 기관 카드 `<article>`.
- **하단 안내·FAQ(스크롤 아래, 첫 화면 미변경)**: ‘건강검진 비교, 이렇게 활용하세요’ / ‘서울 8개 권역별 건강검진센터 안내’(권역 버튼으로 목록 필터) / ‘국가건강검진(공단검진) 대상과 항목’ / FAQ 11문항(JSON-LD FAQPage와 1:1, 중복 없음).
- **소유확인 플레이스홀더**: `<!-- [D0] 검색엔진 소유확인 ... -->` 주석 안에 `naver-site-verification`·`google-site-verification` 태그(코드 발급 후 주석 해제).
- **국가검진(공단검진) 내 항목 확인**: 첫 화면 검색창 위 얇은 1줄 진입 바 → 바텀시트에서 `2026년`/`2027년`, 출생연도(4자리), 성별만 입력하면 ① 일반건강검진 대상 차수(출생연도 짝/홀수, 비사무직 매년 안내) ② 공통 11개 항목 ③ 성별·연령별 추가 항목(이상지질혈증·B형간염·C형간염·폐기능·골밀도·인지기능장애·정신건강(우울증/조기정신증)·생활습관평가·노인신체기능·치면세균막) ④ 6대 국가암검진(위·유방·자궁경부·대장·간·폐)을 표시. 100% 브라우저 내 계산이며 입력값을 저장·전송하지 않습니다. 결과의 `공단검진 가능한 센터 보기 (38곳)` 버튼은 목록을 `국가검진` 유형으로 필터합니다.
- 기준: 국민건강보험공단 「일반건강검진」·「암검진」 안내, 질병관리청 국가건강정보포털(2026-12-24 확인). 공단 조회 링크: `https://www.nhis.or.kr/nhis/healthin/retrieveExmdAdminSearch.do`

## 6. UI/기능 요약 (소비자용 화면 · 2026-12-24 정리)

- **첫 화면**: 컴팩트 헤더(로고 + `전국 건강검진 비교 · 서울 41곳` + `공식 정보 기준 · 광고 아님` 배지) → 히어로 헤드라인(`올해 내 국가검진, 서울 병원 41곳을 한눈에`) → `올해 국가검진(공단검진) 내 항목 확인` 진입 바 → 검색창 1줄 → 가로 스크롤 권역 칩(서울 전체 기본) → `필터` 버튼 + 빠른 칩 5개(전체 / 가격 공개 / 대장내시경 / MRI / 주말) → 리스트 메타(총 N곳 · 2026-12-23 공식 홈페이지 기준 · 정보 공개순 ▾)
- **초미니멀 카드 3~4줄**: 병원명 + 저장(♡) / 자치구·기관 종별 / 대표 가격 1줄(미공개는 회색 `홈페이지 문의`) / 핵심 태그 최대 2개 + `상세`·`비교 +` 미니 버튼(44px). 카드 본문을 눌러도 상세 바텀시트가 열립니다.
- **상세로 수납**: 확인일·출처·특징·전화·운영시간·주소·공개 패키지·이벤트·공식 출처·예약 링크·전화·링크 복사·공유용 요약은 모두 상세 바텀시트 안에 유지됩니다.
- **초기 10곳 + `더 보기 (남은 N곳)`**: 검색·필터 시에는 조건에 맞는 결과 전체를 즉시 표시합니다.
- **필터 시트**: 권역/자치구(권역 선택 시 해당 자치구 표시)·상황별 테마 6종·기관 종별(의원·상급종합·병원·종합·전문기관)·검진 유형·가격대(전체/가격 공개/50만원 이하/50~100만원/100만원+/가격 미공개). 적용 개수는 `필터` 버튼 숫자 배지로만 표시.
- **정렬**: `정보 공개순`(광고·제휴와 무관하게 가격 명시 여부 + 공개 테마 수 + 이벤트 유무, 동률 시 가나다순) · `가격 낮은순` · `이름순`
- **비교**: 1곳 이상 담으면 하단 네비 위에 비교 바가 뜨고, 최대 3곳을 나란히 비교(PC에서는 전체 폭 활용)
- **이벤트·테마·안내는 리스트 아래로**: `지금 진행 중인 이벤트`(3곳 4건), `테마로 찾기` 칩, 정렬 안내, `이 목록 공유하기` 버튼. 상단 배지를 누르면 `케어핏 안내` 시트가 열립니다.
- **URL 공유**: 필터·비교 상태가 `?region=gangnam&gu=강남구&type=종합검진&price=u50&theme=colon&sort=info&tab=explore&cmp=id1,id2` 형태로 주소창에 자동 반영
- **반응형**: 모바일(375~430px) 하단 네비·바텀시트, 데스크톱(960px+) 헤더 네비·3열 카드 그리드·와이드 비교 모달, 다크 모드 대응
- **외부 링크**: 모든 공식 홈페이지·예약·전화 링크는 정적 `<a href>`이며 공개 웹에서는 외부 링크에 `target="_blank" rel="noopener noreferrer"` 적용(미니앱은 target 없이 정적 `<a href>`)
- **법적·중립성 장치**: 상단 `공식 정보 기준 · 광고 아님` 배지, 하단 푸터 한 문단 안내(`안내: 공개된 각 의료기관 홈페이지 정보를 바탕으로 정리했으며, 정확한 검진 항목과 비용은 예약 시 해당 병원에서 확인해 주세요. 케어핏은 의료기관의 알선·중개를 하지 않습니다.`), 푸터의 작은 `정보 수정 요청` 링크. 광고·제휴 자리표시 상자와 운영자용 버튼·로그는 모두 제거했습니다.
- **이벤트·할인 인용 주의문**: `기간·조건 변동 가능, 최종 금액은 병원 확인 필요`

## 7. 데이터 신뢰·표기 기준

1. 기관명·주소·전화·운영시간·예약 방식은 각 병원 **공식 홈페이지** 공개 내용 기준(확인일 2026-12-23)입니다.
2. 가격이 공개되지 않은 기관은 **추정하지 않고** `가격 미공개 · 홈페이지·전화 문의`로 표시합니다. 공개 가격이 있는 곳은 공식 페이지 금액을 그대로 인용합니다.
3. 모든 상세 시트·비교표·안내 시트에 `확인일 2026-12-23 · 출처: 공식 홈페이지 · 광고·제휴 아님` 메타데이터를 표기하고, 리스트 상단에 `2026-12-23 공식 홈페이지 기준`을 1회 공통 표기합니다.
4. 특정 기관 우선 노출·순위 조작·주관적 최상급 표현을 배제하고, `정보 공개순` 산식만 사용합니다.
5. 이벤트·할인은 기간·조건 변동 가능성을 병기하며, 예약·결제는 각 병원 공식 페이지·전화에서만 진행합니다.
6. 사용자 개인정보(실명·사번·연락처 등)와 내부 병원 자료는 포함하지 않았습니다.
