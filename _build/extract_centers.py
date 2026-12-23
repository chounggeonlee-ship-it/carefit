#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
(1회성 마이그레이션 도구) 기존 41곳 공개 웹(`websites/carefit/index.html`)에서
기관 카드 데이터·상세 패널·안내 탭 등 정적 조각을 추출해
`centers_all.json` 과 `static_parts.json` 을 만든다.
새 빌드 스크립트(build_site.py)는 이 두 파일만 읽어 미니앱/웹을 함께 생성한다.
"""
import json
import re
import html
from pathlib import Path

BUILD = Path(__file__).resolve().parent
SITE_INDEX = BUILD.parent / "index.html"

src = SITE_INDEX.read_text(encoding="utf-8")


def section_inner(doc, start_marker, end_marker):
    s = doc.index(start_marker)
    s = doc.index(">", s) + 1
    e = doc.index(end_marker, s)
    return doc[s:e]


def cut(doc, start_marker, end_marker):
    s = doc.index(start_marker)
    e = doc.index(end_marker, s) + len(end_marker)
    return doc[s:e]


# ── 1. 기관 카드 41곳 (centerGrid) ──────────────────────────────────────────
grid_start = src.index('<div class="grid" id="centerGrid">')
grid_end = src.index("</div>", src.index('<aside class="ad-slot" id="adSlot"', grid_start))
grid_html = src[grid_start:grid_end]

card_re = re.compile(r'<article class="card" data-center="[^"]+"[\s\S]*?</article>')
cards = card_re.findall(grid_html)
assert len(cards) == 41, len(cards)


def attr(tag, name):
    m = re.search(r'\b' + re.escape(name) + r'="([^"]*)"', tag)
    return html.unescape(m.group(1)) if m else ""


def text_of(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment)
    return html.unescape(re.sub(r"\s+", " ", t)).strip()


centers = []
for i, card in enumerate(cards):
    open_tag = card[: card.index(">") + 1]
    c = {
        "index": i,
        "id": attr(open_tag, "data-center"),
        "name": attr(open_tag, "data-name"),
        "region": attr(open_tag, "data-region"),
        "gu": attr(open_tag, "data-gu"),
        "districtShort": attr(open_tag, "data-district"),
        "clinic": attr(open_tag, "data-clinic"),
        "types": [x for x in attr(open_tag, "data-types").split("|") if x],
        "themes": [x for x in attr(open_tag, "data-themes").split(",") if x],
        "min": attr(open_tag, "data-min"),
        "max": attr(open_tag, "data-max"),
        "mid": attr(open_tag, "data-mid"),
        "search": attr(open_tag, "data-search"),
    }
    m = re.search(r'<span class="price-big[^"]*">(.*?)</span>\s*<span class="price-sub">(.*?)</span>', card, re.S)
    c["priceBig"] = text_of(m.group(1)) if m else ""
    c["priceSub"] = text_of(m.group(2)) if m else ""
    m = re.search(r'<p class="card-features">(.*?)</p>', card, re.S)
    c["features"] = text_of(m.group(1)) if m else ""
    m = re.search(r'<div class="card-promo">.*?<span>(.*?)</span></div>', card, re.S)
    c["promo"] = text_of(m.group(1)) if m else ""
    m = re.search(r'<a class="card-cta" href="([^"]+)"[^>]*>(.*?)</a>', card, re.S)
    c["ctaUrl"] = html.unescape(m.group(1)) if m else ""
    c["ctaLabel"] = text_of(m.group(2)) if m else ""
    m = re.search(r'<a class="card-call" href="tel:([^"]+)"', card)
    c["tel"] = html.unescape(m.group(1)) if m else ""
    m = re.search(r'<a class="card-call"[^>]*aria-label="([^"]*)"', card)
    c["callLabel"] = html.unescape(m.group(1)) if m else ""
    centers.append(c)

ids = [c["id"] for c in centers]
assert len(set(ids)) == 41, "duplicate ids"

# ── 2. 상세 패널 41개(내부 HTML) ───────────────────────────────────────────
detail_panels = {}
for m in re.finditer(r'<section class="detail-panel" data-detail="([^"]+)" hidden>([\s\S]*?)</section>', src):
    detail_panels[m.group(1)] = m.group(2)
assert len(detail_panels) == 41, len(detail_panels)
assert set(detail_panels) == set(ids)

for c in centers:
    dh = detail_panels[c["id"]].strip("\n")
    c["detailHtml"] = dh
    m = re.search(r'<span>주소</span><strong>(.*?)</strong>', dh, re.S)
    c["address"] = text_of(m.group(1)) if m else ""
    m = re.search(r'<span>전화</span><strong>(.*?)</strong>', dh, re.S)
    c["phoneDisplay"] = text_of(m.group(1)) if m else ""
    m = re.search(r'<span>기관 종별</span><strong>(.*?)</strong>', dh, re.S)
    c["clinicLabel"] = text_of(m.group(1)) if m else ""

# ── 3. 정적 조각 ──────────────────────────────────────────────────────────
parts = {}

# 이벤트 탭 내부
parts["events_inner"] = section_inner(src, '<section id="tab-events" class="hidden">', "\n  </section>\n\n\n  <!-- Saved tab -->").strip("\n")

# 저장 탭 헤드
m = re.search(r'<section id="tab-saved" class="hidden">\s*(<div class="tab-panel-head">[\s\S]*?</div>)', src)
parts["saved_head"] = m.group(1)

# 가이드 탭: guideList 앞부분 / guideList 내부 / 뒷부분
g_start = src.index('<section id="tab-guide" class="hidden">')
g_list_start = src.index('<div class="guide-list" id="guideList">')
parts["guide_intro"] = src[g_start:g_list_start].replace('<section id="tab-guide" class="hidden">', "", 1).strip("\n")
inner_start = src.index(">", g_list_start) + 1
# guideList 끝: 다음 '\n    </div>\n\n    <div class="section-note">'
g_list_end = src.index('\n    </div>\n\n    <div class="section-note">', inner_start)
parts["guide_list_inner"] = src[inner_start:g_list_end].strip("\n")
g_tab_end = src.index("\n  </section>\n    <footer class=\"site-footer\">", g_list_end)
parts["guide_foot"] = src[g_list_end + len("\n    </div>"):g_tab_end].strip("\n")

# 모달
parts["b2b_modal"] = cut(src, '<!-- HR B2B demo modal -->\n<div class="backdrop" id="b2bBackdrop"', "\n</div>\n\n<!-- Correction demo modal -->").replace("\n\n<!-- Correction demo modal -->", "")
parts["corr_modal"] = cut(src, '<!-- Correction demo modal -->\n<div class="backdrop" id="corrBackdrop"', "\n</div>\n\n<div class=\"backdrop\" id=\"detailBackdrop\"").replace("\n\n<div class=\"backdrop\" id=\"detailBackdrop\"", "")
parts["compare_modal"] = cut(src, '<!-- Compare Modal (static columns toggled by JS) -->\n<div class="backdrop" id="compareBackdrop"', "\n</div>\n\n<script>").replace("\n\n<script>", "")
parts["bottom_nav"] = cut(src, "<!-- Bottom nav -->\n<nav class=\"bottom-nav\"", "</nav>")

# 탐색 탭 하단 정적 조각들
parts["notice_foot"] = cut(src, '<div class="notice-foot">', "</div>").replace("공식 홈페이지에 공개된 정보를 정리한", "공식 홈페이지에 공개된 정보를 정리한")
parts["ad_slot"] = cut(src, '<aside class="ad-slot" id="adSlot"', "</aside>")
m = re.search(r'<div class="promo-row">[\s\S]*?</div>\s*\n\s*</div>\s*\n\s*\n\s*<div class="section-head list-head">', src)
promo_block = src[src.index('<div class="promo-row">'): src.index('<div class="section-head list-head">')]
# promo-row 는 중첩 div 가 있어 마지막 </article> 다음 </div> 까지 자른다
last_art = promo_block.rindex("</article>")
parts["promo_row"] = promo_block[: last_art + len("</article>")].strip() + "\n      </div>"

# 기본 스타일시트(기존 미니앱 원본 CSS 100% 보존 → 리디자인 레이어에서 덮어씀)
mini_src = (BUILD.parents[2] / "mini-apps" / "carefit-seoul" / "index.html").read_text(encoding="utf-8")
m = re.search(r"<style>\n([\s\S]*?)\n</style>", mini_src)
assert m, "base css not found"
parts["base_css"] = m.group(1)

out = {
    "checkDate": "2026-12-23",
    "total": len(centers),
    "centers": centers,
}
# 2026-12-23 검증: http://www.dmchc.org/ 는 https://www.dmchc.org/ 로 정상 응답(200) → https로 통일
_cj = json.dumps(out, ensure_ascii=False, indent=1).replace("http://www.dmchc.org/", "https://www.dmchc.org/")
_pj = json.dumps(parts, ensure_ascii=False, indent=1).replace("http://www.dmchc.org/", "https://www.dmchc.org/")
(BUILD / "centers_all.json").write_text(_cj, encoding="utf-8")
(BUILD / "static_parts.json").write_text(_pj, encoding="utf-8")

print("centers:", len(centers))
print("parts:", {k: len(v) for k, v in parts.items()})
for c in centers[:3] + centers[12:14]:
    print(c["index"], c["id"], "|", c["region"], c["gu"], c["districtShort"], c["clinic"], c["themes"], "|", c["priceBig"], "/", c["priceSub"], "|", c["promo"])
from collections import Counter
print("themes:", Counter(t for c in centers for t in c["themes"]))
print("regions:", Counter(c["region"] for c in centers))
print("clinics:", Counter(c["clinic"] for c in centers))
