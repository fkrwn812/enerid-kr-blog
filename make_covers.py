#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
에너리드 블로그 대표 이미지(썸네일) 생성기.

posts/*.md 의 front matter(image: assets/images/covers/<slug>.png)를 읽어
1200x675 에디토리얼 커버 PNG를 만듭니다.
카테고리별 라인 일러스트(네이비 #121D38 + 골드 #F4B546)와 제목을 조판합니다.

실행:  python3 make_covers.py [--force]
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
POSTS_DIR = os.path.join(ROOT, "posts")

NAVY = (18, 29, 56)
GOLD = (244, 181, 70)
BG = (248, 249, 251)
MUTE = (107, 114, 128)
FAINT = (154, 161, 172)
LINE = (221, 226, 234)
WHITE = (255, 255, 255)

FONT_BOLD = "/workspace/work_site/fonts/NotoSansKR-Bold.otf"
FONT_MED = "/workspace/work_site/fonts/NotoSansKR-Medium.otf"
FONT_REG = "/workspace/build/enerid_bizplan/fonts/NotoSansKR-Regular.ttf"
if not os.path.exists(FONT_REG):
    FONT_REG = FONT_MED

CAT_NAME = {
    "rooftop-permit": "지붕태양광·인허가",
    "ppa-re100": "PPA·RE100",
    "policy-grid": "정책·제도 분석",
    "economics-cases": "사업성·사례",
    "special-series": "기획 칼럼",
}

S = 2  # supersample scale
W, H = 1200, 675


def fnt(path, size):
    return ImageFont.truetype(path, int(size * S))


def parse_meta(path):
    meta = {}
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].strip("\n").splitlines():
                if ":" in line and not line.startswith(" "):
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"')
    return meta


def wrap(draw, text, font, max_w):
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            # 긴 토큰은 글자 단위로 나눈다
            if draw.textlength(w, font=font) <= max_w:
                cur = w
            else:
                chunk = ""
                for ch in w:
                    if draw.textlength(chunk + ch, font=font) <= max_w:
                        chunk += ch
                    else:
                        lines.append(chunk)
                        chunk = ch
                cur = chunk
    if cur:
        lines.append(cur)
    return lines


def line(d, a, b, color=NAVY, w=5):
    d.line([(a[0] * S, a[1] * S), (b[0] * S, b[1] * S)], fill=color, width=int(w * S))


def rect(d, box, color=NAVY, w=5, fill=None):
    x0, y0, x1, y1 = box
    d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], outline=color,
                width=int(w * S), fill=fill)


def circle(d, cx, cy, r, color=NAVY, w=5, fill=None):
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
              outline=color, width=int(w * S), fill=fill)


def poly(d, pts, color=NAVY, w=5, fill=None):
    d.polygon([(x * S, y * S) for x, y in pts], outline=color, fill=fill)
    if fill is None and w:
        # polygon() outline는 1px이므로 선을 따로 그린다
        for i in range(len(pts)):
            line(d, pts[i], pts[(i + 1) % len(pts)], color, w)


# ---------------------------------------------------------------- motifs

def motif_rooftop(d):
    line(d, (800, 520), (1135, 520), NAVY, 4)
    # 톱니형 공장 지붕
    x0, base, top, tooth = 812, 520, 372, 62
    pts = [(x0, base), (x0, top)]
    for i in range(3):
        x = x0 + i * tooth
        pts.append((x, top))
        pts.append((x + 40, top - 54))
        pts.append((x + tooth, top))
    pts.append((x0 + 3 * tooth, base))
    for i in range(len(pts) - 1):
        line(d, pts[i], pts[i + 1], NAVY, 5)
    line(d, (x0, base), (x0 + 3 * tooth, base), NAVY, 5)
    # 창문
    for i in range(3):
        rect(d, (836 + i * 52, 420, 868 + i * 52, 452), NAVY, 3)
    # 경사진 패널 + 격자
    p = [(1038, 430), (1116, 398), (1116, 482), (1038, 514)]
    poly(d, p, NAVY, 5)
    for t in (0.25, 0.5, 0.75):
        line(d, (1038 + 78 * t, 430 - 32 * t), (1038 + 78 * t, 514 - 32 * t), NAVY, 3)
        line(d, (1038, 430 + 84 * t), (1116, 398 + 84 * t), NAVY, 3)
    # 해
    circle(d, 1072, 176, 30, GOLD, 5)
    for ang in range(0, 360, 45):
        import math
        r1, r2 = 40, 52
        line(d, (1072 + r1 * math.cos(math.radians(ang)), 176 + r1 * math.sin(math.radians(ang))),
             (1072 + r2 * math.cos(math.radians(ang)), 176 + r2 * math.sin(math.radians(ang))), GOLD, 4)


def motif_ppa(d):
    line(d, (800, 520), (1135, 520), NAVY, 4)
    # 왼쪽 건물(설비 보유 사업자)
    rect(d, (814, 356, 916, 520), NAVY, 5)
    for r in range(3):
        for c in range(3):
            rect(d, (832 + c * 26, 382 + r * 26, 848 + c * 26, 398 + r * 26), NAVY, 2)
    # 오른쪽 건물(전력을 쓰는 기업)
    rect(d, (1012, 396, 1116, 520), NAVY, 5)
    for c in range(2):
        for r in range(2):
            rect(d, (1034 + c * 36, 422 + r * 36, 1058 + c * 36, 446 + r * 36), NAVY, 2)
    # 지붕 위 태양광
    p = [(828, 356), (872, 326), (916, 356)]
    poly(d, p, GOLD, 5)
    # 교환 화살표
    line(d, (930, 312), (1000, 312), NAVY, 5)
    line(d, (1000, 312), (984, 298), NAVY, 5)
    line(d, (1000, 312), (984, 326), NAVY, 5)
    line(d, (1000, 344), (930, 344), NAVY, 5)
    line(d, (930, 344), (946, 330), NAVY, 5)
    line(d, (930, 344), (946, 358), NAVY, 5)
    circle(d, 965, 328, 0, GOLD, 0, fill=None)
    # 골드 점
    circle(d, 965, 328, 5, GOLD, 0)


def motif_grid(d):
    line(d, (800, 520), (1135, 520), NAVY, 4)
    # 송전 철탑
    top = (965, 158)
    bl, br = (892, 520), (1038, 520)
    line(d, top, bl, NAVY, 5)
    line(d, top, br, NAVY, 5)
    bars = [236, 306, 378, 450]
    halfw = [34, 52, 70, 88]
    for y, hw in zip(bars, halfw):
        line(d, (965 - hw, y), (965 + hw, y), NAVY, 5)
        # 외곽 두께 보정(사다리)
    for i in range(len(bars) - 1):
        y1, y2 = bars[i], bars[i + 1]
        h1, h2 = halfw[i], halfw[i + 1]
        line(d, (965 - h1, y1), (965 + h2, y2), NAVY, 3)
        line(d, (965 + h1, y1), (965 - h2, y2), NAVY, 3)
    # 아래쪽 삼각 보강
    line(d, (965 - 88, 450), (965, 520), NAVY, 3)
    line(d, (965 + 88, 450), (965, 520), NAVY, 3)
    # 애자(절연체) 골드 점
    for y, hw in zip(bars[:3], halfw[:3]):
        circle(d, 965 - hw, y + 12, 5, GOLD, 0)
        circle(d, 965 + hw, y + 12, 5, GOLD, 0)
    circle(d, 965, 158, 11, GOLD, 4)
    # 멀리 작은 철탑
    line(d, (1082, 330), (1058, 520), NAVY, 3)
    line(d, (1082, 330), (1106, 520), NAVY, 3)
    line(d, (1058, 392), (1106, 392), NAVY, 3)
    line(d, (1050, 446), (1114, 446), NAVY, 3)


def motif_economics(d):
    # 축
    line(d, (830, 520), (1132, 520), NAVY, 5)
    line(d, (830, 520), (830, 168), NAVY, 5)
    # 막대
    heights = [86, 148, 212, 268]
    xs = [862, 928, 994, 1060]
    for i, (x, h) in enumerate(zip(xs, heights)):
        if i == 3:
            rect(d, (x, 520 - h, x + 46, 520), NAVY, 4, fill=NAVY)
        else:
            rect(d, (x, 520 - h, x + 46, 520), NAVY, 4)
    # 상승 추세선
    pts = [(885, 520 - 86 - 28), (951, 520 - 148 - 28), (1017, 520 - 212 - 28), (1083, 520 - 268 - 28)]
    for i in range(len(pts) - 1):
        line(d, pts[i], pts[i + 1], GOLD, 5)
    circle(d, pts[-1][0], pts[-1][1], 9, GOLD, 0)


def motif_series(d):
    # 지상에 세운 영농형 태양광 패널 아래 작물이 자라는 단면
    import math
    line(d, (800, 520), (1135, 520), NAVY, 4)
    # 해
    circle(d, 1082, 170, 26, GOLD, 5)
    for ang in range(0, 360, 45):
        r1, r2 = 36, 48
        line(d, (1082 + r1 * math.cos(math.radians(ang)), 170 + r1 * math.sin(math.radians(ang))),
             (1082 + r2 * math.cos(math.radians(ang)), 170 + r2 * math.sin(math.radians(ang))), GOLD, 4)
    # 패널 어레이
    x0, x1, yt, yb = 826, 1078, 300, 372
    rect(d, (x0, yt, x1, yb), NAVY, 5)
    for k in (1, 2, 3):
        x = x0 + (x1 - x0) * k / 4.0
        line(d, (x, yt), (x, yb), NAVY, 3)
    line(d, (x0, (yt + yb) / 2.0), (x1, (yt + yb) / 2.0), NAVY, 3)
    # 기둥
    for x in (862, 952, 1042):
        line(d, (x, yb), (x, 520), NAVY, 5)
    line(d, (862, 438), (1042, 438), NAVY, 3)
    # 작물 새싹(기둥 사이사이)
    for cx in (836, 888, 926, 978, 1016, 1068):
        line(d, (cx, 518), (cx, 498), NAVY, 4)
        line(d, (cx, 508), (cx - 8, 499), NAVY, 4)
        line(d, (cx, 508), (cx + 8, 499), NAVY, 4)


MOTIFS = {
    "rooftop-permit": motif_rooftop,
    "ppa-re100": motif_ppa,
    "policy-grid": motif_grid,
    "economics-cases": motif_economics,
    "special-series": motif_series,
}


def render(meta, out_path):
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)

    # 왼쪽 네이비 기둥, 아래 헤어라인
    d.rectangle([0, 0, 12 * S, H * S], fill=NAVY)
    d.rectangle([12 * S, (H - 6) * S, W * S, H * S], fill=LINE)

    cat = meta.get("category", "rooftop-permit")
    cat_name = CAT_NAME.get(cat, "")
    date = meta.get("date", "")
    title = meta.get("title", "")

    # 카테고리 줄
    d.rectangle([72 * S, 84 * S, 86 * S, 98 * S], fill=GOLD)
    d.text((98 * S, 72 * S), cat_name, font=fnt(FONT_MED, 26), fill=NAVY)

    # 제목 조판
    size = 54
    max_w = 676 * S
    while True:
        tf = fnt(FONT_BOLD, size)
        lines = wrap(d, title, tf, max_w)
        if len(lines) <= 3 or size <= 40:
            break
        size -= 4
    lh = int(size * 1.36)
    y = 132
    for ln in lines:
        d.text((70 * S, y * S), ln, font=tf, fill=NAVY)
        y += lh
    # 골드 헤어라인
    d.rectangle([72 * S, (y + 22) * S, (72 + 64) * S, (y + 27) * S], fill=GOLD)

    # 오른쪽 일러스트
    motif_fn = MOTIFS.get(cat, motif_rooftop)
    slug = meta.get("slug", "")
    if cat == "special-series":
        if "rps-2027" in slug:
            motif_fn = motif_grid
        elif "rooftop-solar-start" in slug:
            motif_fn = motif_rooftop
    motif_fn(d)
    # 구분 세로 헤어라인
    d.rectangle([776 * S, 96 * S, 778 * S, (H - 86) * S], fill=LINE)

    # 꼬리말
    d.text((72 * S, (H - 96) * S), "ENERiD Blog", font=fnt(FONT_BOLD, 22), fill=NAVY)
    d.text((72 * S, (H - 62) * S), "blog.enerid.kr", font=fnt(FONT_REG, 18), fill=MUTE)
    if date:
        txt = date.replace("-", ".")
        f = fnt(FONT_MED, 20)
        tw = d.textlength(txt, font=f)
        d.text((W * S - 72 * S - tw, (H - 66) * S), txt, font=f, fill=MUTE)

    img = img.resize((W, H), Image.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "PNG", optimize=True)
    return out_path


def main():
    force = "--force" in sys.argv
    made = 0
    for name in sorted(os.listdir(POSTS_DIR)):
        if not name.endswith(".md"):
            continue
        meta = parse_meta(os.path.join(POSTS_DIR, name))
        img = meta.get("image", "")
        if not img.startswith("assets/images/covers/"):
            continue
        out = os.path.join(ROOT, img)
        if os.path.exists(out) and not force:
            continue
        render(meta, out)
        made += 1
        print("cover:", img)
    print("Covers written:", made)


if __name__ == "__main__":
    main()
