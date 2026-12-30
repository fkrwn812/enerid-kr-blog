#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
에너리드 블로그 (blog.enerid.kr) — 정적 사이트 빌더.

posts/ 폴더의 Markdown 글을 읽어 다음을 생성합니다.
    index.html, about.html, contact.html, 404.html,
    category/*.html, posts/*.html, sitemap.xml, robots.txt, CNAME

실행:  python3 build.py
"""

import hashlib
import html
import json
import os
import re
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
POSTS_DIR = os.path.join(ROOT, "posts")

SITE_URL = "https://blog.enerid.kr"
SITE_NAME = "에너리드 블로그"
SITE_TAGLINE = "공장·물류센터 지붕 태양광 · RE100 실무 블로그"

# 공식 홈페이지 및 상담 채널 (허용 링크만 사용)
WWW = "https://www.enerid.kr"
ENQUIRY = "https://www.enerid.kr/%EB%AC%B8%EC%9D%98%ED%95%98%EA%B8%B0"
KAKAO = "https://pf.kakao.com/_pxhyDX"
KMONG = "https://kmong.com/gig/917360"
EMAIL = "alj@enerid.kr"

COMPANY_NAME = "주식회사 에너리드"
COMPANY_EN = "ENERiD Inc."
COMPANY_REP = "안락주"
COMPANY_ADDR = "서울특별시 강남구 언주로134길 18, 5층 - 라8호(논현동, 신승빌딩)"
EDITOR = "에너리드 편집팀"

CATEGORIES = [
    ("special-series", "기획 칼럼",
     "재생에너지 핵심 제도와 현안을 원문 법령·실무 기준으로 깊게 짚는 기획 연재."),
    ("rooftop-permit", "지붕태양광·인허가",
     "구조와 하중, 한전 계통연계, 개발행위허가 등 지붕 태양광 추진 절차와 실무 체크포인트."),
    ("ppa-re100", "PPA·RE100",
     "기업 PPA, RE100, 지붕임대와 재생에너지 전력 조달 계약의 실무."),
    ("policy-grid", "정책·제도 분석",
     "RPS 일몰과 계약시장, 분산에너지, 전기안전 기준 등 제도 변화 해설."),
    ("economics-cases", "사업성·사례",
     "사업성 계산, 비용 구조와 국내외 기업 사례."),
]
CAT_MAP = {slug: name for slug, name, _ in CATEGORIES}
CAT_DESC = {slug: desc for slug, _, desc in CATEGORIES}

WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]


def _asset_version(name):
    with open(os.path.join(ROOT, "assets", name), "rb") as fh:
        return hashlib.sha1(fh.read()).hexdigest()[:8]


CSS_VERSION = _asset_version("style.css")


# --------------------------------------------------------------------------
# Front matter and Markdown
# --------------------------------------------------------------------------

def parse_front_matter(text):
    meta, body = {}, text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            block = text[3:end].strip("\n")
            body = text[end + 4:].lstrip("\n")
            key = None
            for line in block.splitlines():
                if not line.strip():
                    continue
                if line.startswith("  ") and line.strip().startswith("- ") and key:
                    if not isinstance(meta.get(key), list):
                        meta[key] = []
                    meta[key].append(line.strip()[2:].strip().strip('"'))
                elif ":" in line:
                    key, value = line.split(":", 1)
                    key = key.strip()
                    value = value.strip().strip('"')
                    meta[key] = value
    return meta, body


def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)",
               lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


def markdown(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # ::: note Title ... :::  /  ::: series Title ... :::
        if stripped.startswith("::: note") or stripped.startswith("::: series"):
            kind = "note" if stripped.startswith("::: note") else "series"
            label = stripped[len("::: " + kind):].strip()
            block, i = [], i + 1
            while i < len(lines) and lines[i].strip() != ":::":
                block.append(lines[i])
                i += 1
            i += 1
            inner = markdown("\n".join(block))
            out.append('<aside class="%s"><p class="%s-label">%s</p>%s</aside>'
                       % (kind, kind, inline(label), inner))
            continue

        # table
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(
                r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            rows, i = [], i
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
                i += 1
            head, body_rows = rows[0], rows[2:]
            t = ['<div class="table-wrap"><table><thead><tr>']
            t += ["<th>%s</th>" % inline(c) for c in head]
            t.append("</tr></thead><tbody>")
            for r in body_rows:
                t.append("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
            t.append("</tbody></table></div>")
            out.append("".join(t))
            continue

        # headings
        m = re.match(r"^(#{2,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (level, inline(m.group(2)), level))
            i += 1
            continue

        # blockquote
        if stripped.startswith("> "):
            block = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                block.append(lines[i].strip()[2:])
                i += 1
            out.append('<blockquote><p>%s</p></blockquote>' % inline(" ".join(block)))
            continue

        # unordered list
        if re.match(r"^[-*]\s+\S", stripped) and not re.match(r"^[-*]{3,}$", stripped):
            items = []
            while i < len(lines) and re.match(r"^[-*]\s+\S", lines[i].strip()) \
                    and not re.match(r"^[-*]{3,}$", lines[i].strip()):
                items.append(inline(re.sub(r"^[-*]\s+", "", lines[i].strip())))
                i += 1
            out.append("<ul>" + "".join("<li>%s</li>" % x for x in items) + "</ul>")
            continue

        # ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(inline(re.sub(r"^\d+\.\s+", "", lines[i].strip())))
                i += 1
            out.append("<ol>" + "".join("<li>%s</li>" % x for x in items) + "</ol>")
            continue

        # horizontal rule
        if stripped in ("---", "***"):
            out.append('<hr class="rule">')
            i += 1
            continue

        # paragraph
        para = [stripped]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
                r"^(#{2,4}\s|[-*]\s+\S|\d+\.\s|\||> |::: |---+$|\*\*\*+$)", lines[i].strip()):
            para.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline(" ".join(para)))

    return "\n".join(out)


# --------------------------------------------------------------------------
# Content
# --------------------------------------------------------------------------

def load_posts():
    posts = []
    for name in sorted(os.listdir(POSTS_DIR)):
        if not name.endswith(".md"):
            continue
        with open(os.path.join(POSTS_DIR, name), encoding="utf-8") as f:
            meta, body = parse_front_matter(f.read())
        plain = re.sub(r"[#*>`|\-]", "", body)
        chars = len(re.sub(r"\s", "", plain))
        post = {
            "title": meta.get("title", ""),
            "slug": meta.get("slug", name[:-3]),
            "category": meta.get("category", "rooftop-permit"),
            "date": meta.get("date", "2026-12-27"),
            "dek": meta.get("dek", ""),
            "image": meta.get("image", ""),
            "image_alt": meta.get("image_alt", meta.get("title", "")),
            "image_caption": meta.get("image_caption", ""),
            "sources": meta.get("sources", []),
            "body": markdown(body),
            "chars": chars,
        }
        post["category_name"] = CAT_MAP.get(post["category"], CAT_MAP[CATEGORIES[0][0]])
        post["series_meta"] = derive_series(meta, body, post["title"], post["slug"])
        posts.append(post)
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts


def kr_date(iso):
    dt = datetime.strptime(iso, "%Y-%m-%d")
    return "%d년 %d월 %d일 (%s)" % (dt.year, dt.month, dt.day, WEEKDAYS[dt.weekday()])


def dot_date(iso):
    dt = datetime.strptime(iso, "%Y-%m-%d")
    return "%04d.%02d.%02d" % (dt.year, dt.month, dt.day)


# --------------------------------------------------------------------------
# 기획 칼럼 시리즈
# --------------------------------------------------------------------------
# 한 연재(시리즈)의 글은 front matter의 series_* 필드로 묶는다.
#   series: "agrivoltaics-law"        시리즈 키 (앵커 id: series-<키>)
#   series_label: "시리즈 A"          시리즈 표기
#   series_order: "1"                 시리즈 안 회차 (1부터)
#   series_total: "6"                 전체 편수 (연재 중이면 실제 발행 수보다 큼)
#   series_title: "..."               시리즈 제목
#   series_short: "..."               필터 탭용 짧은 이름
#   series_dek: "..."                 시리즈 한 줄 소개
# 필드가 없으면 제목의 "[기획 칼럼 B 3/6]" 접두어와 본문의
# "::: series 기획 칼럼 시리즈 B · ... (전 6편)" 상자에서 자동으로 추출한다.

SERIES_TITLE_RE = re.compile(r"^\[\s*기획\s*칼럼\s*([A-Za-z]?)\s*(\d+)\s*/\s*(\d+)\s*\]\s*")
SERIES_BOX_RE = re.compile(r"^::: series\s+(.+?)\s*$", re.M)
SERIES_LABEL_RE = re.compile(r"시리즈\s*([A-Za-z0-9]+)")
SERIES_TOTAL_RE = re.compile(r"\(\s*전\s*(\d+)\s*편\s*\)\s*$")


