# 에너리드 블로그 (blog.enerid.kr)

주식회사 에너리드(ENERiD Inc.)의 국내 B2B 공식 블로그 정적 사이트입니다.
광고 없음 · 생성형 광고 스크립트 없음 · GitHub Pages 배포.

- 저장소: `fkrwn812/enerid-kr-blog` (main 브랜치 루트 배포)
- 도메인: `https://blog.enerid.kr` (호스팅케이알 DNS `blog` CNAME → `fkrwn812.github.io`)

## 폴더 구조

```
work/enerid-kr-blog/
├── posts/                 글 원고 (*.md) + 빌드 산출물 (*.html)
├── category/              카테고리 페이지 (빌드 산출물)
├── assets/
│   ├── style.css          스타일시트 (네이비 #121D38 · 골드 #F4B546 · 화이트/#F8F9FB)
│   ├── enerid-wordmark*.png, favicon*.png/svg, apple-touch-icon.png
│   └── images/
│       ├── covers/        카테고리별 에디토리얼 커버 (1200×675 PNG, make_covers.py 생성)
│       ├── hero-*.jpg     사진형 대표 이미지
│       └── og-default.jpg 기본 OG 이미지
├── build.py               사이트 빌더 (index/about/contact/404, posts, category, sitemap, robots, CNAME)
├── make_covers.py         posts/*.md 의 front matter 로 커버 PNG 생성
└── CNAME, robots.txt, sitemap.xml, index.html, about.html, contact.html, 404.html ...
```

## 새 글 추가 방법 (자동 발행용)

1. `posts/YYYY-MM-DD-영문-slug.md` 파일을 만듭니다.

```markdown
---
title: "글 제목"
slug: "2027-01-15-example-slug"            # 파일명과 같게
category: "rooftop-permit"                  # 아래 4개 중 하나
date: "2027-01-15"
dek: "한두 문장 요약 (목록·OG·메타 설명에 사용)"
image: "assets/images/covers/2027-01-15-example-slug.png"
image_alt: "대표 이미지 설명"
image_caption: "이미지 아래 캡션 (선택)"
sources:
  - "자료 제목 | https://example.com/source"
---
본문 (Markdown)
```

2. (선택) 커버 자동 생성 — `image`가 `assets/images/covers/` 아래면:
   `python3 make_covers.py`  (카테고리별 라인 일러스트 + 제목 + 날짜로 1200×675 PNG 생성)
   사진형 이미지를 쓸 때는 `assets/images/`에 파일을 두고 `image` 경로만 지정합니다.
3. 빌드: `python3 build.py`  → index.html, posts/*.html, category/*.html, sitemap.xml 갱신
4. 커밋·푸시: `git add -A && git commit -m "post: 제목" && git push origin main`
   → GitHub Pages가 자동 배포합니다.

글 날짜(`date`)가 최신인 글이 홈 상단 리드 기사로 올라가고, 나머지는 카테고리 필터 그리드에
표시됩니다. `sitemap.xml`의 `lastmod`는 글 날짜로 자동 반영됩니다.

## 카테고리

| slug | 이름 | 설명 |
| --- | --- | --- |
| `rooftop-permit` | 지붕태양광·인허가 | 구조·하중, 한전 계통연계, 개발행위허가 등 |
| `ppa-re100` | PPA·RE100 | 기업 PPA, RE100, 지붕임대, 재생에너지 조달 |
| `policy-grid` | 정책·제도 분석 | RPS 일몰·계약시장, 분산에너지, 전기안전 기준 |
| `economics-cases` | 사업성·사례 | 사업성 계산, 비용 구조, 기업 사례 |

## 본문 문법 (build.py가 지원)

- `## 소제목`, `### 소제목`
- 문단, `- 목록`, `1. 번호목록`, `> 인용`, `---` 구분선
- 표: `| 열 | 열 |` + `| --- | --- |`
- 강조: `**굵게**`, `*기울임*`, `` `코드` ``, 링크 `[텍스트](https://...)`
- 사례·주의 상자: `::: note 라벨` 로 시작해 `:::` 로 닫음 (회색 배경 + 네이비 좌측선)
- 각 글 하단에는 에너리드 상담 CTA(문의하기·카카오톡·이메일·크몽 1호)가 자동으로 붙습니다.

## 브랜드·운영 규칙

- **광고 없음**: 애드센스 스크립트, `ads.txt`를 넣지 않습니다.
- **허용 링크/CTA**: `https://www.enerid.kr`, `https://www.enerid.kr/문의하기`,
  카카오톡 채널 에너리드 `https://pf.kakao.com/_pxhyDX`, 크몽 1호 `https://kmong.com/gig/917360`,
  `mailto:alj@enerid.kr`.
- **넣지 말 것**: larknote 관련 링크·채널(`larknote.kr`, `@larknote_kr`, `guides.larknote.kr`, `_mZyDX`),
  크몽 2호, `enerid.net`, `@eneridinsights`.
- **사례는 익명화**: 거래처 실명, 정확한 지번/주소, 담당자 연락처, 계약 금액·단가·내부 견적 조건은
  절대 쓰지 않고 "국내 소재 제조기업 3개 사업장(합계 약 285kW급)"처럼 권역·업종·용량만 표기합니다.
- **사실 확인**: 법령·보도자료·공시·기사 원문을 확인한 내용만 쓰고, 입법예고·고시(안)·지자체
  운용 편차가 있는 사항은 본문에 그 점을 명시합니다.
- 글 비중: 실무 가이드·제도 해석 약 70% / 익명 수행사례·분석 약 20% / 에너리드 소식 약 10%.
