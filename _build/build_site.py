#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
케어핏(CareFit) 빌드 스크립트 · 초미니멀 UX (2026-12-23)

입력
  - _build/centers_all.json   : 서울 전지역 실제 검진기관 41곳 데이터(카드 + 상세 패널 HTML)
  - _build/static_parts.json  : 이벤트·가이드·비교표·모달 등 정적 조각 + 기본 CSS
출력
  - mini-apps/carefit-seoul/index.html : 피클 미니앱 '케어핏' (41곳 · 정적 <a href>, target 없음)
  - websites/carefit/index.html        : 공개 정적 웹사이트 (SEO·OG·JSON-LD·GA4 슬롯·target=_blank)
  - websites/carefit/{robots.txt, sitemap.xml, manifest.webmanifest, 404.html, favicon.svg,
                      .nojekyll, README.md, og-image.png, icons/*}

실행
  python3 websites/carefit/_build/build_site.py            # 미니앱 + 웹 모두 생성
  python3 websites/carefit/_build/build_site.py --web-only # 웹만
  python3 websites/carefit/_build/build_site.py --mini-only
"""
import html
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]          # /workspace
SITE_DIR = Path(__file__).resolve().parents[1]      # websites/carefit
BUILD_DIR = SITE_DIR / "_build"
MINI_SRC = ROOT / "mini-apps" / "carefit-seoul" / "index.html"
PLACEHOLDER_BASE = "https://chounggeonlee-ship-it.github.io/carefit/"
CHECK_DATE = "2026-12-23"

REGIONS = [
    {"key": "gangseo", "label": "강서·마곡", "gus": ["강서구", "양천구"]},
    {"key": "gangnam", "label": "강남·서초", "gus": ["강남구", "서초구"]},
    {"key": "songpa", "label": "송파·강동", "gus": ["송파구", "강동구"]},
    {"key": "yeouido", "label": "여의도·영등포", "gus": ["영등포구"]},
    {"key": "downtown", "label": "도심(종로·중구·용산)", "gus": ["종로구", "중구", "용산구"]},
    {"key": "mapo", "label": "마포·서대문·은평", "gus": ["마포구", "서대문구", "은평구"]},
    {"key": "northeast", "label": "동북(노원·성북·동대문·광진)", "gus": ["노원구", "성북구", "동대문구", "광진구", "성동구", "중랑구", "강북구", "도봉구"]},
    {"key": "south", "label": "남부(구로·금천·동작·관악)", "gus": ["구로구", "금천구", "동작구", "관악구"]},
]
REGION_LABEL = {r["key"]: r["label"] for r in REGIONS}
REGION_LABEL["all"] = "서울 전체"

THEME_LABEL = {"value": "가성비 50만↓", "colon": "대장내시경", "mri": "MRI·정밀", "weekend": "주말 진료", "event": "이벤트 진행중", "stay": "숙박 검진"}
CARD_TAG_ORDER = ["event", "value", "colon", "mri", "weekend", "stay"]
CARD_TAG_LABEL = {"event": "이벤트", "value": "가성비 50만↓", "colon": "대장내시경", "mri": "MRI·정밀", "weekend": "주말 진료", "stay": "숙박 검진"}

HEART_SVG = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.6l-1-1a5.5 5.5 0 0 0-7.8 7.8l1 1L12 21.2l7.8-7.8 1-1a5.5 5.5 0 0 0 0-7.8z"/></svg>'
SEARCH_SVG = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>'
FILTER_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h2M10 17h10M14 4v6M8 14v6"/></svg>'
INFO_SVG = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/></svg>'
CHEVRON_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>'
THEME_ICON_PATHS = {
    "value": '<path d="M12 2v20M17 6.5c-.7-1.2-2.4-2-4.5-2-2.8 0-4.5 1.3-4.5 3.3 0 4.5 9 2.5 9 6.9 0 2-1.9 3.3-4.5 3.3-2.3 0-4-.9-4.8-2.2"/>',
    "colon": '<rect x="5" y="3" width="14" height="18" rx="3"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "mri": '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M7 12h2l1.5-3 2.5 6 1.5-3h2.5"/>',
    "weekend": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M16 3v4M8 3v4M3 10h18"/>',
    "event": '<path d="M20 12v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8"/><rect x="2" y="7" width="20" height="5" rx="1"/><path d="M12 22V7M12 7H7.5a2.5 2.5 0 0 1 0-5C11 2 12 7 12 7zM12 7h4.5a2.5 2.5 0 0 0 0-5C13 2 12 7 12 7z"/>',
    "stay": '<path d="M2 4v16M2 8h18a2 2 0 0 1 2 2v10M2 17h20M6 8v9"/>',
}


def esc(s):
    return html.escape(str(s), quote=True)


def clinic_meta(c):
    gu, ds = c["gu"], c["districtShort"]
    loc = gu if (not ds or ds in gu) else f"{gu} {ds}"
    return f"{loc} · {c['clinic']}"


def card_tags_html(c):
    tags = [CARD_TAG_LABEL[t] for t in CARD_TAG_ORDER if t in c.get("themes", [])][:2]
    if not tags:
        tags = [c["types"][0] if c.get("types") else "종합검진"]
    return "".join(f'<span class="tag">{esc(t)}</span>' for t in tags)


def card_price_html(c):
    pb, ps = c.get("priceBig", ""), c.get("priceSub", "")
    if not pb or pb == "가격 미공개":
        return '<span class="price-big price-none">홈페이지 문의</span>'
    out = f'<span class="price-big num">{esc(pb)}</span>'
    if "만원" in ps:
        out += f'<span class="price-sub-inline num">{esc(ps)}</span>'
    return out


def build_card(c, saved=False):
    cid = esc(c["id"])
    if saved:
        attrs = f'class="card" data-saved-card="{cid}" hidden data-open="{cid}"'
    else:
        hidden_attr = " hidden" if c["index"] >= 10 else ""
        attrs = (
            f'class="card" data-center="{cid}" data-index="{c["index"]}" data-region="{esc(c["region"])}" '
            f'data-gu="{esc(c["gu"])}" data-district="{esc(c["districtShort"])}" data-clinic="{esc(c["clinic"])}" '
            f'data-types="{esc("|".join(c["types"]))}" data-min="{esc(c["min"])}" data-max="{esc(c["max"])}" '
            f'data-mid="{esc(c["mid"])}" data-themes="{esc(",".join(c["themes"]))}" data-name="{esc(c["name"])}" '
            f'data-search="{esc(c["search"])}" data-open="{cid}"{hidden_attr}'
        )
    return (
        f'<article {attrs}>\n'
        f'      <div class="card-row1">\n'
        f'        <h3 class="card-title">{esc(c["name"])}</h3>\n'
        f'        <button type="button" class="icon-btn save-btn" data-save="{cid}" aria-label="{esc(c["name"])} 관심 저장" aria-pressed="false">{HEART_SVG}</button>\n'
        f'      </div>\n'
        f'      <div class="card-meta-line">{esc(clinic_meta(c))}</div>\n'
        f'      <div class="card-price-row">{card_price_html(c)}</div>\n'
        f'      <div class="card-row4">\n'
        f'        <div class="card-tags">{card_tags_html(c)}</div>\n'
        f'        <div class="card-actions">\n'
        f'          <button type="button" class="mini-btn" data-open="{cid}">상세</button>\n'
        f'          <button type="button" class="mini-btn mini-cmp" data-cmp="{cid}" aria-pressed="false">비교 +</button>\n'
        f'        </div>\n'
        f'      </div>\n'
        f'    </article>'
    )


def build_theme_tiles(centers):
    out = []
    for key in ["value", "colon", "mri", "weekend", "event", "stay"]:
        n = sum(1 for c in centers if key in c.get("themes", []))
        out.append(
            f'<button type="button" class="theme-tile" data-theme="{key}" aria-pressed="false">'
            f'<span class="theme-icon" aria-hidden="true"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{THEME_ICON_PATHS[key]}</svg></span>'
            f'<span class="theme-label">{esc(THEME_LABEL[key])}</span>'
            f'<span class="theme-count" data-theme-count="{key}">{n}곳</span></button>'
        )
    return "\n        ".join(out)


def build_filter_sheet(centers):
    region_chips = "".join(
        f'<button type="button" class="chip" data-r="{r["key"]}" aria-pressed="false">{esc(r["label"])}</button>'
        for r in REGIONS
    )
    return f'''<div class="backdrop" id="filterBackdrop" role="dialog" aria-modal="true" aria-label="필터">
  <div class="sheet filter-sheet">
    <div class="sheet-head">
      <div>
        <h2>필터</h2>
        <div class="sheet-sub">원하는 조건만 골라 보세요</div>
      </div>
      <button type="button" class="sheet-close" id="filterClose" aria-label="닫기">×</button>
    </div>
    <div class="sheet-body">
      <div>
        <h3 class="filter-group-title">권역</h3>
        <div class="chip-row" id="regionChips" role="group" aria-label="권역">
          <button type="button" class="chip active" data-r="all" aria-pressed="true">서울 전체</button>
          {region_chips}
        </div>
      </div>
      <div class="gu-wrap">
        <h3 class="filter-group-title">자치구</h3>
        <div class="chip-row" id="guChips" role="group" aria-label="자치구"></div>
        <p class="gu-hint" id="guHint">권역을 먼저 고르면 해당 자치구만 보여요.</p>
      </div>
      <div>
        <h3 class="filter-group-title">상황별 테마 (검사 옵션)</h3>
        <div class="theme-wrap">
          <div class="theme-row" id="themeRow" role="group" aria-label="상황별 빠른 찾기">
            {build_theme_tiles(centers)}
          </div>
        </div>
      </div>
      <div>
        <h3 class="filter-group-title">기관 종별</h3>
        <div class="filter-options" data-filter-group="clinic" role="group" aria-label="기관 종별">
          <button type="button" class="option-chip active" data-v="전체" aria-pressed="true">전체</button>
          <button type="button" class="option-chip" data-v="의원" aria-pressed="false">의원</button>
          <button type="button" class="option-chip" data-v="상급종합" aria-pressed="false">상급종합</button>
          <button type="button" class="option-chip" data-v="병원·종합" aria-pressed="false">병원·종합</button>
          <button type="button" class="option-chip" data-v="전문기관" aria-pressed="false">전문기관</button>
        </div>
      </div>
      <div>
        <h3 class="filter-group-title">검진 유형</h3>
        <div class="filter-options" data-filter-group="type" role="group" aria-label="검진 유형">
          <button type="button" class="option-chip active" data-v="전체" aria-pressed="true">전체</button>
          <button type="button" class="option-chip" data-v="종합검진" aria-pressed="false">종합검진</button>
          <button type="button" class="option-chip" data-v="국가검진" aria-pressed="false">국가검진</button>
          <button type="button" class="option-chip" data-v="특화검진" aria-pressed="false">특화검진</button>
        </div>
      </div>
      <div>
        <h3 class="filter-group-title">가격대</h3>
        <div class="filter-options" data-filter-group="price" role="group" aria-label="가격대">
          <button type="button" class="option-chip active" data-v="all" aria-pressed="true">전체</button>
          <button type="button" class="option-chip" data-v="pub" aria-pressed="false">가격 공개</button>
          <button type="button" class="option-chip" data-v="u50" aria-pressed="false">50만원 이하</button>
          <button type="button" class="option-chip" data-v="50to100" aria-pressed="false">50~100만원</button>
          <button type="button" class="option-chip" data-v="o100" aria-pressed="false">100만원+</button>
          <button type="button" class="option-chip" data-v="unpub" aria-pressed="false">가격 미공개</button>
        </div>
      </div>
    </div>
    <div class="sheet-foot">
      <div class="sheet-foot-row">
        <button type="button" class="secondary-btn" id="filterReset">초기화</button>
        <button type="button" class="primary-btn" id="filterApply">결과 <span id="filterResultCount">{len(centers)}</span>곳 보기</button>
      </div>
    </div>
  </div>
</div>'''


def build_info_sheet(parts, centers):
    total = len(centers)
    n_events = 4
    return f'''<div class="backdrop" id="infoBackdrop" role="dialog" aria-modal="true" aria-label="케어핏 안내">
  <div class="sheet info-sheet">
    <div class="sheet-head">
      <div>
        <h2>케어핏 안내</h2>
        <div class="sheet-sub">공식 정보 기준 · 광고 아님</div>
      </div>
      <button type="button" class="sheet-close" id="infoClose" aria-label="닫기">×</button>
    </div>
    <div class="sheet-body">
      <p class="info-lead">케어핏은 각 기관 공식 홈페이지 공개 정보를 정리한 비교 서비스입니다. 예약·결제·알선·할인 중개와 무관하며 현재 광고비를 받지 않습니다. 가격·이벤트는 기간과 조건에 따라 변동될 수 있으니 최종 비용·일정은 해당 기관 공식 안내에서 확인해 주세요.</p>
      <div class="info-facts">
        <span>서울 전지역 {total}개 검진센터</span>
        <span>8개 권역 · 25개 자치구</span>
        <span>공개 이벤트 {n_events}건</span>
        <span>{CHECK_DATE} 공식 홈페이지 확인</span>
      </div>
      <p class="sort-note"><strong>정렬 안내</strong> · <strong>정보 공개순</strong>은 광고·제휴와 무관하게 공식 홈페이지에 가격·이벤트 정보가 많이 공개된 순(동률 시 가나다순)이에요. 가격·이벤트는 변동될 수 있어요.</p>
      <div class="util-row">
        <button type="button" class="util-btn" data-share-summary>공유용 요약 문구 복사</button>
        <button type="button" class="util-btn" data-corr-open>정보 정정 제보 (데모)</button>
        <button type="button" class="util-btn" data-b2b-open>기업 임직원 검진 비교표 요청 (데모)</button>
      </div>
      <div class="share-note hidden" role="status"></div>
      {parts["notice_foot"]}
    </div>
  </div>
</div>'''


def build_explore_tab(centers, parts):
    total = len(centers)
    cards = "\n".join(build_card(c) for c in centers)
    ad_slot = parts["ad_slot"].replace("강서·마곡 지역", "서울 전지역")
    return f'''<section id="tab-explore">
    <div class="explore-top">
      <div class="search-box">
        {SEARCH_SVG}
        <input id="searchInput" class="search-input" type="search" placeholder="병원명 · 지역 · 검진 항목 검색" aria-label="검진센터 검색" />
      </div>
      <div class="region-chips" id="regionBar" role="group" aria-label="권역">
        <button type="button" class="chip region-chip active" data-r="all" aria-pressed="true">서울 전체</button>
        {"".join(f'<button type="button" class="chip region-chip" data-r="{r["key"]}" aria-pressed="false">{esc(r["label"])}</button>' for r in REGIONS)}
      </div>
      <div class="quick-row">
        <button type="button" class="filter-btn" id="openFilters" aria-haspopup="dialog" aria-label="상세 필터 열기">
          {FILTER_SVG}<span>필터</span><span class="filter-count hidden" id="filterCount">0</span>
        </button>
        <div class="quick-chips" id="quickChips" role="group" aria-label="빠른 필터">
          <button type="button" class="chip active" data-quick="all" aria-pressed="true">전체</button>
          <button type="button" class="chip" data-quick="pub" aria-pressed="false">가격 공개</button>
          <button type="button" class="chip" data-quick="colon" aria-pressed="false">대장내시경</button>
          <button type="button" class="chip" data-quick="mri" aria-pressed="false">MRI</button>
          <button type="button" class="chip" data-quick="weekend" aria-pressed="false">주말</button>
        </div>
        <button type="button" class="reset-text hidden" id="resetFilters">초기화</button>
      </div>
      <div class="list-meta">
        <div class="list-count"><strong>총 <span id="resultCount">{total}</span>곳</strong><span class="meta-sep" aria-hidden="true">·</span><span class="meta-src">{CHECK_DATE} 공식 홈페이지 기준</span></div>
        <select id="sortSelect" class="sort-select" aria-label="정렬">
          <option value="info">정보 공개순</option>
          <option value="low">가격 낮은순</option>
          <option value="name">이름순</option>
        </select>
      </div>
    </div>

    <div class="content">
      <div class="grid" id="centerGrid">
{cards}
      </div>
      <div class="more-row"><button type="button" class="more-btn" id="moreBtn">더 보기 (남은 {max(total - 10, 0)}곳)</button></div>
      <div class="empty hidden" id="exploreEmpty">
        <h3>조건에 맞는 검진센터가 없어요</h3>
        <p>필터를 초기화하거나 검색어를 바꿔 보세요.</p>
      </div>

      <div class="explore-more">
        <div class="section-head">
          <h2>지금 진행 중인 이벤트</h2>
          <button type="button" class="text-btn" data-jump-events>전체 보기
            {CHEVRON_SVG}
          </button>
        </div>
        {parts["promo_row"]}

        <div class="section-head"><h2>테마로 찾기</h2></div>
        <div class="bottom-theme-row" role="group" aria-label="테마로 찾기">
        {build_theme_tiles(centers)}
        </div>

        {ad_slot}

        <p class="sort-note" id="sortNote"><strong>정렬 안내</strong> · <strong>정보 공개순</strong>은 광고·제휴와 무관하게 공식 홈페이지에 가격·이벤트 정보가 많이 공개된 순(동률 시 가나다순)이에요. 가격·이벤트는 변동될 수 있어요.</p>
        <div class="util-row">
          <button type="button" class="util-btn" data-share-summary>공유용 요약 문구 복사</button>
          <button type="button" class="util-btn" data-corr-open>정보 정정 제보 (데모)</button>
          <button type="button" class="util-btn" data-b2b-open>기업 HR 검진 비교표 요청 (데모)</button>
        </div>
        <div class="share-note hidden" id="shareNote" role="status"></div>
        {parts["notice_foot"]}
      </div>
    </div>
  </section>'''


def build_saved_tab(centers, parts):
    cards = "\n".join(build_card(c, saved=True) for c in centers)
    return f'''<section id="tab-saved" class="hidden">
    {parts["saved_head"]}
    <div class="grid" id="savedGrid">
{cards}
    </div>
    <div class="empty hidden" id="savedEmpty">
      <h3>저장한 검진센터가 없어요</h3>
      <p>카드의 하트(♡)를 눌러 관심 있는 검진센터를 저장해 보세요.</p>
    </div>
  </section>'''


def build_events_tab(parts):
    return f'''<section id="tab-events" class="hidden">
    {parts["events_inner"]}
  </section>'''


def build_guide_tab(parts, mode="web"):
    guide_list = mini_transform_guide(parts["guide_list_inner"]) if mode == "mini" else parts["guide_list_inner"]
    return f'''<section id="tab-guide" class="hidden">
    {parts["guide_intro"]}
    <div class="guide-list" id="guideList">
{guide_list}
    </div>
    {parts["guide_foot"]}
  </section>'''


def build_detail_backdrop(centers, mode="web"):
    panels = "\n".join(
        f'<section class="detail-panel" data-detail="{esc(c["id"])}" hidden>\n{(mini_transform_detail(c["detailHtml"]) if mode == "mini" else c["detailHtml"]).strip()}\n    </section>'
        for c in centers
    )
    return f'''<div class="backdrop" id="detailBackdrop" role="dialog" aria-modal="true">
  <div class="sheet detail-sheet">
{panels}
  </div>
</div>'''


# ── 미니앱 전용 링크 예산 정리 ───────────────────────────────────────────────
# 피클 미니앱은 '서로 다른 링크 주소 100개'까지만 탭해서 열립니다.
# 41곳의 공식 예약(CTA)·전화(tel)·이벤트 공지·대표 홈페이지 링크가 모두 한도 안에 들어오도록,
# 미니앱 빌드에서만 ① 각 상세 패널의 공식 예약 버튼 줄(sheet-foot)을 패널 앞쪽에 배치(시각 순서는 CSS order로 유지),
# ② 보조 출처·추가 안내 링크는 탭되지 않는 라벨 텍스트로 표시한다. 공개 웹(websites/carefit)은 모든 링크를 그대로 유지.
def mini_transform_detail(h):
    i = h.find('<div class="sheet-foot">')
    if i != -1:
        foot = h[i:]
        j = foot.rfind('</div>')
        foot_block = foot[:j + 6]
        rest = h[:i]
        k = rest.find('<div class="sheet-body">')
        if k != -1:
            h = rest[:k] + foot_block + '\n      ' + rest[k:]
    # 예약 줄의 보조 안내 버튼(공식 홈페이지 내부 페이지)은 탭되지 않는 라벨 텍스트로
    h = re.sub(
        r'<a class="secondary-btn link-btn" href="https?://[^"]*"[^>]*>(.*?)</a>',
        lambda m: '<span class="guide-sub-text">' + re.sub(r'\s*↗\s*$', '', m.group(1)).strip() + '</span>',
        h,
    )
    # '공식 출처' 링크 목록은 라벨 텍스트로(주소는 공개 웹에서 탭 가능)
    h = re.sub(
        r'<div class="src-list">([\s\S]*?)</div>',
        lambda m: '<div class="src-list">' + re.sub(
            r'<a href="https?://[^"]*"[^>]*>(.*?)</a>',
            lambda mm: '<span class="src-text">' + re.sub(r'\s*↗\s*$', '', mm.group(1)).strip() + '</span>',
            m.group(1),
        ) + '</div>',
        h, flags=re.S,
    )
    return h


def mini_transform_guide(g):
    # 탭 안내 카드의 보조 버튼(추가 안내 페이지)은 라벨 텍스트로. 공식 예약(primary)·전화(tel) 링크는 유지.
    return re.sub(
        r'<a class="secondary-btn link-btn" href="https?://[^"]*"[^>]*>(.*?)</a>',
        lambda m: '<span class="guide-sub-text">' + re.sub(r'\s*↗\s*$', '', m.group(1)).strip() + '</span>',
        g,
    )


# ── 리디자인 CSS (기본 CSS 위에 덮어쓰는 초미니멀 레이어) ─────────────────────
REDESIGN_CSS = r'''
  /* ══════════════════════════════════════════════════════════════
     케어핏 초미니멀 UX 레이어 (2026-12-23 · Gemini 합의 반영)
     · 첫 화면 4층: 컴팩트 헤더 → 검색 → 권역/빠른칩 → 리스트 메타
     · 카드 3~4줄 · 초기 10곳 + 더 보기 · 나머지는 상세 시트/탭/하단
     · 중립 톤 + 포인트 컬러 1개(딥틸 #0A6C6E) · 터치 영역 44px
     ══════════════════════════════════════════════════════════════ */
  :root {
    --bg: #F7F8F8; --surface: #FFFFFF; --surface-2: #F1F4F4;
    --ink: #111827; --ink-2: #4B5563; --ink-3: #6B7280;
    --line: #E5E7EB; --line-soft: #EEF0F1;
    --brand: #0A6C6E; --brand-hover: #07595B; --brand-soft: #E3F1F0; --on-brand: #FFFFFF;
    --accent: #A8431D; --accent-soft: #FBEAE3;
    --shadow-sm: 0 1px 2px rgba(17,24,39,.04), 0 8px 24px rgba(17,24,39,.05);
    --shadow-md: 0 14px 34px rgba(17,24,39,.12);
    --shadow-lg: 0 24px 60px rgba(17,24,39,.22);
    --radius: 18px; --radius-md: 14px; --radius-sm: 10px;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #0B1214; --surface: #121B1D; --surface-2: #182426;
      --ink: #EEF2F3; --ink-2: #B8C4C7; --ink-3: #93A4A7;
      --line: #253336; --line-soft: #1B2729;
      --brand: #3FBFC1; --brand-hover: #57D0D2; --brand-soft: #123638; --on-brand: #0B1214;
      --accent: #F08A64; --accent-soft: #3A211A;
      --shadow-sm: 0 1px 2px rgba(0,0,0,.35), 0 8px 24px rgba(0,0,0,.28);
      --shadow-md: 0 14px 34px rgba(0,0,0,.45);
      --shadow-lg: 0 24px 60px rgba(0,0,0,.6);
    }
  }
  body { background: var(--bg); color: var(--ink); }
  .app { padding-bottom: calc(88px + var(--safe-b)); }

  /* ── 컴팩트 헤더 ─────────────────────────────── */
  .topbar { background: var(--surface); border-bottom: 1px solid var(--line-soft); padding: calc(9px + var(--safe-t)) 16px 9px; }
  .topbar-inner { gap: 10px; }
  .brand { gap: 9px; min-width: 0; }
  .brand-mark { width: 32px; height: 32px; border-radius: 10px; }
  .brand-name { font-size: 18px; }
  .brand-sub { font-size: 12px; color: var(--ink-3); font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .info-badge { flex: 0 0 auto; display: inline-flex; align-items: center; gap: 4px; height: 32px; padding: 0 10px; border-radius: 999px; border: 1px solid var(--line); background: var(--surface-2); color: var(--ink-2); font-size: 11.5px; font-weight: 700; white-space: nowrap; cursor: pointer; }
  .info-badge:active { transform: scale(.97); }
  .info-badge svg { color: var(--brand); flex-shrink: 0; }
  .top-nav { display: none; align-items: center; gap: 2px; margin-left: auto; }
  .top-nav .nav-link { border: none; background: none; padding: 10px 14px; border-radius: 12px; font-size: 14px; font-weight: 800; color: var(--ink-2); cursor: pointer; }
  .top-nav .nav-link:hover { background: var(--surface-2); color: var(--ink); }
  .top-nav .nav-link.active { background: var(--brand-soft); color: var(--brand); }

  /* ── 탐색 상단(검색 → 권역칩 → 필터+빠른칩 → 리스트 메타) ── */
  .explore-top { max-width: 1088px; margin: 0 auto; padding: 14px 16px 0; }
  .explore-top .search-box { max-width: none; }
  .explore-top .search-box svg { left: 15px; width: 19px; height: 19px; }
  .explore-top .search-input { height: 48px; border: 1.5px solid var(--line); border-radius: 14px; background: var(--surface); padding: 0 16px 0 44px; font-size: 15.5px; box-shadow: none; }
  .explore-top .search-input:focus { border-color: var(--brand); box-shadow: 0 0 0 3px var(--brand-soft); }
  .region-chips { display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none; margin: 12px -16px 0; padding: 2px 16px 4px; scroll-snap-type: x proximity; }
  .region-chips::-webkit-scrollbar { display: none; }
  .region-chips .chip { flex: 0 0 auto; scroll-snap-align: start; }
  .chip { height: 38px; padding: 0 14px; border-radius: 999px; border: 1px solid var(--line); background: var(--surface); color: var(--ink-2); font-size: 13.5px; font-weight: 700; display: inline-flex; align-items: center; white-space: nowrap; cursor: pointer; position: relative; }
  .chip::after { content: ""; position: absolute; left: 0; right: 0; top: -3px; bottom: -3px; }
  .chip:active { transform: scale(.96); }
  .chip.active { background: var(--brand); border-color: var(--brand); color: var(--on-brand); }
  .quick-row { display: flex; align-items: center; gap: 8px; margin-top: 10px; min-width: 0; }
  .filter-btn { flex: 0 0 auto; position: relative; height: 38px; padding: 0 13px; border-radius: 999px; border: 1px solid var(--line); background: var(--surface); color: var(--ink); font-size: 13.5px; font-weight: 800; display: inline-flex; align-items: center; gap: 5px; cursor: pointer; }
  .filter-btn::after { content: ""; position: absolute; left: 0; right: 0; top: -3px; bottom: -3px; }
  .filter-btn svg { color: var(--brand); }
  .filter-btn.has-active { border-color: var(--brand); color: var(--brand); background: var(--brand-soft); }
  .filter-count { min-width: 18px; height: 18px; padding: 0 5px; border-radius: 999px; background: var(--brand); color: var(--on-brand); font-size: 11px; font-weight: 800; display: inline-grid; place-items: center; }
  .quick-chips { display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none; min-width: 0; flex: 1 1 auto; padding: 2px 0; }
  .quick-chips::-webkit-scrollbar { display: none; }
  .quick-chips .chip { flex: 0 0 auto; }
  .reset-text { flex: 0 0 auto; border: none; background: none; color: var(--brand); font-size: 12.5px; font-weight: 800; min-height: 40px; padding: 6px 2px; cursor: pointer; }
  .list-meta { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin: 12px 0 0; }
  .list-count { display: flex; align-items: baseline; gap: 6px; min-width: 0; font-size: 13px; color: var(--ink-3); }
  .list-count strong { font-size: 15px; font-weight: 800; letter-spacing: -.01em; color: var(--ink); white-space: nowrap; }
  .meta-sep { opacity: .5; }
  .meta-src { font-size: 12px; color: var(--ink-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sort-select { border: none; background: transparent; color: var(--ink-2); font-size: 12.5px; font-weight: 700; min-height: 40px; padding: 6px 2px; cursor: pointer; outline: none; }

  /* ── 초미니멀 카드 (3~4줄) ────────────────────── */
  .grid { gap: 10px; }
  .content .grid { padding: 10px 0 4px; }
  .card { padding: 13px 16px 10px; gap: 2px; border: 1px solid var(--line-soft); border-radius: var(--radius); background: var(--surface); box-shadow: var(--shadow-sm); cursor: pointer; }
  .card:hover { border-color: var(--line); box-shadow: var(--shadow-md); }
  .card:active { transform: scale(.995); }
  @media (min-width: 720px) { .card:hover { transform: translateY(-2px); } }
  .card-row1 { display: flex; align-items: flex-start; justify-content: space-between; gap: 6px; }
  .card-title { flex: 1 1 auto; min-width: 0; margin: 0; padding-top: 5px; font-size: 16px; font-weight: 800; letter-spacing: -.02em; line-height: 1.32; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .icon-btn.save-btn { margin: -9px -10px -8px 0; width: 44px; height: 44px; border: none; border-radius: 12px; background: transparent; color: var(--ink-3); display: grid; place-items: center; }
  .icon-btn.save-btn:active { background: var(--surface-2); }
  .icon-btn.saved { color: var(--accent); }
  .card-meta-line { font-size: 12.5px; font-weight: 600; color: var(--ink-3); line-height: 1.4; }
  .card-price-row { display: flex; align-items: baseline; flex-wrap: wrap; gap: 2px 8px; margin-top: 1px; }
  .card .price-big { font-size: 22px; font-weight: 800; letter-spacing: -.015em; line-height: 1.2; color: var(--ink); }
  .card .price-big.price-none { font-size: 15px; font-weight: 700; color: var(--ink-3); }
  .card .price-sub-inline { font-size: 13px; font-weight: 700; color: var(--ink-2); }
  .card-row4 { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 5px; min-height: 44px; }
  .card-tags { display: flex; gap: 5px; flex-wrap: wrap; min-width: 0; }
  .card-tags .tag { font-size: 11.5px; font-weight: 700; color: var(--ink-2); background: var(--surface-2); border-radius: 8px; padding: 4px 8px; white-space: nowrap; }
  .card-actions { display: flex; gap: 6px; flex-shrink: 0; }
  .mini-btn { height: 44px; padding: 0 12px; border-radius: 12px; border: 1px solid var(--line); background: var(--surface); color: var(--ink-2); font-size: 12.5px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; white-space: nowrap; cursor: pointer; }
  .mini-btn:active { background: var(--surface-2); }
  .mini-cmp.picked { border-color: var(--brand); color: var(--brand); background: var(--brand-soft); }
  .more-row { display: flex; justify-content: center; padding: 8px 0 4px; }
  .more-btn { height: 46px; padding: 0 22px; border-radius: 14px; border: 1px solid var(--line); background: var(--surface); color: var(--ink); font-size: 13.5px; font-weight: 800; cursor: pointer; box-shadow: var(--shadow-sm); }
  .more-btn:active { transform: scale(.98); background: var(--surface-2); }

  /* ── 탐색 하단 섹션 (이벤트 · 테마 · 안내) ─────── */
  .explore-more { padding-top: 4px; }
  .explore-more .section-head { margin: 22px 0 8px; }
  .bottom-theme-row { display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none; margin: 0 -16px; padding: 2px 16px 8px; }
  .bottom-theme-row::-webkit-scrollbar { display: none; }
  .bottom-theme-row .theme-tile { flex: 0 0 auto; width: auto; min-height: 0; padding: 9px 12px; border-radius: 12px; border: 1px solid var(--line); background: var(--surface); box-shadow: none; display: inline-flex; flex-direction: row; align-items: center; gap: 6px; }
  .bottom-theme-row .theme-tile .theme-icon { margin: 0; line-height: 0; }
  .bottom-theme-row .theme-tile .theme-icon svg { width: 16px; height: 16px; }
  .bottom-theme-row .theme-label { font-size: 13px; }
  .bottom-theme-row .theme-count { margin: 0; font-size: 11.5px; }
  .explore-more .ad-slot { margin: 18px 0 0; padding: 14px 16px; }
  .explore-more .notice-foot { margin: 16px 0 0; padding: 14px 16px; font-size: 11.5px; line-height: 1.65; }
  .explore-more .sort-note { margin: 12px 0 0; }
  .explore-more .util-row { margin: 10px 0 0; }
  .explore-more .share-note { margin-top: 8px; }

  /* ── 안내 시트 · 공통 보완 ─────────────────────── */
  .info-sheet .sheet-body { gap: 14px; }
  .info-lead { margin: 0; font-size: 13.5px; line-height: 1.65; color: var(--ink); word-break: keep-all; }
  .info-facts { display: flex; flex-wrap: wrap; gap: 6px; }
  .info-facts span { font-size: 12px; font-weight: 700; color: var(--ink-2); background: var(--surface-2); border-radius: 8px; padding: 5px 9px; }
  .gu-wrap { margin-top: 4px; }
  .gu-hint { font-size: 11.5px; color: var(--ink-3); margin: 6px 0 0; line-height: 1.45; }
  .clinic-tertiary { color: #1F3F8F; background: #E3EAFB; }
  @media (prefers-color-scheme: dark) { .clinic-tertiary { color: #93B4FF; background: #1B2A4D; } }
  /* 상세 패널: 미니앱에서 DOM상 앞에 둔 예약 버튼 줄을 시각적으로는 맨 아래에 유지 */
  .detail-panel .sheet-head { order: 1; }
  .detail-panel .sheet-body { order: 2; }
  .detail-panel .sheet-foot { order: 3; }
  .src-text { font-size: 12px; color: var(--ink-2); line-height: 1.5; }
  .guide-sub-text { display: inline-flex; align-items: center; min-height: 28px; padding: 0 2px; font-size: 12.5px; font-weight: 700; color: var(--ink-3); }
  .site-footer { max-width: 1088px; margin: 6px auto 0; padding: 18px 16px 26px; border-top: 1px solid var(--line); color: var(--ink-3); font-size: 12px; line-height: 1.65; text-align: center; word-break: keep-all; }
  .site-footer strong { color: var(--ink-2); }

  @media (min-width: 960px) {
    .top-nav { display: flex; }
    .bottom-nav { display: none; }
    .app { padding-bottom: 40px; }
    .compare-bar { bottom: 18px; max-width: 720px; }
    .detail-sheet, .sheet { max-width: 760px; }
    #compareBackdrop .sheet { max-width: 1120px; }
  }
  @media (min-width: 1200px) {
    .app { max-width: 1240px; }
    .topbar-inner, .explore-top, .content, .site-footer { max-width: 1200px; }
    .grid { gap: 12px; }
  }
  @media (max-width: 400px) {
    .brand-sub { max-width: 92px; }
    .info-badge { padding: 0 8px; }
  }
'''


# ── 스크립트 ────────────────────────────────────────────────────────────────
APP_JS = r'''
// ─────────────────────────────────────────────────────────────
//  케어핏 · 서울 전지역 실제 건강검진센터 41곳 비교·안내 (무료 서비스)
//  모든 기관·링크 정보는 각 병원 공식 홈페이지 공개 정보를 2026-12-23에 직접 확인.
//  모든 링크는 HTML 본문에 정적으로 작성되어 있고, 이 스크립트는 innerHTML로
//  링크를 만들지 않는다. 검색·필터·정렬·더 보기는 정적 카드의 hidden 토글과 CSS order로 처리한다.
// ─────────────────────────────────────────────────────────────

const FILTER_DEFAULTS = { clinic: "전체", type: "전체", price: "all" };
const PAGE_SIZE = 10;
const THEME_KEYS = ["value", "colon", "mri", "weekend", "event", "stay"];
const THEME_LABELS = {
  value: "가성비 50만↓",
  colon: "대장내시경",
  mri: "MRI·정밀",
  weekend: "주말 진료",
  event: "이벤트 진행중",
  stay: "숙박 검진",
  sleep: "수면내시경"
};
const REGIONS = [
  { key: "gangseo", label: "강서·마곡", gus: ["강서구", "양천구"] },
  { key: "gangnam", label: "강남·서초", gus: ["강남구", "서초구"] },
  { key: "songpa", label: "송파·강동", gus: ["송파구", "강동구"] },
  { key: "yeouido", label: "여의도·영등포", gus: ["영등포구"] },
  { key: "downtown", label: "도심(종로·중구·용산)", gus: ["종로구", "중구", "용산구"] },
  { key: "mapo", label: "마포·서대문·은평", gus: ["마포구", "서대문구", "은평구"] },
  { key: "northeast", label: "동북(노원·성북·동대문·광진)", gus: ["노원구", "성북구", "동대문구", "광진구", "성동구", "중랑구", "강북구", "도봉구"] },
  { key: "south", label: "남부(구로·금천·동작·관악)", gus: ["구로구", "금천구", "동작구", "관악구"] }
];
const REGION_LABELS = { all: "서울 전체" };
REGIONS.forEach(r => { REGION_LABELS[r.key] = r.label; });
const PRICE_LABELS = {
  all: "전체 가격",
  pub: "가격 공개",
  u50: "50만원 이하",
  "50to100": "50~100만원",
  o100: "100만원+",
  unpub: "가격 미공개"
};
const EVENT_PERIODS = ["전체", "2026.12", "겨울(12~3월)", "2027.1~3", "상시"];
const EVENT_CATS = ["전체", "할인", "패키지형", "특화검진", "예약안내"];

const state = {
  tab: "explore",
  region: "all",
  gu: "전체",
  clinic: "전체",
  type: "전체",
  price: "all",
  theme: null,
  sort: "info",
  query: "",
  evPeriod: "전체",
  evCat: "전체",
  evView: "table",
  compare: [],
  activeCenter: null
};
let shownCount = PAGE_SIZE;

const exploreCards = Array.from(document.querySelectorAll("#centerGrid .card"));
const savedCards = Array.from(document.querySelectorAll("#savedGrid .card"));
const adSlot = document.getElementById("adSlot");
const searchInput = document.getElementById("searchInput");
const sortSelect = document.getElementById("sortSelect");
const filterBackdrop = document.getElementById("filterBackdrop");
const infoBackdrop = document.getElementById("infoBackdrop");

// ── 측정 준비: 외부 네트워크가 차단된 미니앱에서는 GA4 스크립트가 로드되지 않으므로
//    동일 이벤트를 window.dataLayer와 localStorage(cf_ev_*)에 기록한다.
//    공개 정적 URL 배포 시 GA4 태그만 붙이면 같은 이벤트명으로 수집된다.
const CF_EVENTS_PREFIX = "cf_ev_";
function cfTrack(name, params) {
  try {
    const evt = Object.assign({ event: name, ts: new Date().toISOString() }, params || {});
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(evt);
    if (typeof window.gtag === "function") {
      try { window.gtag("event", name, Object.assign({ event_ts: evt.ts }, params || {})); } catch (err) {}
    }
    const key = CF_EVENTS_PREFIX + Date.now() + "_" + Math.random().toString(36).slice(2, 7);
    localStorage.setItem(key, JSON.stringify(evt));
    const keys = Object.keys(localStorage).filter(k => k.indexOf(CF_EVENTS_PREFIX) === 0).sort();
    while (keys.length > 300) localStorage.removeItem(keys.shift());
  } catch (err) {}
}
function cfLogRows() {
  const rows = [];
  try {
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (k && k.indexOf(CF_EVENTS_PREFIX) === 0) {
        try { rows.push(Object.assign({ key: k }, JSON.parse(localStorage.getItem(k)))); } catch (err) {}
      }
    }
  } catch (err) {}
  rows.sort((a, b) => String(a.key).localeCompare(String(b.key)));
  return rows;
}
function cfDownload(name, text, mime) {
  const blob = new Blob([text], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function cfCopyText(text, onDone, onFail) {
  const fail = () => { if (typeof onFail === "function") onFail(); };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(onDone).catch(() => {
      if (fallbackCopy(text, onDone)) return;
      fail();
    });
  } else if (!fallbackCopy(text, onDone)) {
    fail();
  }
}
function cfFlash(el, text) {
  if (!el) return;
  el.textContent = text;
  el.classList.remove("hidden");
  clearTimeout(el._t);
  el._t = setTimeout(() => { el.classList.add("hidden"); }, 4500);
}
function shareScreenNote(text) {
  document.querySelectorAll(".share-note").forEach(el => cfFlash(el, text));
}
function centerShareText(id) {
  const panel = document.querySelector('.detail-panel[data-detail="' + id + '"]');
  const card = document.querySelector('#centerGrid .card[data-center="' + id + '"]');
  if (!panel) return "";
  const nameEl = panel.querySelector("h2");
  const name = nameEl ? nameEl.textContent.trim() : "";
  const district = card ? card.dataset.district : "";
  const priceEl = card ? card.querySelector(".price-big") : null;
  const price = priceEl ? priceEl.textContent.trim() : "";
  const cta = panel.querySelector('.sheet-foot a.primary-btn[href^="http"]');
  return "[케어핏] " + name + (district ? " (" + district + ")" : "") + (price ? " · " + price : "") +
    "\n공식 예약·안내: " + (cta ? cta.href : "") +
    "\n확인일 __CHECK_DATE__ · 출처: 공식 홈페이지 공개 정보 · 광고·제휴 아님 · 알선/중개 아님";
}

function isSaved(id) {
  return localStorage.getItem("cf_save_" + id) === "1";
}
function toggleSave(id) {
  const key = "cf_save_" + id;
  if (localStorage.getItem(key) === "1") localStorage.removeItem(key);
  else localStorage.setItem(key, "1");
  cfTrack("save_toggle", { center: id, saved: localStorage.getItem(key) === "1" });
  renderSaved();
}
function syncSaveButtons() {
  document.querySelectorAll("[data-save]").forEach(btn => {
    const on = isSaved(btn.dataset.save);
    btn.classList.toggle("saved", on);
    btn.setAttribute("aria-pressed", on ? "true" : "false");
    const svg = btn.querySelector("svg");
    if (svg) svg.setAttribute("fill", on ? "currentColor" : "none");
  });
}
function syncCompareButtons() {
  document.querySelectorAll("[data-cmp]").forEach(btn => {
    const picked = state.compare.includes(btn.dataset.cmp);
    btn.classList.toggle("picked", picked);
    btn.setAttribute("aria-pressed", picked ? "true" : "false");
    if (btn.classList.contains("mini-cmp")) btn.textContent = picked ? "비교 ✓" : "비교 +";
    else if (btn.classList.contains("cmp-btn")) btn.textContent = picked ? "선택됨" : "비교";
    else btn.textContent = picked ? "비교 선택됨" : "비교 담기";
  });
}

function matchPrice(card) {
  const min = card.dataset.min === "" ? null : Number(card.dataset.min);
  const max = card.dataset.max === "" ? null : Number(card.dataset.max);
  const mid = card.dataset.mid === "1";
  if (state.price === "all") return true;
  if (state.price === "pub") return min !== null;
  if (state.price === "unpub") return min === null;
  if (min === null) return false;
  if (state.price === "u50") return min <= 500000;
  if (state.price === "50to100") return mid || (min >= 500000 && min < 1000000);
  if (state.price === "o100") return max !== null && max >= 1000000;
  return true;
}

function cardMatches(card) {
  const q = state.query.trim().toLowerCase();
  if (state.region !== "all" && card.dataset.region !== state.region) return false;
  if (state.gu !== "전체" && card.dataset.gu !== state.gu) return false;
  if (state.clinic !== "전체" && card.dataset.clinic !== state.clinic) return false;
  if (state.type !== "전체" && (card.dataset.types || "").split("|").indexOf(state.type) === -1) return false;
  if (state.theme === "sleep") {
    if ((card.dataset.search || "").indexOf("수면") === -1) return false;
  } else if (state.theme && (card.dataset.themes || "").split(",").indexOf(state.theme) === -1) return false;
  if (!matchPrice(card)) return false;
  if (q && (card.dataset.search || "").indexOf(q) === -1) return false;
  return true;
}

function hasActiveFilter() {
  return state.region !== "all" ||
    state.gu !== "전체" ||
    state.clinic !== FILTER_DEFAULTS.clinic ||
    state.type !== FILTER_DEFAULTS.type ||
    state.price !== FILTER_DEFAULTS.price ||
    state.theme !== null ||
    state.query.trim() !== "";
}

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderGuChips() {
  const wrap = document.getElementById("guChips");
  if (!wrap) return;
  const region = REGIONS.find(r => r.key === state.region);
  const list = region ? region.gus : [];
  wrap.innerHTML = ["전체"].concat(list).map(g =>
    `<button type="button" class="chip ${state.gu === g ? "active" : ""}" data-gu="${escapeHtml(g)}" aria-pressed="${state.gu === g ? "true" : "false"}">${escapeHtml(g)}</button>`
  ).join("");
  wrap.querySelectorAll("[data-gu]").forEach(btn => {
    btn.onclick = () => {
      state.gu = btn.dataset.gu;
      shownCount = PAGE_SIZE;
      cfTrack("filter_use", { filter: "gu", value: state.gu });
      renderExplore();
    };
  });
  const hint = document.getElementById("guHint");
  if (hint) hint.textContent = region
    ? region.label + " 지역의 자치구를 골라 보세요."
    : "권역을 먼저 고르면 해당 자치구만 보여요. (서울 전체에서는 모든 자치구가 대상이에요)";
}

function syncFilterUi() {
  document.querySelectorAll("#regionBar [data-r], #regionChips [data-r]").forEach(btn => {
    const on = btn.dataset.r === state.region;
    btn.classList.toggle("active", on);
    btn.setAttribute("aria-pressed", on ? "true" : "false");
  });
  renderGuChips();
  document.querySelectorAll("[data-filter-group] [data-v]").forEach(btn => {
    const key = btn.parentElement.dataset.filterGroup;
    const on = state[key] === btn.dataset.v;
    btn.classList.toggle("active", on);
    btn.setAttribute("aria-pressed", on ? "true" : "false");
  });
  document.querySelectorAll(".theme-tile").forEach(btn => {
    const on = state.theme === btn.dataset.theme;
    btn.classList.toggle("active", on);
    btn.setAttribute("aria-pressed", on ? "true" : "false");
  });
  document.querySelectorAll("#quickChips [data-quick]").forEach(btn => {
    const q = btn.dataset.quick;
    let on = false;
    if (q === "all") on = state.price === "all" && state.theme === null;
    else if (q === "pub") on = state.price === "pub";
    else on = state.theme === q;
    btn.classList.toggle("active", on);
    btn.setAttribute("aria-pressed", on ? "true" : "false");
  });

  const activeCount = ["clinic", "type"].filter(k => state[k] !== FILTER_DEFAULTS[k]).length +
    ((state.price !== "all" && state.price !== "pub") ? 1 : 0) +
    (state.gu !== "전체" ? 1 : 0);
  const badge = document.getElementById("filterCount");
  if (badge) {
    badge.textContent = String(activeCount);
    badge.classList.toggle("hidden", activeCount === 0);
  }
  const openBtn = document.getElementById("openFilters");
  if (openBtn) openBtn.classList.toggle("has-active", activeCount > 0);
  const resetBtn = document.getElementById("resetFilters");
  if (resetBtn) resetBtn.classList.toggle("hidden", !hasActiveFilter());

  const shown = exploreCards.filter(cardMatches).length;
  const frc = document.getElementById("filterResultCount");
  if (frc) frc.textContent = String(shown);
}

function renderThemeCounts() {
  THEME_KEYS.forEach(key => {
    const n = exploreCards.filter(card => (card.dataset.themes || "").split(",").indexOf(key) !== -1).length;
    document.querySelectorAll('[data-theme-count="' + key + '"]').forEach(el => {
      el.textContent = n + "곳";
    });
  });
}

function renderExplore() {
  const visible = exploreCards.filter(card => cardMatches(card));

  if (state.sort === "low") {
    visible.sort((a, b) => {
      const an = a.dataset.min === "" ? Infinity : Number(a.dataset.min);
      const bn = b.dataset.min === "" ? Infinity : Number(b.dataset.min);
      return (an === bn ? 0 : an - bn) || Number(a.dataset.index) - Number(b.dataset.index);
    });
  } else if (state.sort === "name") {
    visible.sort((a, b) => a.dataset.name.localeCompare(b.dataset.name, "ko"));
  } else {
    const infoScore = (card) => {
      const price = card.dataset.min !== "" ? 2 : 0;
      const themes = (card.dataset.themes || "").split(",").filter(Boolean);
      return price + (themes.length ? 1 : 0) + (themes.indexOf("event") !== -1 ? 1 : 0);
    };
    visible.sort((a, b) => (infoScore(b) - infoScore(a)) || a.dataset.name.localeCompare(b.dataset.name, "ko"));
  }

  // 검색·필터가 없을 때만 초기 10곳 + '더 보기' 접기. 검색·필터 시에는 결과 전체를 즉시 표시.
  const limit = hasActiveFilter() ? visible.length : Math.min(shownCount, visible.length);
  exploreCards.forEach(card => { card.hidden = true; });
  visible.forEach((card, i) => {
    card.hidden = i >= limit;
    card.style.order = String(i);
  });

  document.getElementById("resultCount").textContent = String(visible.length);
  const moreBtn = document.getElementById("moreBtn");
  if (moreBtn) {
    const remain = visible.length - limit;
    moreBtn.hidden = remain <= 0;
    moreBtn.textContent = "더 보기 (남은 " + remain + "곳)";
  }
  document.getElementById("exploreEmpty").classList.toggle("hidden", visible.length > 0);
  if (adSlot) adSlot.hidden = visible.length === 0;
  syncFilterUi();
}

function renderSaved() {
  let count = 0;
  savedCards.forEach(card => {
    const on = isSaved(card.dataset.savedCard);
    card.hidden = !on;
    if (on) count++;
  });
  const badge = document.getElementById("savedBadge");
  if (badge) {
    badge.textContent = String(count);
    badge.classList.toggle("hidden", count === 0);
  }
  document.getElementById("savedEmpty").classList.toggle("hidden", count > 0);
  syncSaveButtons();
}

function renderCompareBar() {
  const bar = document.getElementById("compareBar");
  const show = state.compare.length > 0 && (state.tab === "explore" || state.tab === "saved");
  bar.classList.toggle("show", show);
  document.getElementById("compareText").textContent = `비교 선택 ${state.compare.length}/3곳`;
  syncCompareButtons();
  syncUrlState();
}

function openCenter(id) {
  const panels = document.querySelectorAll(".detail-panel");
  let target = null;
  panels.forEach(p => {
    const on = p.dataset.detail === id;
    p.hidden = !on;
    if (on) target = p;
  });
  if (!target) return;
  state.activeCenter = id;
  cfTrack("detail_open", { center: id });
  const body = target.querySelector(".sheet-body");
  if (body) body.scrollTop = 0;
  document.getElementById("detailBackdrop").classList.add("open");
}

function closeDetail() {
  document.getElementById("detailBackdrop").classList.remove("open");
  state.activeCenter = null;
}

function openCompare() {
  if (!state.compare.length) return;
  document.querySelectorAll("[data-cmp-col]").forEach(el => {
    el.hidden = !state.compare.includes(el.dataset.cmpCol);
  });
  cfTrack("compare_open", { centers: state.compare.join(",") });
  document.getElementById("compareBackdrop").classList.add("open");
}

function applyEventFilters() {
  let count = 0;
  document.querySelectorAll("[data-ev-item]").forEach(el => {
    const pg = el.dataset.evPeriodGroup;
    const cats = (el.dataset.evCats || "").split("|");
    const ok = (state.evPeriod === "전체" || pg === state.evPeriod) &&
      (state.evCat === "전체" || cats.indexOf(state.evCat) !== -1);
    el.hidden = !ok;
    if (ok && el.tagName === "TR") count++;
  });

  document.getElementById("eventCount").textContent = String(count);
  document.getElementById("evViewTable").classList.toggle("active", state.evView === "table");
  document.getElementById("evViewCard").classList.toggle("active", state.evView === "card");

  const tableWrap = document.getElementById("eventTableWrap");
  const cardsGrid = document.getElementById("eventCardsGrid");
  const empty = document.getElementById("eventsEmpty");

  if (count === 0) {
    tableWrap.classList.add("hidden");
    cardsGrid.classList.add("hidden");
    empty.classList.remove("hidden");
  } else {
    empty.classList.add("hidden");
    tableWrap.classList.toggle("hidden", state.evView !== "table");
    cardsGrid.classList.toggle("hidden", state.evView !== "card");
  }
}

function renderEvents() {
  const pEl = document.getElementById("eventPeriodChips");
  pEl.innerHTML = EVENT_PERIODS.map(p =>
    `<button type="button" class="chip ${state.evPeriod === p ? "active" : ""}" data-ep="${p}">${p}</button>`
  ).join("");
  pEl.querySelectorAll("button").forEach(b => b.onclick = () => {
    state.evPeriod = b.dataset.ep;
    renderEvents();
  });

  const cEl = document.getElementById("eventCatChips");
  cEl.innerHTML = EVENT_CATS.map(cat =>
    `<button type="button" class="chip chip-sub ${state.evCat === cat ? "active" : ""}" data-ec="${cat}">${cat}</button>`
  ).join("");
  cEl.querySelectorAll("button").forEach(b => b.onclick = () => {
    state.evCat = b.dataset.ec;
    renderEvents();
  });

  applyEventFilters();
}

function switchTab(tab) {
  state.tab = tab;
  document.getElementById("tab-explore").classList.toggle("hidden", tab !== "explore");
  document.getElementById("tab-events").classList.toggle("hidden", tab !== "events");
  document.getElementById("tab-saved").classList.toggle("hidden", tab !== "saved");
  document.getElementById("tab-guide").classList.toggle("hidden", tab !== "guide");
  document.querySelectorAll(".nav-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll(".nav-link").forEach(b => b.classList.toggle("active", b.dataset.tabNav === tab));
  renderCompareBar();
  if (tab === "guide") opsRefreshPreview();
  syncUrlState();
  window.scrollTo({ top: 0, behavior: "instant" });
}

// ── URL 쿼리스트링 공유 (?region=gangnam&gu=강남구&type=종합검진&price=u50&theme=colon&sort=info&tab=explore&cmp=id1,id2) ──
function isHttpPage() {
  return location.protocol === "http:" || location.protocol === "https:";
}
function syncUrlState() {
  try {
    if (!isHttpPage() || !window.history || !window.history.replaceState) return;
    const p = new URLSearchParams();
    if (state.region !== "all") p.set("region", state.region);
    if (state.gu !== "전체") p.set("gu", state.gu);
    if (state.clinic !== FILTER_DEFAULTS.clinic) p.set("clinic", state.clinic);
    if (state.type !== FILTER_DEFAULTS.type) p.set("type", state.type);
    if (state.price !== FILTER_DEFAULTS.price) p.set("price", state.price);
    if (state.theme) p.set("theme", state.theme);
    if (state.sort !== "info") p.set("sort", state.sort);
    if (state.query.trim()) p.set("q", state.query.trim());
    if (state.tab !== "explore") p.set("tab", state.tab);
    if (state.compare.length) p.set("cmp", state.compare.join(","));
    const qs = p.toString();
    const base = location.href.split("#")[0].split("?")[0];
    history.replaceState(null, "", base + (qs ? "?" + qs : ""));
  } catch (err) {}
}
function readUrlState() {
  try {
    if (!isHttpPage()) return;
    const p = new URLSearchParams(location.search);
    const region = p.get("region");
    if (region && REGION_LABELS[region] && region !== "all") state.region = region;
    const gu = p.get("gu");
    if (gu) state.gu = gu;
    if (state.gu !== "전체") {
      const reg = REGIONS.find(r => r.key === state.region);
      const validGus = reg ? reg.gus : [];
      if (validGus.indexOf(state.gu) === -1) state.gu = "전체";
    }
    const clinic = p.get("clinic");
    if (clinic && ["전체", "의원", "병원·종합", "전문기관", "상급종합"].indexOf(clinic) !== -1) state.clinic = clinic;
    const type = p.get("type");
    if (type && ["전체", "종합검진", "국가검진", "특화검진"].indexOf(type) !== -1) state.type = type;
    const price = p.get("price");
    if (price && PRICE_LABELS[price]) state.price = price;
    const theme = p.get("theme");
    if (theme && THEME_LABELS[theme]) state.theme = theme;
    const sort = p.get("sort");
    if (sort && ["info", "low", "name"].indexOf(sort) !== -1) state.sort = sort;
    const q = p.get("q");
    if (q) { state.query = q; if (searchInput) searchInput.value = q; }
    const tab = p.get("tab");
    if (tab && ["explore", "events", "saved", "guide"].indexOf(tab) !== -1) state.tab = tab;
    const cmp = p.get("cmp");
    if (cmp) {
      const valid = exploreCards.map(c => c.dataset.center);
      state.compare = cmp.split(",").filter(id => valid.indexOf(id) !== -1).slice(0, 3);
    }
    if (sortSelect) sortSelect.value = state.sort;
  } catch (err) {}
}

function copyUrl(url, btn) {
  const done = () => {
    const prev = btn.textContent;
    btn.textContent = "복사됨!";
    setTimeout(() => { btn.textContent = prev; }, 1500);
  };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(url).then(done).catch(() => {
      if (!fallbackCopy(url, done)) showCopyFallback(btn);
    });
  } else {
    if (!fallbackCopy(url, done)) showCopyFallback(btn);
  }
}
function fallbackCopy(text, done) {
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.setAttribute("readonly", "");
  ta.style.position = "fixed";
  ta.style.top = "-1000px";
  ta.style.opacity = "0";
  document.body.appendChild(ta);
  let ok = false;
  try {
    ta.select();
    ok = document.execCommand("copy");
  } catch (err) {
    ok = false;
  }
  document.body.removeChild(ta);
  if (ok) done();
  return ok;
}
function showCopyFallback(btn) {
  const panel = btn.closest(".detail-panel");
  if (!panel) return;
  const fb = panel.querySelector("[data-copy-fallback]");
  if (!fb) return;
  fb.hidden = false;
  try {
    const txt = fb.querySelector(".copy-url-text");
    const range = document.createRange();
    range.selectNodeContents(txt);
    const sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  } catch (err) {}
}

function renderAll() {
  renderExplore();
  renderEvents();
  renderSaved();
  renderCompareBar();
  syncUrlState();
}

// Delegated clicks: static links inside cards/rows keep working because anchors are skipped here.
document.addEventListener("click", (e) => {
  const saveBtn = e.target.closest("[data-save]");
  if (saveBtn) { toggleSave(saveBtn.dataset.save); return; }

  const cmpBtn = e.target.closest("[data-cmp]");
  if (cmpBtn) {
    const id = cmpBtn.dataset.cmp;
    if (state.compare.includes(id)) {
      state.compare = state.compare.filter(x => x !== id);
    } else if (state.compare.length < 3) {
      state.compare.push(id);
    } else {
      state.compare.shift();
      state.compare.push(id);
    }
    cfTrack("compare_toggle", { center: id, selected: state.compare.includes(id) });
    renderCompareBar();
    return;
  }

  const copyBtn = e.target.closest("[data-copy-url]");
  if (copyBtn) { copyUrl(copyBtn.dataset.copyUrl, copyBtn); return; }

  const closeBtn = e.target.closest("[data-close-detail]");
  if (closeBtn) { closeDetail(); return; }

  const cmpOpenBtn = e.target.closest("[data-cmp-open]");
  if (cmpOpenBtn) {
    document.getElementById("compareBackdrop").classList.remove("open");
    openCenter(cmpOpenBtn.dataset.cmpOpen);
    return;
  }

  const shareBtn = e.target.closest("[data-share-center]");
  if (shareBtn) {
    const sid = shareBtn.dataset.shareCenter;
    const stext = centerShareText(sid);
    cfTrack("share_copy", { scope: "center", center: sid });
    cfCopyText(stext, () => {
      const prev = shareBtn.textContent;
      shareBtn.textContent = "복사됨!";
      setTimeout(() => { shareBtn.textContent = prev; }, 1500);
    }, () => {
      const panel = shareBtn.closest(".detail-panel");
      const fb = panel ? panel.querySelector("[data-share-fallback]") : null;
      if (fb) { fb.textContent = stext; fb.hidden = false; }
    });
    return;
  }

  if (e.target.closest("a")) return;

  const openEl = e.target.closest("[data-open]");
  if (openEl) { openCenter(openEl.dataset.open); return; }
});

document.querySelectorAll("#regionBar [data-r], #regionChips [data-r]").forEach(btn => {
  btn.onclick = () => {
    state.region = btn.dataset.r;
    state.gu = "전체";
    shownCount = PAGE_SIZE;
    cfTrack("filter_use", { filter: "region", value: state.region });
    renderExplore();
  };
});

document.querySelectorAll("#quickChips [data-quick]").forEach(btn => {
  btn.onclick = () => {
    const q = btn.dataset.quick;
    if (q === "all") { state.price = "all"; state.theme = null; }
    else if (q === "pub") { state.price = state.price === "pub" ? "all" : "pub"; }
    else { state.theme = state.theme === q ? null : q; }
    shownCount = PAGE_SIZE;
    cfTrack("filter_use", { filter: "quick", value: q });
    renderExplore();
  };
});

document.querySelectorAll(".theme-tile").forEach(btn => {
  btn.onclick = () => {
    state.theme = state.theme === btn.dataset.theme ? null : btn.dataset.theme;
    shownCount = PAGE_SIZE;
    cfTrack("filter_use", { filter: "theme", value: state.theme || "all" });
    renderExplore();
  };
});

document.querySelectorAll("[data-filter-group] [data-v]").forEach(btn => {
  btn.onclick = () => {
    const key = btn.parentElement.dataset.filterGroup;
    state[key] = btn.dataset.v;
    shownCount = PAGE_SIZE;
    cfTrack("filter_use", { filter: key, value: btn.dataset.v });
    renderExplore();
  };
});

document.getElementById("openFilters").onclick = () => {
  syncFilterUi();
  cfTrack("filter_open");
  filterBackdrop.classList.add("open");
};
document.getElementById("filterClose").onclick = () => filterBackdrop.classList.remove("open");
filterBackdrop.addEventListener("click", (e) => {
  if (e.target.id === "filterBackdrop") filterBackdrop.classList.remove("open");
});
document.getElementById("filterReset").onclick = () => {
  state.clinic = FILTER_DEFAULTS.clinic;
  state.type = FILTER_DEFAULTS.type;
  state.price = FILTER_DEFAULTS.price;
  shownCount = PAGE_SIZE;
  renderExplore();
};
document.getElementById("filterApply").onclick = () => filterBackdrop.classList.remove("open");

const infoBadgeEl = document.getElementById("infoBadge");
if (infoBadgeEl) infoBadgeEl.onclick = () => {
  cfTrack("info_open");
  infoBackdrop.classList.add("open");
};
const infoCloseEl = document.getElementById("infoClose");
if (infoCloseEl) infoCloseEl.onclick = () => infoBackdrop.classList.remove("open");
if (infoBackdrop) infoBackdrop.addEventListener("click", (e) => {
  if (e.target.id === "infoBackdrop") infoBackdrop.classList.remove("open");
});

document.querySelectorAll("[data-jump-events]").forEach(btn => {
  btn.onclick = () => switchTab("events");
});

const moreBtnEl = document.getElementById("moreBtn");
if (moreBtnEl) moreBtnEl.onclick = () => {
  shownCount += PAGE_SIZE;
  cfTrack("more_click", { shown: shownCount });
  renderExplore();
};

searchInput.oninput = (e) => {
  state.query = e.target.value;
  shownCount = PAGE_SIZE;
  renderExplore();
};
searchInput.addEventListener("change", () => {
  if (state.query.trim()) cfTrack("filter_use", { filter: "search", value: state.query.trim() });
});
sortSelect.onchange = (e) => {
  state.sort = e.target.value;
  cfTrack("filter_use", { filter: "sort", value: state.sort });
  renderExplore();
};
document.getElementById("resetFilters").onclick = () => {
  state.region = "all";
  state.gu = "전체";
  state.clinic = FILTER_DEFAULTS.clinic;
  state.type = FILTER_DEFAULTS.type;
  state.price = FILTER_DEFAULTS.price;
  state.theme = null;
  state.sort = "info";
  state.query = "";
  shownCount = PAGE_SIZE;
  searchInput.value = "";
  sortSelect.value = "info";
  cfTrack("filter_use", { filter: "reset", value: "1" });
  renderAll();
};
document.querySelectorAll(".nav-btn, .nav-link").forEach(b => b.onclick = () => switchTab(b.dataset.tab || b.dataset.tabNav));
document.getElementById("detailBackdrop").addEventListener("click", (e) => {
  if (e.target.id === "detailBackdrop") closeDetail();
});
document.getElementById("compareClose").onclick = () => document.getElementById("compareBackdrop").classList.remove("open");
document.getElementById("compareBackdrop").addEventListener("click", (e) => {
  if (e.target.id === "compareBackdrop") document.getElementById("compareBackdrop").classList.remove("open");
});
document.getElementById("compareClear").onclick = () => {
  state.compare = [];
  renderCompareBar();
};
document.getElementById("compareOpen").onclick = openCompare;
document.getElementById("evViewTable").onclick = () => { state.evView = "table"; applyEventFilters(); };
document.getElementById("evViewCard").onclick = () => { state.evView = "card"; applyEventFilters(); };

// ── 공유용 요약 (전체·기관별) ─────────────────────────────
document.querySelectorAll("[data-share-summary]").forEach(btn => btn.onclick = () => {
  const shown = exploreCards.filter(cardMatches).length;
  syncUrlState();
  const shareUrl = isHttpPage() ? location.href : "";
  const text = "[케어핏] 서울 건강검진 비교 (공식 홈페이지 공개 정보, 확인일 __CHECK_DATE__)\n" +
    (state.region !== "all" ? "권역: " + REGION_LABELS[state.region] + (state.gu !== "전체" ? " · " + state.gu : "") + "\n" : "") +
    "현재 조건에 맞는 검진센터 " + shown + "곳 — 가격·이벤트·공식 예약 직행 링크를 한눈에 비교\n" +
    (shareUrl ? "링크: " + shareUrl + "\n" : "") +
    "예약·결제는 각 병원 공식 페이지에서 · 특정 병원 알선·할인 중개 아님 · 광고 미수취";
  cfTrack("share_copy", { scope: "summary", count: shown });
  cfCopyText(text, () => shareScreenNote("공유용 요약 문구를 복사했어요. 카카오톡·슬랙 등에 붙여 넣어 보세요."),
    () => shareScreenNote("복사가 막혀 있으면 아래 문구를 길게 눌러 복사하세요: " + text));
});

document.querySelectorAll(".detail-panel").forEach(panel => {
  const foot = panel.querySelector(".sheet-foot");
  if (!foot) return;
  const row = document.createElement("div");
  row.className = "sheet-foot-row";
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "secondary-btn copy-btn";
  btn.setAttribute("data-share-center", panel.dataset.detail);
  btn.textContent = "공유용 요약 문구 복사";
  row.appendChild(btn);
  foot.appendChild(row);
  const fb = document.createElement("div");
  fb.className = "copy-fallback";
  fb.setAttribute("data-share-fallback", "");
  fb.hidden = true;
  foot.appendChild(fb);
});

// ── HR B2B 로컬 데모 모달 ────────────────────────────────
const b2bBackdrop = document.getElementById("b2bBackdrop");
function openB2b() {
  b2bBackdrop.classList.add("open");
  cfTrack("b2b_open");
}
document.querySelectorAll("[data-b2b-open]").forEach(b => { b.onclick = openB2b; });
document.getElementById("b2bClose").onclick = () => b2bBackdrop.classList.remove("open");
b2bBackdrop.addEventListener("click", (e) => { if (e.target.id === "b2bBackdrop") b2bBackdrop.classList.remove("open"); });
document.getElementById("b2bSubmit").onclick = () => {
  const company = (document.getElementById("b2bCompany").value || "").trim() || "(미입력)";
  const size = document.getElementById("b2bSize").value;
  const area = document.getElementById("b2bArea").value;
  const needs = (document.getElementById("b2bNeeds").value || "").trim() || "(미입력)";
  const text = "[케어핏 HR 데모 요청 요약] (데모: 실제 접수 아님)\n회사: " + company + "\n임직원 수: " + size +
    "\n희망 지역: " + area + "\n관심 항목: " + needs + "\n요청: 기업 임직원 검진 비교표 무료 요청\n기준일: __CHECK_DATE__ · 공개 정보 비교표 · 광고·제휴 아님";
  try { localStorage.setItem("cf_b2b_request", text); } catch (err) {}
  const out = document.getElementById("b2bResult");
  out.value = text;
  out.hidden = false;
  document.getElementById("b2bCopy").disabled = false;
  cfTrack("b2b_request_submit", { size: size, area: area });
};
document.getElementById("b2bCopy").onclick = () => {
  const out = document.getElementById("b2bResult");
  const btn = document.getElementById("b2bCopy");
  cfCopyText(out.value, () => {
    const prev = btn.textContent;
    btn.textContent = "복사됨!";
    setTimeout(() => { btn.textContent = prev; }, 1500);
  }, () => { btn.textContent = "위 요약을 길게 눌러 복사"; });
};

// ── 정보 정정 제보 로컬 데모 모달 ─────────────────────────
const corrBackdrop = document.getElementById("corrBackdrop");
function openCorr() {
  corrBackdrop.classList.add("open");
  cfTrack("correction_open");
}
document.querySelectorAll("[data-corr-open]").forEach(b => { b.onclick = openCorr; });
document.getElementById("corrClose").onclick = () => corrBackdrop.classList.remove("open");
corrBackdrop.addEventListener("click", (e) => { if (e.target.id === "corrBackdrop") corrBackdrop.classList.remove("open"); });
document.getElementById("corrSubmit").onclick = () => {
  const center = (document.getElementById("corrCenter").value || "").trim() || "(미입력)";
  const detail = (document.getElementById("corrText").value || "").trim();
  if (!detail) { document.getElementById("corrText").focus(); return; }
  const text = "[케어핏 정보 정정 제보] (데모: 실제 접수 아님)\n기관명: " + center + "\n정정 내용: " + detail + "\n기준: __CHECK_DATE__ 확인 정보";
  try { localStorage.setItem("cf_correction_request", text); } catch (err) {}
  const out = document.getElementById("corrResult");
  out.value = text;
  out.hidden = false;
  document.getElementById("corrCopy").disabled = false;
  cfTrack("correction_submit", { center: center });
};
document.getElementById("corrCopy").onclick = () => {
  const out = document.getElementById("corrResult");
  const btn = document.getElementById("corrCopy");
  cfCopyText(out.value, () => {
    const prev = btn.textContent;
    btn.textContent = "복사됨!";
    setTimeout(() => { btn.textContent = prev; }, 1500);
  }, () => { btn.textContent = "위 요약을 길게 눌러 복사"; });
};

// ── 운영자용 측정 준비 로그(숨김) ─────────────────────────
function opsRefreshPreview() {
  const el = document.getElementById("opsLogPreview");
  if (!el) return;
  const rows = cfLogRows();
  el.textContent = rows.length
    ? rows.slice(-12).map(r => String(r.event || "?") + " · " + JSON.stringify(r).slice(0, 150)).join("\n")
    : "아직 기록된 이벤트가 없어요.";
}
const opsJsonBtn = document.getElementById("opsExportJson");
if (opsJsonBtn) opsJsonBtn.onclick = () => {
  const stamp = new Date().toISOString().slice(0, 10);
  cfDownload("carefit_events_" + stamp + ".json", JSON.stringify(cfLogRows(), null, 2), "application/json");
  opsRefreshPreview();
};
const opsCsvBtn = document.getElementById("opsExportCsv");
if (opsCsvBtn) opsCsvBtn.onclick = () => {
  const rows = cfLogRows();
  const cols = ["event", "ts", "filter", "value", "center", "href", "size", "area", "scope", "centers"];
  const esc = (v) => '"' + String(v == null ? "" : v).replace(/"/g, '""') + '"';
  const csv = [cols.join(",")].concat(rows.map(r => cols.map(c => esc(r[c])).join(","))).join("\n");
  const stamp = new Date().toISOString().slice(0, 10);
  cfDownload("carefit_events_" + stamp + ".csv", "\ufeff" + csv, "text/csv;charset=utf-8");
  opsRefreshPreview();
};
const opsClearBtn = document.getElementById("opsClearLog");
if (opsClearBtn) opsClearBtn.onclick = () => {
  try {
    Object.keys(localStorage).filter(k => k.indexOf(CF_EVENTS_PREFIX) === 0).forEach(k => localStorage.removeItem(k));
  } catch (err) {}
  opsRefreshPreview();
};

// ── 외부(공식) 링크 클릭 추적 (캡처 단계) ───────────────────
document.addEventListener("click", (e) => {
  const a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
  if (!a) return;
  const href = a.getAttribute("href") || "";
  if (href.indexOf("http") !== 0) return;
  const detailEl = a.closest("[data-detail]");
  const centerEl = a.closest("[data-center]");
  const center = (detailEl && detailEl.dataset.detail) || (centerEl && centerEl.dataset.center) || "";
  cfTrack("outbound_official_click", { href: a.href, center: center });
}, true);

readUrlState();
renderThemeCounts();
if (state.tab && state.tab !== "explore") switchTab(state.tab);
renderAll();
opsRefreshPreview();
'''

GA4_SLOT = '''<!--
  [D0 체크리스트 · GA4 Measurement ID 삽입 가이드]
  1) 아래 meta 태그의 content="" 안에 GA4 Measurement ID(G-XXXXXXXXXX)를 넣으면
     이 페이지가 자동으로 gtag.js를 불러오고, cfTrack()이 window.dataLayer와 window.gtag('event', ...)로
     같은 이벤트(filter_use, outbound_official_click, detail_open, compare_open, b2b_request_submit, correction_open 등)를 보냅니다.
  2) 아래 주석을 해제하고 G-XXXXXXXXXX를 실제 ID로 바꿔 직접 삽입해도 동일하게 동작합니다.
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-XXXXXXXXXX"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){dataLayer.push(arguments);}
    gtag('js', new Date());
    gtag('config', 'G-XXXXXXXXXX');
  </script>
-->
<meta name="carefit-ga4-id" content="" />
<script>
(function () {
  var meta = document.querySelector('meta[name="carefit-ga4-id"]');
  var id = meta ? (meta.content || "").trim() : "";
  if (!/^G-[A-Z0-9]{6,}$/.test(id)) return;
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  window.gtag("js", new Date());
  window.gtag("config", id);
  var s = document.createElement("script");
  s.async = true;
  s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(id);
  document.head.appendChild(s);
})();
</script>'''


def build_jsonld(centers, parts):
    faqs = re.findall(r'<details class="faq-item"><summary>(.*?)</summary><p>(.*?)</p></details>', parts["guide_intro"], re.S)
    assert len(faqs) == 5, len(faqs)
    faq_entities = []
    for q, a in faqs:
        faq_entities.append({
            "@type": "Question",
            "name": html.unescape(re.sub(r"<[^>]+>", "", q)).strip(),
            "acceptedAnswer": {"@type": "Answer", "text": html.unescape(re.sub(r"<[^>]+>", "", a)).strip()},
        })
    total = len(centers)
    items = []
    for i, c in enumerate(centers, 1):
        if c["clinic"] == "의원":
            typ = "MedicalClinic"
        elif c["clinic"] in ("상급종합", "병원·종합"):
            typ = "Hospital"
        else:
            typ = "MedicalOrganization"
        item = {
            "@type": typ,
            "name": c["name"],
            "url": c["ctaUrl"],
            "address": {
                "@type": "PostalAddress",
                "streetAddress": c["address"],
                "addressLocality": "서울특별시",
                "addressRegion": c["gu"],
                "addressCountry": "KR",
            },
        }
        if c.get("phoneDisplay"):
            item["telephone"] = re.split(r"\s*[·(/]", c["phoneDisplay"])[0].strip()
        items.append({"@type": "ListItem", "position": i, "item": item})
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": PLACEHOLDER_BASE + "#website",
                "name": "케어핏",
                "alternateName": "케어핏 · 서울 건강검진 비교",
                "url": PLACEHOLDER_BASE,
                "description": f"서울 전지역 {total}개 검진센터의 공개 가격·이벤트·운영시간·공식 예약 링크를 {CHECK_DATE} 기준으로 비교하는 무료 안내 사이트",
                "inLanguage": "ko-KR",
                "potentialAction": {
                    "@type": "SearchAction",
                    "target": {"@type": "EntryPoint", "urlTemplate": PLACEHOLDER_BASE + "?q={search_term_string}"},
                    "query-input": "required name=search_term_string",
                },
            },
            {"@type": "FAQPage", "@id": PLACEHOLDER_BASE + "#faq", "mainEntity": faq_entities},
            {"@type": "ItemList", "@id": PLACEHOLDER_BASE + "#centers", "name": "서울 전지역 건강검진센터 목록", "numberOfItems": total, "itemListElement": items},
        ],
    }


def build_header(mode, total):
    top_nav = ""
    if mode == "web":
        top_nav = '''<nav class="top-nav" aria-label="주요 메뉴">
        <button type="button" class="nav-link active" data-tab-nav="explore">건강검진 찾기</button>
        <button type="button" class="nav-link" data-tab-nav="events">이벤트</button>
        <button type="button" class="nav-link" data-tab-nav="saved">관심</button>
        <button type="button" class="nav-link" data-tab-nav="guide">예약안내</button>
      </nav>
      '''
    return f'''<header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <div class="brand-mark" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 5v14M5 12h14"/>
          </svg>
        </div>
        <div>
          <div class="brand-name">케어핏</div>
          <div class="brand-sub">서울 건강검진 비교 · {total}곳</div>
        </div>
      </div>
      {top_nav}<button type="button" class="info-badge" id="infoBadge" aria-haspopup="dialog">{INFO_SVG}<span>공식 정보 기준 · 광고 아님</span></button>
    </div>
  </header>'''


def render_page(mode, centers, parts):
    total = len(centers)
    css = parts["base_css"] + "\n" + REDESIGN_CSS
    js = APP_JS.replace("__CHECK_DATE__", CHECK_DATE)

    if mode == "mini":
        # 피클 미니앱 화면에는 navigator.clipboard가 없으므로(플랫폼 경고) 텍스트 영역 복사 + 실패 시 선택 가능한 주소/문구 표시로 동작하게 한다.
        js = re.sub(
            r'function cfCopyText\(text, onDone, onFail\) \{[\s\S]*?\n\}',
            'function cfCopyText(text, onDone, onFail) {\n  if (fallbackCopy(text, onDone)) return;\n  if (typeof onFail === "function") onFail();\n}',
            js, count=1,
        )
        js = re.sub(
            r'  if \(navigator\.clipboard && navigator\.clipboard\.writeText\) \{\n    navigator\.clipboard\.writeText\(url\)\.then\(done\)\.catch\(\(\) => \{\n      if \(!fallbackCopy\(url, done\)\) showCopyFallback\(btn\);\n    \}\);\n  \} else \{\n    if \(!fallbackCopy\(url, done\)\) showCopyFallback\(btn\);\n  \}',
            '  if (!fallbackCopy(url, done)) showCopyFallback(btn);',
            js, count=1,
        )
        assert "navigator.clipboard" not in js, "mini js still uses navigator.clipboard"

    if mode == "web":
        title = f"케어핏 · 서울 건강검진 비교 | 강서·마곡·강남·송파·여의도·도심 {total}곳"
        jsonld_str = json.dumps(build_jsonld(centers, parts), ensure_ascii=False, indent=1).replace("</", "<\\/")
        head_extra = f'''
<!-- SEO 기본 메타 (GitHub Pages 공개 주소 기준 · 커스텀 도메인 연결 시 canonical·og:url·og:image도 함께 변경) -->
<meta name="description" content="서울 전지역 {total}개 검진센터를 {CHECK_DATE} 공식 홈페이지 공개 정보 기준으로 비교합니다. 강서·마곡, 강남·서초, 송파·강동, 여의도·영등포, 도심, 마포·은평, 동북, 남부의 가격·이벤트·운영시간·공식 예약 링크를 한눈에. 광고·제휴 아님, 예약·결제는 각 병원 공식 페이지에서." />
<meta name="keywords" content="서울 건강검진, 강서 마곡 건강검진, 강남 건강검진, 서초 건강검진, 송파 건강검진, 강동 건강검진, 여의도 건강검진, 종로 건강검진, 마포 건강검진, 은평 건강검진, 노원 건강검진, 구로 건강검진, 종합검진 가격, 건강검진 이벤트, 건강검진 비교, 케어핏" />
<meta name="robots" content="index,follow" />
<meta name="theme-color" content="#0A6C6E" />
<link rel="canonical" href="{PLACEHOLDER_BASE}" />
<link rel="icon" type="image/svg+xml" href="./favicon.svg" />
<link rel="icon" type="image/png" sizes="192x192" href="./icons/icon-192.png" />
<link rel="apple-touch-icon" href="./icons/apple-touch-icon.png" />
<link rel="manifest" href="./manifest.webmanifest" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="케어핏" />
<meta property="og:title" content="케어핏 · 서울 건강검진 비교 (서울 전지역 {total}곳)" />
<meta property="og:description" content="강서·마곡부터 강남·송파·여의도·도심·동북·남부까지. 공식 홈페이지 공개 가격·이벤트·공식 예약 링크를 {CHECK_DATE} 기준으로 비교하는 무료 안내. 광고·제휴 아님." />
<meta property="og:url" content="{PLACEHOLDER_BASE}" />
<meta property="og:locale" content="ko_KR" />
<meta property="og:image" content="{PLACEHOLDER_BASE}og-image.png" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="케어핏 · 서울 건강검진 비교 (서울 전지역 {total}곳)" />
<meta name="twitter:description" content="서울 전지역 {total}개 검진센터 공개 가격·이벤트·공식 예약 링크 비교 · 확인일 {CHECK_DATE} · 광고·제휴 아님" />
<meta name="twitter:image" content="{PLACEHOLDER_BASE}og-image.png" />
{GA4_SLOT}
<script type="application/ld+json">
{jsonld_str}
</script>'''
        footer = f'''
    <footer class="site-footer">
      <strong>케어핏</strong> · 서울 전지역 건강검진 무료 비교·안내 (광고·제휴 아님) · 확인일 {CHECK_DATE}<br/>
      예약·결제는 각 병원 공식 페이지·전화에서 진행하며, 케어핏은 예약 대행·특정 병원 알선·할인 중개가 아닙니다. 의료법 제27조제3항·제56조·표시광고법을 준수합니다.
    </footer>'''
    else:
        title = "케어핏 · 서울 건강검진 비교"
        head_extra = ""
        footer = ""

    detail_block = build_detail_backdrop(centers, mode)
    compare_modal = parts["compare_modal"]
    explore_block = build_explore_tab(centers, parts)
    events_block = build_events_tab(parts)
    saved_block = build_saved_tab(centers, parts)
    guide_block = build_guide_tab(parts, mode)
    filter_block = build_filter_sheet(centers)
    info_block = build_info_sheet(parts, centers)
    compare_bar = """<!-- Compare floating bar -->
<div class="compare-bar" id="compareBar">
  <div class="compare-bar-text" id="compareText">비교 0/3</div>
  <div class="compare-bar-btns">
    <button type="button" class="cmp-clear" id="compareClear">비우기</button>
    <button type="button" class="cmp-open" id="compareOpen">비교하기</button>
  </div>
</div>"""

    if mode == "mini":
        # 미니앱: 플랫폼 링크 한도(서로 다른 주소 100개) 안에 공식 예약·전화 링크가 모두 들어오도록
        # 상세 패널(예약 버튼 줄이 DOM 앞쪽) → 비교 모달 → 탭 순으로 문서 순서를 둔다.
        body = f'''<div class="app">
  {build_header(mode, total)}

  {detail_block}

  {compare_modal}

  {explore_block}

  {events_block}

  {saved_block}

  {guide_block}
  </div>

{parts["bottom_nav"]}

{filter_block}

{info_block}

{parts["b2b_modal"]}

{parts["corr_modal"]}

{compare_bar}

<script>
{js}
</script>
</body>
</html>'''
    else:
        body = f'''<div class="app">
  {build_header(mode, total)}

  {explore_block}

  {events_block}

  {saved_block}

  {guide_block}
  {footer}
  </div>

{parts["bottom_nav"]}

{filter_block}

{info_block}

{detail_block}

{parts["b2b_modal"]}

{parts["corr_modal"]}

{compare_modal}

{compare_bar}

<script>
{js}
</script>
</body>
</html>'''

    doc = f'''<!DOCTYPE html>
<html lang="ko" data-wide>
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<title>{title}</title>
<style>{css}
</style>{head_extra}
</head>
<body>
{body}'''

    if mode == "mini":
        # 미니앱 규칙: 외부 링크는 정적 <a href>만 허용, target/rel 제거
        doc = re.sub(r'\s+target="_blank"', "", doc)
        doc = re.sub(r'\s+rel="noopener noreferrer"', "", doc)
    else:
        # 공개 웹: 외부 링크에 target="_blank" rel="noopener noreferrer"
        def add_target(m):
            tag = m.group(0)
            if "target=" in tag:
                return tag
            return tag[:-1] + ' target="_blank" rel="noopener noreferrer">'
        doc = re.sub(r'<a\b[^>]*?href="https?://[^"]*"[^>]*>', add_target, doc)
    return doc


def write_icons(site: Path):
    from PIL import Image, ImageDraw, ImageFont
    (site / "icons").mkdir(exist_ok=True)
    font_bold = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

    def rounded_icon(size, path):
        scale = 4
        s = size * scale
        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        r = int(s * 0.22)
        d.rounded_rectangle([0, 0, s - 1, s - 1], radius=r, fill=(10, 108, 110, 255))
        w = int(s * 0.095)
        c = s // 2
        arm = int(s * 0.24)
        d.line([(c - arm, c), (c + arm, c)], fill=(255, 255, 255, 255), width=w)
        d.line([(c, c - arm), (c, c + arm)], fill=(255, 255, 255, 255), width=w)
        cr = int(s * 0.075)
        d.ellipse([c - cr, c - cr, c + cr, c + cr], fill=(255, 255, 255, 255))
        img = img.resize((size, size), Image.LANCZOS)
        img.save(path)

    rounded_icon(512, site / "icons" / "icon-512.png")
    rounded_icon(192, site / "icons" / "icon-192.png")
    rounded_icon(180, site / "icons" / "apple-touch-icon.png")

    W, H = 1200, 630
    img = Image.new("RGB", (W, H), (246, 248, 248))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        col = (int(235 + (247 - 235) * t), int(240 + (248 - 240) * t), int(241 + (248 - 241) * t))
        d.line([(0, y), (W, y)], fill=col)
    d.rounded_rectangle([70, 66, 190, 186], radius=30, fill=(10, 108, 110))
    d.line([(130, 92), (130, 160)], fill="white", width=13)
    d.line([(96, 126), (164, 126)], fill="white", width=13)
    d.ellipse([119, 115, 141, 137], fill="white")
    try:
        f_brand = ImageFont.truetype(font_bold, 74)
        f_title = ImageFont.truetype(font_bold, 62)
        f_sub = ImageFont.truetype(font_bold, 30)
        f_small = ImageFont.truetype(font_bold, 24)
    except Exception:
        f_brand = f_title = f_sub = f_small = ImageFont.load_default()
    d.text((214, 82), "케어핏", font=f_brand, fill=(17, 24, 39))
    d.text((214, 168), "서울 건강검진 비교", font=f_small, fill=(75, 85, 99))
    d.text((74, 248), "서울 전지역 41곳 건강검진,", font=f_title, fill=(17, 24, 39))
    d.text((74, 326), "가격부터 이벤트까지 한눈에", font=f_title, fill=(10, 108, 110))
    d.text((76, 428), "강서·마곡 · 강남·서초 · 송파·강동 · 여의도·영등포 · 도심 · 마포·은평 · 동북 · 남부", font=f_small, fill=(75, 85, 99))
    d.rounded_rectangle([74, 492, 1126, 570], radius=22, fill=(227, 241, 240))
    d.text((100, 512), "확인일 2026-12-23 · 출처: 공식 홈페이지 · 광고·제휴 아님 · 예약·결제는 각 병원 공식 페이지에서", font=f_small, fill=(10, 108, 110))
    img.save(site / "og-image.png")


def write_404(site: Path, total):
    html404 = f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="robots" content="noindex" />
<title>404 · 페이지를 찾을 수 없어요 | 케어핏</title>
<link rel="icon" type="image/svg+xml" href="./favicon.svg" />
<style>
  :root {{ --bg:#F7F8F8; --surface:#FFFFFF; --ink:#111827; --ink2:#4B5563; --line:#E5E7EB; --brand:#0A6C6E; --brand-soft:#E3F1F0; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --bg:#0B1214; --surface:#121B1D; --ink:#EEF2F3; --ink2:#B8C4C7; --line:#253336; --brand:#3FBFC1; --brand-soft:#123638; }} }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; background: var(--bg); color: var(--ink); font-family: "Pretendard", -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Noto Sans KR", sans-serif; }}
  main {{ max-width: 560px; margin: 0 auto; padding: 72px 20px 48px; text-align: center; }}
  .mark {{ width: 64px; height: 64px; margin: 0 auto 18px; border-radius: 20px; background: var(--brand); display: grid; place-items: center; }}
  .code {{ font-size: 13px; font-weight: 800; color: var(--brand); background: var(--brand-soft); display: inline-block; padding: 5px 12px; border-radius: 999px; }}
  h1 {{ margin: 14px 0 8px; font-size: 26px; font-weight: 800; letter-spacing: -0.03em; line-height: 1.3; word-break: keep-all; }}
  p {{ margin: 0 0 22px; font-size: 14px; color: var(--ink2); line-height: 1.65; word-break: keep-all; }}
  .card {{ background: var(--surface); border: 1px solid var(--line); border-radius: 20px; padding: 20px; box-shadow: 0 6px 18px rgba(17,24,39,0.06); }}
  a.btn {{ display: inline-flex; align-items: center; justify-content: center; min-height: 50px; padding: 0 22px; border-radius: 14px; background: var(--brand); color: #fff; font-weight: 800; text-decoration: none; font-size: 15px; }}
  @media (prefers-color-scheme: dark) {{ a.btn {{ color: #0B1214; }} }}
  .links {{ margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; }}
  .links a {{ color: var(--brand); font-weight: 700; font-size: 13px; text-decoration: underline; text-underline-offset: 2px; }}
  small {{ display: block; margin-top: 26px; font-size: 11.5px; color: var(--ink2); line-height: 1.6; }}
</style>
</head>
<body>
<main>
  <div class="mark" aria-hidden="true">
    <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5 12h14"/></svg>
  </div>
  <span class="code">404 · 페이지를 찾을 수 없어요</span>
  <h1>링크가 바뀌었거나 주소가 잘못 입력됐어요</h1>
  <p>케어핏 메인 화면에서 서울 전지역 {total}개 검진센터의 공개 가격·이벤트·공식 예약 링크를 다시 찾아보세요.</p>
  <div class="card">
    <a class="btn" href="./">케어핏 건강검진 찾기로 이동 ↗</a>
    <div class="links">
      <a href="./?tab=events">공개 이벤트 보기</a>
      <a href="./?tab=guide">예약 안내·FAQ</a>
      <a href="./?region=gangnam">강남·서초 검진센터</a>
      <a href="./?region=gangseo">강서·마곡 검진센터</a>
    </div>
  </div>
  <small>케어핏은 각 병원 공식 홈페이지 공개 정보를 정리한 무료 비교·안내 서비스예요. 예약·결제는 각 병원 공식 페이지·전화에서 진행해요.<br/>확인일 {CHECK_DATE} · 광고·제휴 아님 · 알선·중개 아님</small>
</main>
</body>
</html>
'''
    (site / "404.html").write_text(html404, encoding="utf-8")


def write_readme(site: Path, total):
    readme = f'''# 케어핏 (CareFit) · 서울 전지역 건강검진 비교 공개 웹사이트

서울 전지역 실제 건강검진기관 **{total}곳**(강서·마곡 12곳 + 서울 8개 권역 29곳)의 공개 가격·이벤트·운영시간·공식 예약 링크를 비교하는 **무료 정적 웹사이트**입니다.
GitHub Pages에서 무료로 바로 배포할 수 있도록 외부 서버·빌드 의존성 없이 완성된 정적 파일로 구성되어 있습니다.

- 기준 확인일: **{CHECK_DATE}**
- 원칙: 공식 홈페이지에 공개된 정보만 수록 · 가격 미공개 기관은 추정하지 않고 `홈페이지 문의`로 표시 · 광고·제휴 아님 · 예약·결제는 각 병원 공식 페이지/전화에서 진행(알선·중개 아님)

## 1. 파일 구성

| 파일 | 설명 |
| --- | --- |
| `index.html` | 메인 정적 페이지 (서울 전지역 {total}곳 카드·상세·비교·이벤트·이용가이드·FAQ, SEO 메타, JSON-LD, GA4 슬롯 포함) |
| `404.html` | GitHub Pages 404 페이지 (메인으로 돌아가기 링크) |
| `robots.txt` | 검색엔진 크롤링 허용 + sitemap 주소 (배포 URL로 치환 필요) |
| `sitemap.xml` | 사이트맵 (배포 URL로 치환 필요) |
| `manifest.webmanifest` | PWA 매니페스트 (홈 화면 추가용) |
| `favicon.svg` | SVG 파비콘 |
| `icons/` | `icon-192.png`, `icon-512.png`, `apple-touch-icon.png` |
| `og-image.png` | Open Graph/Twitter 공유 미리보기 이미지 (1200×630) |
| `.nojekyll` | GitHub Pages Jekyll 처리 비활성화 |
| `_build/` | 재생성·검증용 소스(`build_site.py`, `verify.py`, `centers_all.json`, `static_parts.json`, `extract_centers.py`, `centers_new.json`) — 배포에는 포함되어도 무방하며 사이트에서 링크하지 않습니다. |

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
4. 1~2분 뒤 `https://chounggeonlee-ship-it.github.io/carefit/` 에서 공개됩니다.

## 3. D0 체크리스트 (공개 URL 오픈 당일)

- [ ] **GA4 Measurement ID 넣기**: `index.html`의 `<meta name="carefit-ga4-id" content="" />`의 `content`에 `G-XXXXXXXXXX` 값을 넣습니다.
      → 자동으로 gtag.js가 로드되고 `cfTrack()`이 `window.dataLayer` + `window.gtag('event', ...)`로 같은 이벤트를 전송합니다.
      (`filter_use`, `outbound_official_click`, `detail_open`, `compare_open`, `b2b_request_submit`, `correction_open`, `share_copy`, `more_click`, `info_open`, `save_toggle` 등 — 기존 `localStorage cf_ev_*` 기록·JSON/CSV 내보내기는 그대로 유지)
- [x] **실제 URL로 치환(완료)**: `https://chounggeonlee-ship-it.github.io/carefit/` 기준으로 `index.html`의 `canonical`·`og:url`·`og:image`·`twitter:image`·`JSON-LD(@id·url·target)`, `robots.txt`의 `Sitemap`, `sitemap.xml`의 `loc`를 반영했습니다. 커스텀 도메인 연결 시 같은 위치를 함께 바꿉니다.
- [ ] **Google Search Console** 등록 → 사이트 소유 확인 → `sitemap.xml` 제출
- [ ] (선택) **커스텀 도메인 연결**:
      1. 저장소 Settings → Pages → Custom domain에 도메인 입력(예: `carefit.kr`) → 저장
      2. 도메인 DNS 관리에서 GitHub Pages 레코드 설정
         - `www` 서브도메인: `CNAME → chounggeonlee-ship-it.github.io`
         - 루트 도메인: `A → 185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` (또는 GitHub Pages 공식 안내 최신 IP 사용)
      3. 저장소 루트에 `CNAME` 파일(내용: 도메인 한 줄)이 생기면 HTTPS(Enforce HTTPS)를 켭니다.
      4. `canonical`·`og:url`·`sitemap.xml`·`robots.txt` 주소도 커스텀 도메인으로 맞춥니다.
- [ ] (선택) 공개 전 보건의료·표시광고 전문 변호사 검토

## 4. 데이터 수정·갱신 방법

- `index.html`은 완성된 정적 HTML입니다. 직접 수정하거나, `_build/centers_all.json`을 수정한 뒤 다시 실행하면 **피클 미니앱(`mini-apps/carefit-seoul/index.html`)과 공개 웹(`websites/carefit/index.html`)이 함께 재생성**됩니다.
  ```bash
  python3 websites/carefit/_build/build_site.py              # 미니앱 + 웹
  python3 websites/carefit/_build/build_site.py --web-only   # 웹만
  ```
- **확인일 갱신**: `_build/build_site.py`의 `CHECK_DATE`를 새 확인일로 바꾸고 다시 실행한 뒤, 바뀐 가격·이벤트는 공식 홈페이지에서 재확인해 `_build/centers_all.json`을 수정합니다.
- `_build/extract_centers.py`는 이전 버전(41곳 전체 HTML)에서 `centers_all.json`·`static_parts.json`을 1회 추출한 마이그레이션 기록입니다(재실행 불필요).
- **피클 미니앱 링크 한도 대응**: 피클 미니앱은 서로 다른 링크 주소 100개까지만 탭해서 열립니다. 그래서 `build_site.py`의 미니앱 빌드(`--mini-only`에 해당하는 모드)에서만 ① 각 상세 패널의 공식 예약 버튼 줄을 문서 앞쪽에 배치(CSS `order`로 시각 위치는 맨 아래 유지)하고, ② 보조 출처·추가 안내 링크는 탭되지 않는 라벨 텍스트로 표시합니다. 공개 웹(`websites/carefit/index.html`)은 모든 출처·보조 링크를 정적 `<a href>`로 그대로 유지합니다. 결과적으로 미니앱은 고유 주소 92개로 41곳 공식 예약(CTA)·전화 링크가 모두 한도 안에 들어옵니다.

## 5. UI/기능 요약 (초미니멀 UX · 2026-12-23 리디자인)

- **첫 화면 4층 구조**: 컴팩트 헤더(로고 + `공식 정보 기준 · 광고 아님` 배지) → 검색창 1줄 → 가로 스크롤 권역 칩(서울 전체 기본) → `필터` 버튼 + 빠른 칩 5개(전체 / 가격 공개 / 대장내시경 / MRI / 주말) → 리스트 메타(총 N곳 · {CHECK_DATE} 공식 홈페이지 기준 · 정보 공개순 ▾)
- **초미니멀 카드 3~4줄**: 병원명 + 저장(♡) / 자치구·기관 종별 / 대표 가격 1줄(미공개는 회색 `홈페이지 문의`) / 핵심 태그 최대 2개 + `상세`·`비교 +` 미니 버튼(44px). 카드 본문을 눌러도 상세 바텀시트가 열립니다.
- **상세로 수납**: 확인일·출처·특징·전화·운영시간·주소·공개 패키지·이벤트·공식 출처·예약 링크·전화·링크 복사·공유용 요약은 모두 상세 바텀시트 안에 유지됩니다.
- **초기 10곳 + `더 보기 (남은 N곳)`**: 검색·필터 시에는 조건에 맞는 결과 전체를 즉시 표시합니다.
- **필터 시트**: 권역/자치구(권역 선택 시 해당 자치구 표시)·상황별 테마 6종·기관 종별(의원·상급종합·병원·종합·전문기관)·검진 유형·가격대(전체/가격 공개/50만원 이하/50~100만원/100만원+/가격 미공개). 적용 개수는 `필터` 버튼 숫자 배지로만 표시.
- **정렬**: `정보 공개순`(광고·제휴와 무관하게 가격 명시 여부 + 공개 테마 수 + 이벤트 유무, 동률 시 가나다순) · `가격 낮은순` · `이름순`
- **비교**: 1곳 이상 담으면 하단 네비 위에 비교 바가 뜨고, 최대 3곳을 나란히 비교(PC에서는 전체 폭 활용)
- **이벤트·테마·HR 안내는 리스트 아래로**: `지금 진행 중인 이벤트`(3곳 4건), `테마로 찾기` 칩, 광고·제휴 예시 슬롯, 정렬 안내, 공유·정정 제보·HR 데모 버튼, 법적 고지. 상단 배지를 누르면 `케어핏 안내` 시트(이원화 고지)가 열립니다.
- **URL 공유**: 필터·비교 상태가 `?region=gangnam&gu=강남구&type=종합검진&price=u50&theme=colon&sort=info&tab=explore&cmp=id1,id2` 형태로 주소창에 자동 반영
- **반응형**: 모바일(375~430px) 하단 네비·바텀시트, 데스크톱(960px+) 헤더 네비·3열 카드 그리드·와이드 비교 모달, 다크 모드 대응
- **외부 링크**: 모든 공식 홈페이지·예약·전화 링크는 정적 `<a href>`이며 공개 웹에서는 외부 링크에 `target="_blank" rel="noopener noreferrer"` 적용(미니앱은 target 없이 정적 `<a href>`)
- **법적·중립성 장치**: 상단 배지(공격적인 배너 없음), 하단 의료법 제27조제3항·제56조·표시광고법 면책, `광고·제휴 영역 (예시) · 현재 광고 아님` 배지, 정보 정정 제보(로컬 데모), HR B2B 비교표 요청(로컬 데모)
- **이벤트·할인 인용 주의문**: `기간·조건 변동 가능, 최종 금액은 병원 확인 필요`

## 6. 데이터 신뢰·표기 기준

1. 기관명·주소·전화·운영시간·예약 방식은 각 병원 **공식 홈페이지** 공개 내용 기준(확인일 {CHECK_DATE})입니다.
2. 가격이 공개되지 않은 기관은 **추정하지 않고** `가격 미공개 · 홈페이지·전화 문의`로 표시합니다. 공개 가격이 있는 곳은 공식 페이지 금액을 그대로 인용합니다.
3. 모든 상세 시트·비교표·안내 시트에 `확인일 {CHECK_DATE} · 출처: 공식 홈페이지 · 광고·제휴 아님` 메타데이터를 표기하고, 리스트 상단에 `{CHECK_DATE} 공식 홈페이지 기준`을 1회 공통 표기합니다.
4. 특정 기관 우선 노출·순위 조작·주관적 최상급 표현을 배제하고, `정보 공개순` 산식만 사용합니다.
5. 이벤트·할인은 기간·조건 변동 가능성을 병기하며, 예약·결제는 각 병원 공식 페이지·전화에서만 진행합니다.
6. 사용자 개인정보(실명·사번·연락처 등)와 내부 병원 자료는 포함하지 않았습니다.
'''
    (site / "README.md").write_text(readme, encoding="utf-8")


def main():
    args = set(sys.argv[1:])
    do_mini = "--web-only" not in args
    do_web = "--mini-only" not in args

    data = json.loads((BUILD_DIR / "centers_all.json").read_text(encoding="utf-8"))
    parts = json.loads((BUILD_DIR / "static_parts.json").read_text(encoding="utf-8"))
    centers = data["centers"]
    assert len(centers) == 41, len(centers)
    assert [c["index"] for c in centers] == list(range(41))
    assert len({c["id"] for c in centers}) == 41

    if do_mini:
        mini_html = render_page("mini", centers, parts)
        assert 'target="_blank"' not in mini_html, "mini-app must not contain target=_blank"
        MINI_SRC.write_text(mini_html, encoding="utf-8")
        print(f"OK mini-app: {MINI_SRC.relative_to(ROOT)} {os.path.getsize(MINI_SRC):,} bytes")

    if do_web:
        web_html = render_page("web", centers, parts)
        (SITE_DIR / "index.html").write_text(web_html, encoding="utf-8")

        (SITE_DIR / "robots.txt").write_text(
            "User-agent: *\nAllow: /\n\n# GitHub Pages 공개 주소 기준 (커스텀 도메인 연결 시 변경)\n"
            f"Sitemap: {PLACEHOLDER_BASE}sitemap.xml\n", encoding="utf-8")
        (SITE_DIR / "sitemap.xml").write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- GitHub Pages 공개 주소 기준 (커스텀 도메인 연결 시 변경) -->
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{PLACEHOLDER_BASE}</loc>
    <lastmod>{CHECK_DATE}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
''', encoding="utf-8")
        manifest = {
            "name": "케어핏 · 서울 건강검진 비교",
            "short_name": "케어핏",
            "description": "서울 전지역 41개 검진센터의 공개 가격·이벤트·공식 예약 링크를 비교하는 무료 안내 사이트",
            "lang": "ko",
            "start_url": "./",
            "scope": "./",
            "display": "standalone",
            "background_color": "#F7F8F8",
            "theme_color": "#0A6C6E",
            "icons": [
                {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                {"src": "favicon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"},
            ],
        }
        (SITE_DIR / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")
        (SITE_DIR / "favicon.svg").write_text('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="케어핏">
  <rect width="64" height="64" rx="16" fill="#0A6C6E"/>
  <path d="M32 16v32M16 32h32" stroke="#FFFFFF" stroke-width="7" stroke-linecap="round"/>
  <circle cx="32" cy="32" r="5.5" fill="#FFFFFF"/>
</svg>
''', encoding="utf-8")

        write_icons(SITE_DIR)
        write_404(SITE_DIR, len(centers))
        write_readme(SITE_DIR, len(centers))
        print(f"OK web: websites/carefit/index.html {os.path.getsize(SITE_DIR / 'index.html'):,} bytes, total centers = {len(centers)}")


if __name__ == "__main__":
    main()