def _int_or_zero(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return 0


def derive_series(meta, raw_body, title, slug):
    """글 하나의 시리즈 메타데이터. 시리즈에 속하지 않으면 None."""
    tm = SERIES_TITLE_RE.match(title)
    t_letter = tm.group(1) if tm else ""
    t_order = int(tm.group(2)) if tm else 0
    t_total = int(tm.group(3)) if tm else 0
    clean_title = title[tm.end():].strip() if tm else title

    box_label, box_title, box_total = "", "", 0
    box = SERIES_BOX_RE.search(raw_body)
    if box:
        line = box.group(1).strip()
        cm = SERIES_TOTAL_RE.search(line)
        if cm:
            box_total = int(cm.group(1))
            line = line[:cm.start()].strip()
        if "·" in line:
            label_part, box_title = [x.strip() for x in line.split("·", 1)]
        else:
            label_part = line
        lm = SERIES_LABEL_RE.search(label_part)
        if lm:
            box_label = "시리즈 " + lm.group(1).upper()

    key = meta.get("series", "").strip()
    if not (key or tm or box):
        return None

    label = meta.get("series_label", "").strip() or box_label
    if not label and t_letter:
        label = "시리즈 " + t_letter.upper()
    if not label:
        label = "기획 연재"

    if not key:
        suffix = t_letter or (SERIES_LABEL_RE.search(label).group(1) if SERIES_LABEL_RE.search(label) else "")
        if suffix:
            key = suffix.lower()
        else:
            key = re.sub(r"[^a-z0-9]+", "-", slug.lower()).strip("-")[:40] or "special"

    order = _int_or_zero(meta.get("series_order")) or t_order
    total = _int_or_zero(meta.get("series_total")) or t_total or box_total
    series_title = meta.get("series_title", "").strip() or box_title or label
    short = meta.get("series_short", "").strip()
    if not short:
        short = re.split(r"\s[—-]\s|\(", series_title)[0].strip()
        if len(short) > 18:
            cut = short[:18]
            if " " in cut:
                cut = cut.rsplit(" ", 1)[0]
            short = cut.rstrip() + "…"

    return {
        "key": key,
        "label": label,
        "order": order,
        "total": total,
        "title": series_title,
        "short": short,
        "dek": meta.get("series_dek", "").strip(),
        "clean_title": clean_title,
    }


def collect_series(posts):
    """글 목록에서 시리즈별로 묶어 정렬된 목록을 만든다."""
    groups = {}
    for p in posts:
        sm = p.get("series_meta")
        if not sm:
            continue
        g = groups.get(sm["key"])
        if g is None:
            g = {"key": sm["key"], "label": "", "title": "", "short": "", "dek": "",
                 "total": 0, "category": p["category"], "posts": []}
            groups[sm["key"]] = g
        for field in ("label", "title", "short", "dek"):
            if not g[field] and sm[field]:
                g[field] = sm[field]
        g["total"] = max(g["total"], sm["total"])
        g["posts"].append(p)

    out = []
    for g in groups.values():
        g["posts"].sort(key=lambda p: (p["series_meta"]["order"] or 999, p["date"], p["slug"]))
        g["count"] = len(g["posts"])
        g["total"] = max(g["total"], g["count"])
        dates = [p["date"] for p in g["posts"]]
        g["date_start"], g["date_end"] = min(dates), max(dates)
        if not g["dek"]:
            g["dek"] = g["posts"][0]["dek"]
        out.append(g)

    def rank(g):
        m = SERIES_LABEL_RE.search(g["label"] or "")
        if m and m.group(1).isalpha():
            return (0, m.group(1).upper(), "")
        return (1, "", g["date_start"])

    out.sort(key=rank)
    return out


def series_range(g):
    a, b = g["date_start"], g["date_end"]
    if a == b:
        return dot_date(a)
    end = dot_date(b)[5:] if a[:4] == b[:4] else dot_date(b)
    return "%s\u2013%s" % (dot_date(a), end)


def series_count_text(g):
    if g["count"] < g["total"]:
        return "전 %d편 중 %d편 발행" % (g["total"], g["count"])
    return "전 %d편" % g["total"]


# --------------------------------------------------------------------------
# Templates
# --------------------------------------------------------------------------

def nav(active, up):
    items = ['<a href="%sindex.html"%s>홈</a>'
             % (up, ' class="on" aria-current="page"' if active == "home" else "")]
    for slug, name, _ in CATEGORIES:
        cls = ' class="on" aria-current="page"' if active == slug else ""
        items.append('<a href="%scategory/%s.html"%s>%s</a>' % (up, slug, cls, name))
    items.append('<a href="%sabout.html"%s>블로그 소개</a>'
                 % (up, ' class="on" aria-current="page"' if active == "about" else ""))
    return "\n".join(items)


def consult_box(up="", heading="우리 사업장 지붕, 먼저 확인해 볼까요",
                text="지붕 상태와 전기 사용량을 알려 주시면 설치 가능 용량과 예상 절감액, "
                     "인허가·계통연계 일정을 함께 검토해 드립니다. 비용 없이 1차 검토부터 시작합니다."):
    return """
<section class="consult" aria-label="에너리드 무료 검토 및 상담">
  <p class="consult-kicker">ENERiD 무료 검토 · 상담</p>
  <h2>%(heading)s</h2>
  <p class="consult-text">%(text)s</p>
  <div class="consult-actions">
    <a class="btn btn-solid" href="%(enquiry)s" target="_blank" rel="noopener">문의하기 <span class="arw" aria-hidden="true">&#8599;</span></a>
    <a class="btn btn-line" href="%(kakao)s" target="_blank" rel="noopener">카카오톡 상담 <span class="arw" aria-hidden="true">&#8599;</span></a>
    <a class="btn btn-line" href="mailto:%(email)s">이메일 문의</a>
    <a class="btn btn-line" href="%(kmong)s" target="_blank" rel="noopener">크몽 1호 <span class="arw" aria-hidden="true">&#8599;</span></a>
  </div>
  <p class="consult-note">크몽 1호 &mdash; 공장 지붕 태양광 사업성 계산기 · 인허가 실무 체크리스트 &nbsp;|&nbsp; 이메일 %(email)s</p>
</section>
""" % {"heading": heading, "text": text, "enquiry": ENQUIRY, "kakao": KAKAO,
       "kmong": KMONG, "email": EMAIL}


def page(title, description, canonical, body, active, up, og_type="website",
         og_image="", extra_head="", page_class="", robots="index,follow"):
    image = og_image or (SITE_URL + "/assets/images/og-default.jpg")
    head = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<link rel="canonical" href="%(canonical)s">
<meta name="robots" content="%(robots)s">
<meta name="naver-site-verification" content="092a7a11fcc75ec924eee5c7808626d6c7aa4b93" />
<meta property="og:site_name" content="%(site_name)s">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:type" content="%(og_type)s">
<meta property="og:url" content="%(canonical)s">
<meta property="og:image" content="%(image)s">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="%(title)s">
<meta name="twitter:description" content="%(desc)s">
<meta name="twitter:image" content="%(image)s">
<link rel="icon" href="%(up)sassets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="%(up)sassets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="%(up)sassets/apple-touch-icon.png">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="%(up)sassets/style.css?v=%(cssv)s">
%(extra)s
</head>
<body class="%(page_class)s">
<a class="skip" href="#content">본문 바로가기</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="%(up)sindex.html" aria-label="에너리드 블로그 홈">
      <img src="%(up)sassets/enerid-wordmark-white.png" alt="ENERiD" width="963" height="184">
      <span class="brand-suffix">Blog</span>
    </a>
    <nav class="site-nav" aria-label="주요 메뉴">%(nav)s</nav>
    <div class="header-actions">
      <a class="hlink" href="%(www)s" target="_blank" rel="noopener">홈페이지 <span class="arw" aria-hidden="true">&#8599;</span></a>
      <a class="hlink hlink-cta" href="%(enquiry)s" target="_blank" rel="noopener">문의하기</a>
    </div>
  </div>
</header>
""" % {
        "title": html.escape(title, quote=False),
        "desc": html.escape(description, quote=True),
        "canonical": canonical,
        "og_type": og_type,
        "og_image": image,
        "image": html.escape(image, quote=True),
        "extra": extra_head,
        "page_class": page_class,
        "cssv": CSS_VERSION,
        "robots": robots,
        "nav": nav(active, up),
        "up": up,
        "site_name": SITE_NAME,
        "www": WWW,
        "enquiry": ENQUIRY,
    }

    foot = """
<footer class="site-footer">
  <div class="wrap">
    <div class="foot-top">
      <a class="foot-brand" href="%(up)sindex.html" aria-label="에너리드 블로그 홈">
        <img src="%(up)sassets/enerid-wordmark.png" alt="ENERiD" width="963" height="184">
        <span>Blog</span>
      </a>
      <nav class="foot-links" aria-label="바닥글 메뉴">
        <a href="%(up)sindex.html">블로그 홈</a>
        <a href="%(up)sabout.html">블로그 소개</a>
        <a href="%(up)scontact.html">상담 안내</a>
        <a href="%(www)s" target="_blank" rel="noopener">www.enerid.kr <span class="arw" aria-hidden="true">&#8599;</span></a>
      </nav>
    </div>
    <p class="foot-company">주식회사 에너리드 (ENERiD Inc.) | 대표이사 안락주 | 서울특별시 강남구 언주로134길 18, 5층 - 라8호(논현동, 신승빌딩) | 문의 <a href="mailto:%(email)s">%(email)s</a></p>
    <p class="foot-copy">&copy; 2026 ENERiD Inc. All rights reserved.</p>
  </div>
</footer>
</body>
</html>
""" % {"up": up, "www": WWW, "email": EMAIL}

    return head + body + foot


def org_graph(desc):
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": SITE_URL + "/#organization",
                "name": COMPANY_NAME,
                "alternateName": COMPANY_EN,
                "url": WWW,
                "logo": {
                    "@type": "ImageObject",
                    "url": SITE_URL + "/assets/apple-touch-icon.png",
                    "width": 180,
                    "height": 180,
                },
                "email": EMAIL,
                "founder": {"@type": "Person", "name": COMPANY_REP},
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": "언주로134길 18, 5층 - 라8호",
                    "addressLocality": "논현동, 강남구",
                    "addressRegion": "서울특별시",
                    "addressCountry": "KR",
                },
                "sameAs": [WWW],
            },
            {
                "@type": "WebSite",
                "@id": SITE_URL + "/#website",
                "url": SITE_URL + "/",
                "name": SITE_NAME,
                "description": desc,
                "inLanguage": "ko-KR",
                "publisher": {"@id": SITE_URL + "/#organization"},
            },
        ],
    }


def site_jsonld(desc):
    return ('<script type="application/ld+json">%s</script>'
            % json.dumps(org_graph(desc), ensure_ascii=False))


def card(post, up=""):
    img = ('<figure class="card-thumb"><img src="%s%s" alt="%s" loading="lazy" width="1200" height="675"></figure>'
           % (up, html.escape(post["image"]), html.escape(post["image_alt"], quote=True))) if post["image"] else ""
    return ("""<article class="card" data-cat="%(cat)s">
  <a class="card-link" href="%(up)sposts/%(slug)s.html">
    %(img)s
    <p class="kicker">%(catname)s</p>
    <h3 class="card-title">%(title)s</h3>
    <p class="card-dek">%(dek)s</p>
    <p class="card-meta"><time datetime="%(date)s">%(kdate)s</time></p>
  </a>
</article>""" % {
        "cat": post["category"], "catname": post["category_name"], "up": up,
        "slug": post["slug"], "img": img,
        "title": html.escape(post["title"], quote=False),
        "dek": html.escape(post["dek"], quote=False),
        "date": post["date"], "kdate": dot_date(post["date"]),
    })


# --------------------------------------------------------------------------
# Builders
# --------------------------------------------------------------------------

def series_episode_card(post):
    sm = post["series_meta"]
    num = "%02d" % (sm["order"] or 0) if sm["order"] else ""
    return ("""    <li class="episode">
      <a class="episode-link" href="../posts/%(slug)s.html">
        <span class="episode-num">%(num)s</span>
        <h3 class="episode-title">%(title)s</h3>
        <p class="episode-dek">%(dek)s</p>
        <time class="episode-date" datetime="%(date)s">%(ddate)s</time>
      </a>
    </li>""" % {
        "slug": post["slug"],
        "num": num,
        "title": html.escape(sm["clean_title"] or post["title"], quote=False),
        "dek": html.escape(post["dek"], quote=False),
        "date": post["date"],
        "ddate": dot_date(post["date"]),
    })


def series_summary_card(g):
    return ("""    <article class="series-card">
      <a class="series-card-link" href="#series-%(key)s" data-series-jump="%(key)s">
        <p class="series-card-top"><span class="series-card-label">%(label)s</span><span class="series-card-count">%(count)s</span></p>
        <h2 class="series-card-title">%(title)s</h2>
        <p class="series-card-dek">%(dek)s</p>
        <p class="series-card-foot"><span class="series-card-range">%(range)s</span><span class="series-card-go">에피소드 보기 <span class="arw" aria-hidden="true">&darr;</span></span></p>
      </a>
    </article>""" % {
        "key": g["key"],
        "label": html.escape(g["label"], quote=False),
        "count": series_count_text(g),
        "title": html.escape(g["title"], quote=False),
        "dek": html.escape(g["dek"], quote=False),
        "range": series_range(g),
    })


def series_block(g):
    eps = "\n".join(series_episode_card(p) for p in g["posts"])
    return ("""  <section class="series-block" id="series-%(key)s" data-series="%(key)s" aria-labelledby="series-%(key)s-title">
    <header class="series-block-head">
      <div class="series-block-title">
        <p class="series-block-label">%(label)s</p>
        <h2 id="series-%(key)s-title">%(title)s</h2>
      </div>
      <p class="series-block-meta">%(count)s<span class="sep">·</span>%(range)s</p>
    </header>
    <p class="series-block-dek">%(dek)s</p>
    <ol class="episodes">
%(eps)s
    </ol>
  </section>""" % {
        "key": g["key"],
        "label": html.escape(g["label"], quote=False),
        "title": html.escape(g["title"], quote=False),
        "count": series_count_text(g),
        "range": series_range(g),
        "dek": html.escape(g["dek"], quote=False),
        "eps": eps,
    })


def build_series_category(slug, name, desc, items, series):
    summary = "\n".join(series_summary_card(g) for g in series)
    blocks = "\n".join(series_block(g) for g in series)
    tabs = ['<button type="button" class="filter on" data-series="all" aria-pressed="true">전체 <span class="cnt">%d</span></button>'
            % sum(g["count"] for g in series)]
    for g in series:
        tabs.append('<button type="button" class="filter" data-series="%s" aria-pressed="false">%s <span class="cnt">%d</span></button>'
                    % (g["key"], html.escape(g["short"], quote=False), g["count"]))

    body = """
<main id="content" class="section-page series-page">
<div class="wrap">
  <header class="sec-head series-head">
    <p class="eyebrow">카테고리</p>
    <div class="series-head-row">
      <h1>%(name)s</h1>
      <p class="series-head-count">연재 %(ns)d개<span class="sep">·</span>글 %(np)d편</p>
    </div>
    <p class="sec-dek">%(desc)s</p>
  </header>

  <section class="series-summary" aria-label="연재 시리즈 요약">
%(summary)s
  </section>

  <nav class="series-tabs" aria-label="시리즈 선택">%(tabs)s</nav>

  <div class="series-list" id="series-list">
%(blocks)s
  </div>

  <div class="sec-cta">
%(consult)s
  </div>
</div>
</main>
<script>
(function () {
  var tabs = document.querySelectorAll('.series-tabs .filter');
  var blocks = document.querySelectorAll('.series-block');
  var jumps = document.querySelectorAll('[data-series-jump]');
  var tabsBar = document.querySelector('.series-tabs');
  var header = document.querySelector('.site-header');

  function goTo(el) {
    if (!el) return;
    var stickyTabs = tabsBar && window.getComputedStyle(tabsBar).position === 'sticky';
    var off = (header ? header.offsetHeight : 0) + (stickyTabs && tabsBar ? tabsBar.offsetHeight : 0) + 18;
    var y = el.getBoundingClientRect().top + window.pageYOffset - off;
    window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
  }

  function apply(key, scroll) {
    var valid = key === 'all';
    blocks.forEach(function (b) {
      if (b.getAttribute('data-series') === key) valid = true;
    });
    if (!valid) key = 'all';
    blocks.forEach(function (b) {
      b.hidden = !(key === 'all' || b.getAttribute('data-series') === key);
    });
    tabs.forEach(function (t) {
      var on = t.getAttribute('data-series') === key;
      t.classList.toggle('on', on);
      t.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    if (history.replaceState) {
      history.replaceState(null, '', key === 'all' ? location.pathname + location.search : '#series-' + key);
    }
    if (scroll) {
      goTo(key === 'all' ? blocks[0] : document.getElementById('series-' + key));
    }
  }

  tabs.forEach(function (t) {
    t.addEventListener('click', function () { apply(t.getAttribute('data-series'), true); });
  });
  jumps.forEach(function (j) {
    j.addEventListener('click', function (e) {
      e.preventDefault();
      apply(j.getAttribute('data-series-jump'), true);
    });
  });

  var hash = location.hash ? location.hash.slice(1) : '';
  if (hash.indexOf('series-') === 0 && document.getElementById(hash)) {
    apply(hash.slice(7), false);
    window.addEventListener('load', function () {
      window.setTimeout(function () { goTo(document.getElementById(hash)); }, 80);
    });
  }
})();
</script>
""" % {
        "name": name,
        "ns": len(series),
        "np": len(items),
        "desc": desc,
        "summary": summary,
        "tabs": "".join(tabs),
        "blocks": blocks,
        "consult": consult_box(),
    }

    return page("%s | %s" % (name, SITE_NAME), desc,
                "%s/category/%s.html" % (SITE_URL, slug), body, slug, "../",
                page_class="category-page series-page")


def build_home_series_strip(series):
    if not series:
        return ""
    recent = sorted(series, key=lambda g: (g["date_end"], g["date_start"]), reverse=True)[:2]
    cards = []
    for g in recent:
        cards.append("""    <a class="home-series-card" href="category/%(cat)s.html#series-%(key)s">
      <p class="home-series-label">%(label)s<span class="sep">·</span>%(count)s</p>
      <h3>%(title)s</h3>
      <p class="home-series-dek">%(dek)s</p>
      <p class="home-series-foot"><span>%(range)s</span><span class="home-series-go">연재 보기 <span class="arw" aria-hidden="true">&rarr;</span></span></p>
    </a>""" % {
            "cat": g["category"], "key": g["key"],
            "label": html.escape(g["label"], quote=False),
            "count": series_count_text(g),
            "title": html.escape(g["title"], quote=False),
            "dek": html.escape(g["dek"], quote=False),
            "range": series_range(g),
        })
    return """
<section class="home-series" aria-label="연재 중인 기획 칼럼">
  <div class="wrap">
    <div class="home-series-head">
      <h2>연재 중인 기획 칼럼</h2>
      <a class="home-series-all" href="category/%(cat)s.html">기획 칼럼 전체 보기 <span class="arw" aria-hidden="true">&rarr;</span></a>
    </div>
    <div class="home-series-grid">
%(cards)s
    </div>
  </div>
</section>
""" % {"cards": "\n".join(cards), "cat": recent[0]["category"]}


def build_index(posts, series=None):
    if not posts:
        raise SystemExit("posts/ 에 글이 없습니다.")
    lead = posts[0]
    rest = posts[1:]
    series_strip = build_home_series_strip(series or [])

    lead_img = ""
    if lead["image"]:
        lead_img = ('<figure class="lead-figure"><a href="posts/%s.html"><img src="%s" alt="%s" width="1200" height="675"></a></figure>'
                    % (lead["slug"], html.escape(lead["image"]),
                       html.escape(lead["image_alt"], quote=True)))

    filters = ['<button type="button" class="filter on" data-filter="all" aria-pressed="true">전체 <span class="cnt">%d</span></button>' % len(rest)]
    for slug, name, _ in CATEGORIES:
        n = len([p for p in rest if p["category"] == slug])
        filters.append('<button type="button" class="filter" data-filter="%s" aria-pressed="false">%s <span class="cnt">%d</span></button>'
                       % (slug, name, n))

    cards = "\n".join(card(p) for p in rest)

    body = """
<main id="content">
<section class="home-intro">
  <div class="wrap">
    <p class="eyebrow">ENERiD Blog &nbsp;·&nbsp; 국내 B2B 실무 칼럼</p>
    <h1>공장·물류센터 지붕 태양광,<br>실무에 필요한 것만 정리합니다</h1>
    <p class="lede">주식회사 에너리드(ENERiD Inc.)가 국내 기업 담당자를 위해 쓰는 지붕 태양광·RE100 실무 블로그입니다. 구조와 인허가, 한전 계통연계, 지붕임대와 PPA, 2027년 제도 전환까지 &mdash; 검토 순서대로 정리합니다.</p>
  </div>
</section>

<section class="lead" aria-label="최신 글">
  <div class="wrap lead-grid">
    <div class="lead-body">
      <p class="kicker"><a href="category/%(cat)s.html">%(catname)s</a></p>
      <h2 class="lead-title"><a href="posts/%(slug)s.html">%(title)s</a></h2>
      <p class="lead-dek">%(dek)s</p>
      <p class="byline"><time datetime="%(date)s">%(kdate)s</time></p>
      <p class="lead-more"><a class="btn btn-solid" href="posts/%(slug)s.html">글 읽기 <span class="arw" aria-hidden="true">&rarr;</span></a></p>
    </div>
    %(lead_img)s
  </div>
</section>

%(series_strip)s
<section class="listing" aria-label="전체 글">
  <div class="wrap">
    <div class="listing-head">
      <h2>전체 글</h2>
      <div class="filters" role="group" aria-label="카테고리 필터">%(filters)s</div>
    </div>
    <div class="cards" id="post-grid">
%(cards)s
    </div>
    <p class="empty" id="filter-empty" hidden>이 카테고리의 글은 아직 없습니다.</p>
  </div>
</section>

<section class="band">
  <div class="wrap">
%(consult)s
  </div>
</section>
</main>
<script>
(function () {
  var buttons = document.querySelectorAll('.filter');
  var cards = document.querySelectorAll('#post-grid .card');
  var empty = document.getElementById('filter-empty');
  buttons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var f = btn.getAttribute('data-filter');
      buttons.forEach(function (b) {
        var on = b === btn;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      var shown = 0;
      cards.forEach(function (c) {
        var show = (f === 'all' || c.getAttribute('data-cat') === f);
        c.hidden = !show;
        if (show) shown++;
      });
      empty.hidden = shown > 0;
    });
  });
})();
</script>
""" % {
        "cat": lead["category"], "catname": lead["category_name"],
        "slug": lead["slug"],
        "title": html.escape(lead["title"], quote=False),
        "dek": html.escape(lead["dek"], quote=False),
        "date": lead["date"],
        "kdate": kr_date(lead["date"]),
        "lead_img": lead_img,
        "filters": "".join(filters),
        "series_strip": series_strip,
        "cards": cards,
        "consult": consult_box(),
    }

    desc = ("주식회사 에너리드(ENERiD Inc.)의 국내 B2B 공식 블로그. 공장·물류센터 지붕 태양광의 "
            "구조·인허가·계통연계, PPA·RE100, 정책 제도, 사업성을 실무 순서대로 정리합니다.")
    extra = site_jsonld(desc) + '\n<script type="application/ld+json">%s</script>' % json.dumps({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": SITE_NAME,
        "url": SITE_URL + "/",
        "inLanguage": "ko-KR",
        "isPartOf": {"@id": SITE_URL + "/#website"},
        "mainEntity": {
            "@type": "ItemList",
            "itemListElement": [
                {"@type": "ListItem", "position": idx + 1,
                 "url": "%s/posts/%s.html" % (SITE_URL, p["slug"]),
                 "name": p["title"]}
                for idx, p in enumerate(posts)
            ],
        },
    }, ensure_ascii=False)
    return page("에너리드 블로그 — 공장·물류센터 지붕 태양광·RE100 실무",
                desc, SITE_URL + "/", body, "home", "", "website",
                og_image=SITE_URL + "/" + (lead["image"] or "assets/images/og-default.jpg"),
                extra_head=extra, page_class="home-page")


def build_article(post, posts):
    sources = ""
    if post["sources"]:
        items = []
        for s in post["sources"]:
            parts = [x.strip() for x in s.split("|")]
            label = parts[0]
            url = parts[1] if len(parts) > 1 else ""
            if url:
                items.append('<li><a href="%s" target="_blank" rel="noopener noreferrer">%s</a></li>'
                             % (html.escape(url, quote=True), inline(label)))
            else:
                items.append('<li>%s</li>' % inline(label))
        sources = ('<section class="sources"><h2>참고 자료</h2><ul>%s</ul></section>'
                   % "".join(items))

    related = [p for p in posts if p["category"] == post["category"]
               and p["slug"] != post["slug"]][:3]
    if len(related) < 2:
        extra_posts = [p for p in posts if p["slug"] != post["slug"] and p not in related]
        related += extra_posts[:3 - len(related)]
    rel = "".join(
        '<li><a href="%s.html"><span class="rel-cat">%s</span>%s</a><time datetime="%s">%s</time></li>'
        % (p["slug"], p["category_name"], html.escape(p["title"], quote=False),
           p["date"], p["date"].replace("-", "."))
        for p in related)
    related_html = ('<section class="related"><h2>이어서 읽기</h2><ul>%s</ul></section>' % rel) if rel else ""

    art_img = ""
    if post["image"]:
        cap = '<figcaption>%s</figcaption>' % inline(post["image_caption"]) if post["image_caption"] else ""
        art_img = ('<figure class="art-hero"><img src="../%s" alt="%s" width="1200" height="675">%s</figure>'
                   % (html.escape(post["image"]), html.escape(post["image_alt"], quote=True), cap))

    body = """
<main id="content" class="article-page">
<article class="wrap narrow">
  <nav class="breadcrumb" aria-label="위치">
    <a href="../index.html">홈</a><span class="sep">/</span><a href="../category/%(cat)s.html">%(catname)s</a>
  </nav>
  <header class="art-head">
    <p class="kicker"><a href="../category/%(cat)s.html">%(catname)s</a></p>
    <h1>%(title)s</h1>
    <p class="art-dek">%(dek)s</p>
    <p class="byline">%(editor)s<span class="sep">·</span><time datetime="%(date)s">%(kdate)s</time></p>
  </header>
  %(art_img)s
  <div class="art-body">
%(body)s
  </div>
  %(sources)s
  <div class="art-cta">
%(consult)s
  </div>
  %(related)s
</article>
</main>
""" % {
        "cat": post["category"], "catname": post["category_name"],
        "title": html.escape(post["title"], quote=False),
        "dek": html.escape(post["dek"], quote=False),
        "editor": EDITOR,
        "date": post["date"], "kdate": kr_date(post["date"]),
        "art_img": art_img, "body": post["body"],
        "sources": sources, "related": related_html,
        "consult": consult_box(),
    }

    ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": post["title"],
        "description": post["dek"],
        "datePublished": post["date"],
        "dateModified": post["date"],
        "inLanguage": "ko-KR",
        "articleSection": post["category_name"],
        "image": SITE_URL + "/" + post["image"] if post["image"] else "",
        "author": {"@type": "Organization", "name": EDITOR, "url": SITE_URL + "/about.html"},
        "publisher": {
            "@type": "Organization",
            "name": COMPANY_NAME,
            "alternateName": COMPANY_EN,
            "url": WWW,
            "logo": {"@type": "ImageObject", "url": SITE_URL + "/assets/apple-touch-icon.png"},
        },
        "mainEntityOfPage": {"@type": "WebPage", "@id": "%s/posts/%s.html" % (SITE_URL, post["slug"])},
    }
    extra = ('<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False))
    return page("%s | %s" % (post["title"], SITE_NAME), post["dek"],
                "%s/posts/%s.html" % (SITE_URL, post["slug"]),
                body, post["category"], "../", "article",
                og_image=SITE_URL + "/" + post["image"] if post["image"] else "",
                extra_head=extra, page_class="article")


def build_category(slug, name, desc, posts):
    items = [p for p in posts if p["category"] == slug]
    series = collect_series(items)
    if series:
        return build_series_category(slug, name, desc, items, series)
    if items:
        rows = "".join(
            """<li class="row">
  <a class="row-link" href="../posts/%(slug)s.html">
    %(thumb)s
    <div class="row-body">
      <p class="row-meta"><time datetime="%(date)s">%(kdate)s</time></p>
      <h2>%(title)s</h2>
      <p class="row-dek">%(dek)s</p>
    </div>
  </a>
</li>""" % {
                "slug": p["slug"],
                "thumb": ('<figure class="row-thumb"><img src="../%s" alt="%s" loading="lazy" width="1200" height="675"></figure>'
                          % (html.escape(p["image"]), html.escape(p["image_alt"], quote=True))) if p["image"] else "",
                "date": p["date"], "kdate": kr_date(p["date"]),
                "title": html.escape(p["title"], quote=False),
                "dek": html.escape(p["dek"], quote=False),
            }
            for p in items)
        listing = '<ul class="rows">%s</ul>' % rows
    else:
        listing = '<p class="empty">이 카테고리의 첫 글을 준비하고 있습니다.</p>'

    body = """
<main id="content" class="section-page">
<div class="wrap narrow">
  <header class="sec-head">
    <p class="eyebrow">카테고리</p>
    <h1>%s</h1>
    <p class="sec-dek">%s</p>
    <p class="sec-count">글 %d편</p>
  </header>
  %s
  <div class="sec-cta">
%s
  </div>
</div>
</main>
""" % (name, desc, len(items), listing, consult_box())

    return page("%s | %s" % (name, SITE_NAME), desc,
                "%s/category/%s.html" % (SITE_URL, slug), body, slug, "../",
                page_class="category-page")


def build_simple(slug_title, kicker, title, description, inner, active=""):
    body = """
<main id="content" class="static-page">
<div class="wrap narrow">
  <header class="sec-head">
    <p class="eyebrow">%s</p>
    <h1>%s</h1>
  </header>
  <div class="prose">
%s
  </div>
</div>
</main>
""" % (kicker, title, inner)
    extra = site_jsonld(description)
    return page("%s | %s" % (title.replace("&amp;", "&"), SITE_NAME), description,
                "%s/%s.html" % (SITE_URL, slug_title), body, active, "",
                extra_head=extra, page_class="static")


ABOUT = """
<p class="standfirst">에너리드 블로그는 주식회사 에너리드(ENERiD Inc.)가 국내 공장·물류센터·기업 담당자를 위해 운영하는 B2B 실무 블로그입니다.</p>

<h2>무엇을 쓰나</h2>
<p>공장과 물류센터 지붕에 태양광을 올리기 전에 실제로 부딪히는 질문을 정리합니다. 지붕 구조와 하중, 한전 계통연계 여유용량, 개발행위허가와 건축·전기 인허가, 자가소비와 지붕임대·PPA 가운데 어떤 모델이 맞는지, 그리고 2027년 RPS 일몰과 계약시장 전환이 사업 수익에 어떤 변화를 만드는지를 다룹니다.</p>
<p>읽는 사람은 기업의 설비·총무·에너지 담당자, 공장장, 물류센터 관리자입니다. 회의 전에 5분이면 읽고, 우리 사업장에 무엇을 물어야 할지 알 수 있도록 쓰는 것을 목표로 합니다.</p>

<h2>어떻게 쓰나</h2>
<p>법령과 정부 보도자료, 한전 안내, 공개된 기사와 공시를 확인해 인용하고, 출처를 글 아래에 밝힙니다. 제도가 입법예고·고시(안) 단계이거나 지자체·한전 지사별 운용이 갈리는 사안은 그 점을 본문에 적습니다. 확인되지 않은 수치나 단정은 쓰지 않으며, 사실과 실무 의견(해석)은 구분해 표현합니다. 잘못된 내용은 발견되는 대로 고칩니다.</p>
<p>이 블로그에는 광고를 싣지 않습니다. 기사 대가를 받고 쓰지 않으며, 특정 모듈·인버터 제조사나 시공사의 홍보 글이 아닙니다.</p>

<h2>전문성과 수행실적</h2>
<p>주식회사 에너리드는 공장·물류센터 지붕과 유휴부지에서 시작해 전국 단위 태양광 개발과 RE100 이행까지 잇는 태양광·재생에너지 전문 기업입니다. 사업 타당성 검토부터 인허가, 시공, 운영, 전력 판매까지 한 흐름으로 책임집니다.</p>
<p>2025&ndash;2026년, 공공 유휴부지와 공장 지붕, 지붕임대까지 23건의 태양광 사업을 수행했습니다.</p>
<ul>
  <li><strong>공공 유휴부지 15개소 · 10MW</strong> &mdash; 입지·경제성 검토 및 사업성 분석</li>
  <li><strong>국내 차업계 1차 벤더 10개사 · 10MW</strong> &mdash; 지붕 태양광 입지·경제성 검토</li>
  <li><strong>유리·소재 공장 지붕임대 20MW</strong> &mdash; 사업제안·입찰공고문 자문</li>
  <li><strong>공장 지붕 자가소비 495kW</strong> &mdash; 설계·견적·공정표 수립</li>
</ul>
<p class="small">수요기관·고객사·지번은 비밀유지협약(NDA)에 따라 비공개로 표기합니다.</p>

<h2>회사 정보</h2>
<dl class="facts">
  <div><dt>상호</dt><dd>주식회사 에너리드 (ENERiD Inc.)</dd></div>
  <div><dt>대표이사</dt><dd>안락주</dd></div>
  <div><dt>주소</dt><dd>서울특별시 강남구 언주로134길 18, 5층 - 라8호(논현동, 신승빌딩)</dd></div>
  <div><dt>문의</dt><dd><a href="mailto:alj@enerid.kr">alj@enerid.kr</a></dd></div>
  <div><dt>홈페이지</dt><dd><a href="https://www.enerid.kr" target="_blank" rel="noopener">www.enerid.kr <span class="arw" aria-hidden="true">&#8599;</span></a></dd></div>
</dl>
<p><a class="btn btn-solid" href="contact.html">상담 안내 보기</a> &nbsp; <a class="btn btn-line" href="https://www.enerid.kr" target="_blank" rel="noopener">공식 홈페이지 <span class="arw" aria-hidden="true">&#8599;</span></a></p>
"""

CONTACT = """
<p class="standfirst">공장·물류센터 지붕 태양광이 가능한지, 어떤 사업 모델이 유리한지 가장 먼저 무료로 검토해 드립니다. 아래 네 가지 경로 중 편한 곳으로 연락 주세요.</p>

<div class="channels">
  <section class="channel">
    <p class="channel-num">01</p>
    <h2>공식 홈페이지 문의하기</h2>
    <p>홈페이지의 문의하기 페이지에서 사업장 위치와 규모를 남겨 주시면 담당자가 직접 회신드립니다. 사업 문의 접수는 이 창구가 가장 빠릅니다.</p>
    <p><a class="btn btn-solid" href="https://www.enerid.kr/%EB%AC%B8%EC%9D%98%ED%95%98%EA%B8%B0" target="_blank" rel="noopener">문의하기 <span class="arw" aria-hidden="true">&#8599;</span></a></p>
  </section>
  <section class="channel">
    <p class="channel-num">02</p>
    <h2>카카오톡 채널 상담</h2>
    <p>짧은 질문이나 자료 사진을 바로 주고받기 편한 곳입니다. 카카오톡 채널 &lsquo;에너리드&rsquo;에서 1:1 상담을 시작할 수 있습니다.</p>
    <p><a class="btn btn-line" href="https://pf.kakao.com/_pxhyDX" target="_blank" rel="noopener">카카오톡 상담 <span class="arw" aria-hidden="true">&#8599;</span></a></p>
  </section>
  <section class="channel">
    <p class="channel-num">03</p>
    <h2>이메일 문의</h2>
    <p>사업장 개요, 최근 1년 전기요금 내역, 지붕 사진 등을 정리해 보내 주시면 검토에 바로 들어갈 수 있습니다.</p>
    <p><a class="btn btn-line" href="mailto:alj@enerid.kr">alj@enerid.kr</a></p>
  </section>
  <section class="channel">
    <p class="channel-num">04</p>
    <h2>크몽 1호</h2>
    <p>&lsquo;공장 지붕 태양광 사업성 계산기 + 인허가 실무 체크리스트&rsquo;를 크몽에서 판매하고 있습니다. 먼저 숫자로 가늠해 보고 싶은 분께 맞습니다.</p>
    <p><a class="btn btn-line" href="https://kmong.com/gig/917360" target="_blank" rel="noopener">크몽에서 보기 <span class="arw" aria-hidden="true">&#8599;</span></a></p>
  </section>
</div>

<h2>무료 검토에서 확인하는 것</h2>
<ul>
  <li>지붕 면적·구조 상태와 설치 가능 용량</li>
  <li>한전 계통연계 여유용량과 접속 가능성</li>
  <li>개발행위허가 등 인허가 대상 여부와 절차</li>
  <li>자가소비·지붕임대·PPA 가운데 검토할 사업 모델과 예상 수익</li>
  <li>2027년 계약시장 전환에 따른 일정과 일몰·전환입찰 조건</li>
</ul>
<p class="small">자세한 상담 및 회사 소개는 <a href="about.html">블로그 소개</a>와 공식 홈페이지 <a href="https://www.enerid.kr" target="_blank" rel="noopener">www.enerid.kr</a>에서 확인하실 수 있습니다.</p>

<h2>회사 정보</h2>
<p>주식회사 에너리드 (ENERiD Inc.) | 대표이사 안락주<br>서울특별시 강남구 언주로134길 18, 5층 - 라8호(논현동, 신승빌딩)<br>문의 <a href="mailto:alj@enerid.kr">alj@enerid.kr</a></p>
"""

NOT_FOUND = """
<p class="standfirst">찾으시는 페이지가 없습니다. 주소가 바뀌었거나 잘못 입력되었을 수 있습니다.</p>
<p><a class="btn btn-solid" href="index.html">블로그 홈으로</a></p>
"""


def build_404():
    body = """
<main id="content" class="static-page">
<div class="wrap narrow">
  <header class="sec-head">
    <p class="eyebrow">404</p>
    <h1>페이지를 찾을 수 없습니다</h1>
  </header>
  <div class="prose">%s</div>
</div>
</main>
""" % NOT_FOUND
    return page("페이지를 찾을 수 없습니다 | %s" % SITE_NAME,
                "요청하신 페이지가 blog.enerid.kr에 없습니다.",
                SITE_URL + "/404.html", body, "", "", robots="noindex,follow",
                page_class="static")


def build_sitemap(posts):
    entries = [
        (SITE_URL + "/", "2026-12-27"),
        (SITE_URL + "/about.html", "2026-12-27"),
        (SITE_URL + "/contact.html", "2026-12-27"),
    ]
    for slug, _, _ in CATEGORIES:
        dates = [p["date"] for p in posts if p["category"] == slug] or ["2026-12-27"]
        entries.append(("%s/category/%s.html" % (SITE_URL, slug), max(dates)))
    for p in posts:
        entries.append(("%s/posts/%s.html" % (SITE_URL, p["slug"]), p["date"]))
    items = "".join(
        "  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n" % (u, d)
        for u, d in entries)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + items + "</urlset>\n")


def main():
    posts = load_posts()
    series = collect_series(posts)

    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_index(posts, series))

    os.makedirs(os.path.join(ROOT, "posts"), exist_ok=True)
    for p in posts:
        with open(os.path.join(ROOT, "posts", p["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write(build_article(p, posts))

    os.makedirs(os.path.join(ROOT, "category"), exist_ok=True)
    for slug, name, desc in CATEGORIES:
        with open(os.path.join(ROOT, "category", slug + ".html"), "w", encoding="utf-8") as f:
            f.write(build_category(slug, name, desc, posts))

    pages = {
        "about": ("about", "블로그 소개", "에너리드 블로그 소개",
                  "에너리드 블로그의 운영 방향, 전문성, 수행실적과 회사 정보.",
                  ABOUT, "about"),
        "contact": ("contact", "상담 안내", "무료 진단 · 상담 문의",
                    "공장·물류센터 지붕 태양광 무료 검토와 상담 경로: 공식 홈페이지 문의하기, 카카오톡 채널, 이메일, 크몽 1호.",
                    CONTACT, ""),
    }
    for slug, (slug_title, kicker, title, desc, inner, active) in pages.items():
        with open(os.path.join(ROOT, slug + ".html"), "w", encoding="utf-8") as f:
            f.write(build_simple(slug_title, kicker, title, desc, inner, active))

    with open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8") as f:
        f.write(build_404())

    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(build_sitemap(posts))

    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE_URL)

    with open(os.path.join(ROOT, "CNAME"), "w", encoding="utf-8") as f:
        f.write("blog.enerid.kr\n")

    print("Built %d articles, %d category pages." % (len(posts), len(CATEGORIES)))


if __name__ == "__main__":
    main()
