#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""케어핏 산출물 검증: HTML 태그 밸런스 · JS esprima 구문 · 41곳 데이터/패널/링크 무손실 확인."""
import html as htmlmod
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import esprima
from lxml import html as LH

ROOT = Path(__file__).resolve().parents[3]
BUILD = Path(__file__).resolve().parent
WEB = ROOT / "websites" / "carefit" / "index.html"
MINI = ROOT / "mini-apps" / "carefit-seoul" / "index.html"

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class Balance(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(("extra close", tag, self.getpos()))
            return
        if self.stack[-1] == tag:
            self.stack.pop()
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i] == tag:
                self.errors.append(("unclosed", self.stack[i + 1:], self.getpos()))
                del self.stack[i:]
                return
        self.errors.append(("stray close", tag, self.getpos()))


def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def check(path, mode):
    errs = []
    notes = []
    src = path.read_text(encoding="utf-8")
    data = json.loads((BUILD / "centers_all.json").read_text(encoding="utf-8"))
    centers = data["centers"]

    # 1. 태그 밸런스
    b = Balance()
    b.feed(src)
    b.close()
    if b.errors or b.stack:
        errs.append(f"tag balance: {b.errors[:3]} stack={b.stack[:5]}")
    notes.append("HTML 태그 밸런스 OK")

    # 2. JS esprima
    scripts = re.findall(r'<script(?![^>]*ld\+json)(?![^>]*src)[^>]*>([\s\S]*?)</script>', src)
    for i, s in enumerate(scripts):
        try:
            esprima.parseScript(s)
        except Exception as e:  # noqa
            errs.append(f"esprima script{i}: {e}")
    notes.append(f"JS esprima OK ({len(scripts)} inline script)")

    doc = LH.fromstring(src)
    present_ids = set(doc.xpath("//@id"))

    # 3. 데이터 개수
    cards = doc.xpath('//*[@id="centerGrid"]/article[contains(@class,"card")]')
    saved = doc.xpath('//*[@id="savedGrid"]/article[contains(@class,"card")]')
    panels = doc.xpath('//section[contains(@class,"detail-panel")]')
    guides = doc.xpath('//*[@id="guideList"]/div[contains(@class,"guide-card")]')
    cmp_cols = set(doc.xpath("//td[@data-cmp-col]/@data-cmp-col"))
    ev_rows = doc.xpath('//table[@id="eventTable"]//tr[@data-ev-item]')
    faqs = doc.xpath('//details[contains(@class,"faq-item")]')
    if len(cards) != 41: errs.append(f"cards {len(cards)}")
    if len(saved) != 41: errs.append(f"saved {len(saved)}")
    if len(panels) != 41: errs.append(f"panels {len(panels)}")
    if len(guides) != 41: errs.append(f"guides {len(guides)}")
    if len(cmp_cols) != 41: errs.append(f"cmp_cols {len(cmp_cols)}")
    if len(ev_rows) != 4: errs.append(f"event rows {len(ev_rows)}")
    if len(faqs) != 5: errs.append(f"faqs {len(faqs)}")
    ids = [c.get("data-center") for c in cards]
    if len(set(ids)) != 41: errs.append("card ids dup")
    if set(ids) != {c["id"] for c in centers}: errs.append("card ids != centers_all")
    if set(doc.xpath("//section[contains(@class,'detail-panel')]/@data-detail")) != set(ids): errs.append("detail ids mismatch")
    if cmp_cols != set(ids): errs.append("cmp col ids mismatch")
    notes.append("카드 41 · 저장카드 41 · 상세패널 41 · 가이드카드 41 · 비교표 41열 · 이벤트 4건 · FAQ 5개")

    # 4. 카드 3~4줄 구조 확인 (카드 안에 긴 설명·확인일 메타·전화·CTA 없음)
    for c in cards:
        row1 = c.xpath('./div[contains(@class,"card-row1")]')
        if not row1 or not row1[0].xpath("./h3[contains(@class,'card-title')]/text()"):
            errs.append("card row1/title missing: " + (c.get("data-center") or ""))
        if not c.xpath('./div[contains(@class,"card-meta-line")]'):
            errs.append("card meta line missing")
        if not c.xpath('./div[contains(@class,"card-price-row")]//span[contains(@class,"price-big")]'):
            errs.append("card price missing")
        if not c.xpath('./div[contains(@class,"card-row4")]//button[@data-open]'):
            errs.append("card 상세 button missing")
        if not c.xpath('./div[contains(@class,"card-row4")]//button[@data-cmp]'):
            errs.append("card 비교 button missing")
        if c.xpath('.//a[starts-with(@href,"http")]') or c.xpath('.//a[starts-with(@href,"tel:")]'):
            errs.append("card still has external/tel link: " + (c.get("data-center") or ""))
        legacy_cls = {"card-features", "card-meta", "card-cta", "card-top", "card-price", "card-links", "card-promo", "card-call"}
        for el in c.xpath(".//*[@class]"):
            if legacy_cls & set(el.get("class").split()):
                errs.append("card has legacy verbose block: " + (c.get("data-center") or ""))
                break
        if len(c.xpath('./div[contains(@class,"card-tags")]/span[contains(@class,"tag")]')) > 2:
            errs.append("more than 2 tags")
        if len(c.xpath('./div[contains(@class,"card-row4")]//button')) != 2 + 0 and len(c.xpath('./div[contains(@class,"card-row4")]//button')) != 2:
            pass
    notes.append("카드 구조: 병원명+♡ / 자치구·종별 / 가격 1줄 / 태그 최대 2개+상세·비교+ (카드 내 외부·전화 링크 없음)")

    # 5. 데이터 무손실 (centers_all 대비)
    doc_by_id = {p.get("data-detail"): p for p in panels}
    card_by_id = {c.get("data-center"): c for c in cards}
    for c in centers:
        cid = c["id"]
        card = card_by_id.get(cid)
        if card is None:
            errs.append("card missing " + cid)
            continue
        if card.get("data-name") != c["name"]: errs.append("name mismatch " + cid)
        if card.get("data-search") != c["search"]: errs.append("search mismatch " + cid)
        if card.get("data-themes") != ",".join(c["themes"]): errs.append("themes mismatch " + cid)
        if card.get("data-min") != c["min"] or card.get("data-max") != c["max"]: errs.append("price attr mismatch " + cid)
        if card.get("data-region") != c["region"] or card.get("data-gu") != c["gu"]: errs.append("region mismatch " + cid)
        card_txt = strip_tags(LH.tostring(card, encoding="unicode"))
        if c["name"] not in card_txt: errs.append("title text missing " + cid)
        # 상세 패널: 원본 detailHtml( target/rel 제거 ) 포함 여부
        want = re.sub(r'\s+target="_blank"', "", c["detailHtml"])
        want = re.sub(r'\s+rel="noopener noreferrer"', "", want).strip()
        got = LH.tostring(doc_by_id[cid], encoding="unicode", with_tail=False)
        got_inner = re.sub(r'^<section[^>]*>|</section>$', "", got.strip(), flags=re.S).strip()
        got_norm = re.sub(r'\s+target="_blank"', "", got_inner)
        got_norm = re.sub(r'\s+rel="noopener noreferrer"', "", got_norm).strip()
        # lxml 재직렬화 차이를 피하기 위해 텍스트 기준으로 비교
        norm_txt = lambda t: strip_tags(htmlmod.unescape(t)).replace("↗", "").strip()
        if mode == "web":
            if norm_txt(want) != norm_txt(got_norm):
                errs.append("detail text mismatch " + cid)
        else:
            # 미니앱은 예약 버튼 줄(sheet-foot)이 DOM 앞쪽으로 이동 → 단어 단위 무손실 비교
            if sorted(norm_txt(want).split()) != sorted(norm_txt(got_norm).split()):
                wa, ga = norm_txt(want).split(), norm_txt(got_norm).split()
                diff = [x for x in wa if x not in ga][:5]
                errs.append(f"detail text mismatch {cid} diff={diff}")
        if c["ctaUrl"] not in htmlmod.unescape(LH.tostring(doc_by_id[cid], encoding="unicode")):
            errs.append("detail cta url missing " + cid)
        # 저장 카드 존재
        if not doc.xpath(f'//*[@id="savedGrid"]/article[@data-saved-card="{cid}"]'):
            errs.append("saved card missing " + cid)
    notes.append("41곳 카드 속성·상세 패널 텍스트·공식 URL 전부 일치")

    # 6. 링크
    links = doc.xpath('//a[starts-with(@href,"http")]')
    tels = doc.xpath('//a[starts-with(@href,"tel:")]')
    parts = json.loads((BUILD / "static_parts.json").read_text(encoding="utf-8"))

    def cnt(s):
        return len(re.findall(r'<a\b[^>]*href="https?://', s))

    exp_http = sum(cnt(c["detailHtml"]) for c in centers) + sum(cnt(parts[k]) for k in ["guide_list_inner", "guide_foot", "events_inner", "compare_modal", "promo_row"])
    exp_tel = sum(len(re.findall(r'href="tel:', c["detailHtml"])) for c in centers) + len(re.findall(r'href="tel:', parts["guide_list_inner"])) + len(re.findall(r'href="tel:', parts["compare_modal"]))
    if len(tels) != exp_tel: errs.append(f"tel links {len(tels)} != {exp_tel}")
    if mode == "web":
        if len(links) != exp_http: errs.append(f"http links {len(links)} != {exp_http}")
        bad = [a for a in links if a.get("target") != "_blank" or a.get("rel") != "noopener noreferrer"]
        if bad: errs.append(f"{len(bad)} web links missing target/rel")
        notes.append(f"공개 웹 링크: http {len(links)}개 전부 target=_blank rel=noopener noreferrer, tel {len(tels)}개")
    else:
        if doc.xpath("//*[@target]"): errs.append("mini-app has target attr")
        if doc.xpath("//script[@src] | //link[@rel='stylesheet'] | //img[starts-with(@src,'http')]"): errs.append("mini-app has external resource")
        if "data-wide" not in src.split(">", 2)[1]: errs.append("mini-app missing data-wide")
        # 피클 미니앱은 서로 다른 링크 주소 100개까지만 탭해서 열림 → 예약(CTA)·전화가 모두 한도 안에 있어야 함
        seq = []
        for m in re.finditer(r'<a\b[^>]*href="([^"]+)"', src):
            h = htmlmod.unescape(m.group(1))
            if h.startswith(("http", "tel:")) and h not in seq:
                seq.append(h)
        if len(seq) > 100: errs.append(f"mini unique addresses {len(seq)} > 100")
        for c in centers:
            if c["ctaUrl"] not in seq[:100]: errs.append("CTA beyond 100-address limit: " + c["id"])
            if "tel:" + c["tel"] not in seq[:100]: errs.append("tel beyond 100-address limit: " + c["id"])
        http_left = [h for h in seq if h.startswith("http://")]
        bad_http = [h for h in http_left if h != "http://www.seoulmedicare.com/"]
        if bad_http: errs.append("non-https links: " + str(bad_http))
        cta_last = max(seq.index(c["ctaUrl"]) + 1 for c in centers)
        tel_last = max(seq.index("tel:" + c["tel"]) + 1 for c in centers)
        if len(links) != len(doc.xpath('//a[starts-with(@href,"https://")]')) + len(doc.xpath('//a[starts-with(@href,"http://")]')):
            pass
        notes.append(f"미니앱 링크: 고유 주소 {len(seq)}개(한도 100 이내) · 공식 예약(CTA) 최대 {cta_last}번째 · 전화 최대 {tel_last}번째 → 41곳 예약·전화 모두 탭 가능")
        notes.append(f"미니앱 정적 <a href>: http {len(links)}개(그중 http:// {len(http_left)}개는 https 미지원 서울메디케어) · tel {len(tels)}개 · target 0개 · 외부 리소스 0개")
    # 정적 링크 규칙: JS가 innerHTML로 <a> 생성 안 함
    js = scripts[-1]
    if re.search(r'innerHTML\s*=\s*[^;]*<a\b', js): errs.append("JS builds <a> via innerHTML")
    missing_ids = sorted(i for i in set(re.findall(r'getElementById\("([^"]+)"\)', js)) if i not in present_ids)
    if missing_ids: errs.append(f"JS getElementById missing: {missing_ids}")
    notes.append("JS가 참조하는 모든 id 존재 · innerHTML로 링크 생성 없음")

    # 7. SEO / 잔재
    body_part = src.split("</style>", 1)[1]
    for legacy in ["quick-filters", "qDistrict", "appliedRow", "hero-title", "b2b-banner", "qRegion"]:
        if legacy in body_part: errs.append("legacy markup left: " + legacy)
    if mode == "web":
        if not doc.xpath('//meta[@name="description"]'): errs.append("no meta description")
        if not doc.xpath('//link[@rel="canonical"]'): errs.append("no canonical")
        if not doc.xpath('//meta[@property="og:title"]'): errs.append("no og:title")
        if not doc.xpath('//meta[@name="carefit-ga4-id"]'): errs.append("no GA4 slot")
        ld = doc.xpath('//script[@type="application/ld+json"]/text()')
        if len(ld) != 1: errs.append("jsonld missing")
        else:
            j = json.loads(ld[0])
            graph = {g["@type"]: g for g in j["@graph"]}
            if graph["ItemList"]["numberOfItems"] != 41 or len(graph["ItemList"]["itemListElement"]) != 41: errs.append("jsonld itemlist != 41")
            if len(graph["FAQPage"]["mainEntity"]) != 5: errs.append("jsonld faq != 5")
            if "WebSite" not in graph: errs.append("jsonld website missing")
        notes.append("SEO: description/canonical/OG/Twitter/GA4 슬롯/JSON-LD(WebSite+FAQ 5+ItemList 41) OK")

    # 8. 첫 화면 접기(초기 10곳) + 정보 시트
    visible_init = [c for c in cards if c.get("hidden") is None]
    if len(visible_init) != 10: errs.append(f"initial visible cards {len(visible_init)} != 10")
    if not doc.xpath('//*[@id="moreBtn"]'): errs.append("moreBtn missing")
    if not doc.xpath('//*[@id="infoBackdrop"]'): errs.append("info sheet missing")
    if len(doc.xpath('//*[@id="quickChips"]/button')) != 5: errs.append("quick chips != 5")
    if len(doc.xpath('//*[@id="regionBar"]/button')) != 9: errs.append("region chips != 9")
    notes.append("첫 화면: 초기 10곳 노출(더 보기 남은 31곳) · 빠른 칩 5개 · 권역 칩 9개(서울 전체+8권역) · 안내 시트 존재")

    print(f"\n== {path.relative_to(ROOT)} ({path.stat().st_size:,} bytes) ==")
    for n in notes:
        print("  · " + n)
    if errs:
        print("  ✗ ERRORS:")
        for e in errs:
            print("    - " + e)
        return False
    print("  ✓ ALL CHECKS PASSED")
    return True


def main():
    ok = check(WEB, "web") & check(MINI, "mini")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
