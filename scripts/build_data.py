"""2026년 보도자료 → data/releases.json (앱이 읽는 유일한 보도자료 데이터).

원천 (전부 로컬, 읽기만 한다)
    ../보도자료 성과분석/data/coverage.db      보도자료 본문·기사 매칭(확정 또는 사람 O만)
    ../보도자료 성과분석/output/hub/보도성과.csv  허브와 같은 숫자(기사·매체 수, 보도유형·연구분야)
    홈페이지 보도자료 상세 페이지                사진 주소
    ../기관-홍보-허브/추가보도자료/*.hwp         홈페이지에 없는 보도자료의 본문·사진
    data/연구자.csv                             사람이 본문과 대조해 확정한 연구자(없으면 자동 추출 제안을 만든다)

공개 범위: 기자 이름·연락처(전화·메일)·검토 대기 기사는 싣지 않는다(tests/test_build.py가 고정).

    python scripts/build_data.py            # 홈페이지 페이지는 cache/에 저장해 다시 받지 않음
    python scripts/build_data.py --refresh  # 홈페이지 다시 받기
    python scripts/build_data.py --roster-only  # 연구자.csv만 고쳤을 때 — 연구자·문의 담당만 다시 붙인다
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import re
import sqlite3
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hwp

ROOT = Path(__file__).resolve().parents[1]
EDU = ROOT.parent
PRC = EDU / "보도자료 성과분석"
DB_PATH = PRC / "data" / "coverage.db"
PERF_CSV = PRC / "output" / "hub" / "보도성과.csv"
HWP_DIR = EDU / "기관-홍보-허브" / "추가보도자료"
OUT_JSON = ROOT / "data" / "releases.json"
ROSTER_CSV = ROOT / "data" / "연구자.csv"
IMG_DIR = ROOT / "app" / "static" / "img"
CACHE = ROOT / "cache"
YEAR_START = "2026-01-01"
KITECH = "https://www.kitech.re.kr"
PENDING = "분류 대기"

# 연구자 직함 — 본문 'OO연구부문 홍길동 수석연구원' 꼴에서 이름을 뽑는다
_ROLE = r"(수석연구원|책임연구원|선임연구원|연구원|박사|교수|센터장|부문장|소장|실장|본부장)"
_RESEARCHER_RE = re.compile(rf"([가-힣A-Za-z]+(?:연구부문|연구소|센터|그룹|본부|연구실|부문|실))\s+([가-힣]{{2,4}})\s+{_ROLE}")
_PHONE_RE = re.compile(r"\d{2,4}-\d{3,4}-\d{3,4}")
_MAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
# 본문이 끝나는 표지 — 자료사진·붙임·참고(행사 계획표 등)는 상세 화면 본문에 넣지 않는다
_BODY_END_RE = re.compile(r"^[<\[]?\s*(자료\s*사진|사진\s*\d+|붙\s*임|참고\s*\d*|행사\s*(계획|개요|일정)|세부\s*일정)")
_CAPTION_RE = re.compile(r"^\[사진\s*(\d+)\]\s*(.+)$")
MIN_PHOTO_BYTES = 30_000  # 이보다 작은 그림은 HWP 머리말의 기관 로고(약 6KB)
MAX_PHOTO_PX = 1600


@dataclass
class Article:
    media: str
    grade: str
    title: str
    date: str
    url: str


@dataclass
class Release:
    id: str
    date: str
    title: str
    subtitles: list[str]
    summary: str
    body: list[dict[str, str]]
    researchers: list[dict[str, str]]
    images: list[dict[str, str]]
    link: str
    type: str
    research_field: str
    media_count: int
    article_count: int
    pending: int
    status: str
    first_article: str
    on_homepage: bool
    articles: list[Article] = field(default_factory=list)
    contacts: list[dict[str, str]] = field(default_factory=list)  # 문의·담당(연구자 아님)


# ---------- 본문 정리 (순수 함수) ----------
def clean_title(t: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", t or "")).strip()


def body_blocks(lines: list[str]) -> list[dict[str, str]]:
    """'□ 문단 / ㅇ 세부 / * 주석' 구조 → 화면 블록. 제목·부제(첫 □ 앞)와 자료사진·붙임(뒤)은 뺀다."""
    out: list[dict[str, str]] = []
    started = False
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        if s.startswith("□"):
            started = True
        if not started:
            continue
        if _BODY_END_RE.match(s):
            break
        if s.startswith("□"):
            out.append({"k": "p", "t": s.lstrip("□ ").strip()})
        elif s[:1] in ("ㅇ", "○", "-") and len(s) > 2:
            out.append({"k": "sub", "t": s[1:].strip()})
        elif s.startswith("*"):
            out.append({"k": "note", "t": s.lstrip("* ").strip()})
        elif out:
            out[-1]["t"] += " " + s  # 표 칸·줄바꿈으로 끊긴 문장 이어 붙이기
    return [b for b in out if not _PHONE_RE.search(b["t"]) and not _MAIL_RE.search(b["t"])]


def subtitles_of(lines: list[str], title: str) -> list[str]:
    """첫 □ 앞의 '- 부제' 줄."""
    subs = []
    for s in (x.strip() for x in lines):
        if s.startswith("□"):
            break
        if s.startswith("-") and len(s) > 3:
            subs.append(s.lstrip("- ").strip())
    return subs


def captions(lines: list[str]) -> dict[int, str]:
    out: dict[int, str] = {}
    last = 0
    for s in (x.strip() for x in lines):
        m = _CAPTION_RE.match(s)
        if m:
            last = int(m.group(1))
            out[last] = m.group(2).strip()
        elif last and s.startswith("(") and last in out and len(out[last]) < 200:
            out[last] += " " + s  # 사진 설명 다음 줄의 '(좌측부터 …)'
            last = 0
    return out


def extract_researchers(text: str) -> list[dict[str, str]]:
    """본문에서 생기원 연구자 후보 — 사람이 data/연구자.csv에서 확정한다(자동값을 그대로 공개하지 않음)."""
    seen: dict[str, dict[str, str]] = {}
    for sent in re.split(r"(?<=[.다])\s+|\n", text):
        if "생기원" not in sent and "한국생산기술연구원" not in sent:
            continue
        for dept, name, role in _RESEARCHER_RE.findall(sent):
            if "전략홍보" in dept or name in seen:
                continue
            seen[name] = {"name": name, "dept": dept, "role": role}
    return list(seen.values())


def is_contact_only(basis: str) -> bool:
    """근거가 'HWP 관련문의'뿐이면 문의·담당자다 — 본문에 연구를 이끈 사람으로 나오지 않았다.

    '관련문의'는 보도자료 끝의 연락 창구(행사 담당·공동 문의처)여서 연구자와 섞으면
    행사 보도자료에 '연구자'가 생기고, 연구 보도자료에선 문의처가 연구책임자처럼 보인다.
    근거에 '본문'이 함께 있으면(예: 'HWP 관련문의·본문') 연구자로 둔다.
    """
    b = (basis or "").strip()
    return "관련문의" in b and "본문" not in b


def load_roster(path: Path) -> dict[str, dict[str, list[dict[str, str]]]]:
    """data/연구자.csv(확인=O 행만) → {release_id: {"researchers": [...], "contacts": [...]}}."""
    out: dict[str, dict[str, list[dict[str, str]]]] = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if (r.get("확인") or "").strip().upper() != "O":
                continue
            slot = out.setdefault(r["release_id"].strip(), {"researchers": [], "contacts": []})
            kind = "contacts" if is_contact_only(r.get("근거") or "") else "researchers"
            slot[kind].append({"name": r["이름"].strip(), "dept": r["소속"].strip(), "role": r["직함"].strip()})
    return out


def apply_roster(releases: list[dict], roster: dict[str, dict[str, list[dict[str, str]]]]) -> list[dict]:
    """이미 만든 releases.json에 연구자·문의 담당만 다시 붙인다(연구자.csv만 고쳤을 때 — 기사·사진은 그대로)."""
    for r in releases:
        slot = roster.get(str(r["id"]), {})
        r["researchers"] = slot.get("researchers", [])
        r["contacts"] = slot.get("contacts", [])
    return releases


# ---------- 원천 읽기 ----------
def perf_rows() -> list[dict[str, str]]:
    with PERF_CSV.open(encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r["배포일"] >= YEAR_START]


def db_release(conn: sqlite3.Connection, rid: int) -> sqlite3.Row:
    return conn.execute("SELECT * FROM release WHERE id=?", (rid,)).fetchone()


def db_articles(conn: sqlite3.Connection, rid: int) -> list[Article]:
    """집계에 넣는 기사만(사람 O, 또는 사람 판정 없음 + 확정) — 보도성과 CSV 숫자와 같은 기준."""
    rows = conn.execute(
        "SELECT a.title, a.pub_dt, a.link, a.originallink, a.media, a.media_grade FROM match m "
        "JOIN article a ON a.key=m.article_key WHERE m.release_id=? "
        "AND (m.reviewed='O' OR (COALESCE(m.reviewed,'')='' AND m.status='확정')) ORDER BY a.pub_dt", (rid,)).fetchall()
    return [Article(media=r[4] or "", grade=r[5] or "미분류", title=clean_title(r[0]), date=(r[1] or "")[:10],
                    url=r[3] or r[2] or "") for r in rows]


def homepage_html(url: str, refresh: bool) -> str:
    CACHE.mkdir(exist_ok=True)
    p = CACHE / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".html")
    if p.exists() and not refresh:
        return p.read_text(encoding="utf-8")
    r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (press-impact-hub builder)"})
    r.raise_for_status()
    p.write_text(r.text, encoding="utf-8")
    time.sleep(0.5)
    return r.text


def homepage_images(page: str) -> list[dict[str, str]]:
    """본문 사진 — 같은 그림이 큰 그림·썸네일로 두 번 나오므로 순서를 지켜 중복 제거, 인증서 배지는 뺀다."""
    soup = BeautifulSoup(page, "lxml")
    out, seen = [], set()
    for img in soup.select('img[src*="/api/v1/attachment/"]'):
        src, alt = str(img.get("src") or ""), str(img.get("alt") or "")
        if "인증" in alt or src.startswith("http"):  # 바닥글 배지는 절대 주소로 들어 있다
            continue
        if src not in seen:
            seen.add(src)
            out.append({"src": KITECH + src + "?size=1280", "thumb": KITECH + src + "?size=640", "caption": ""})
    return out


def find_hwp(title: str) -> Path | None:
    key = re.sub(r"\W", "", title)[:12]
    for p in HWP_DIR.glob("*.hwp"):
        if key and key in re.sub(r"\W", "", p.stem.replace(" ", "")).replace("에코알막", "에코알막"):
            return p
    # 제목 표기 차이(띄어쓰기·'기술 이전') 대비: 핵심어 2개 이상 겹치면 같은 건
    words = set(re.findall(r"[가-힣A-Za-z0-9]{2,}", title))
    best = max(HWP_DIR.glob("*.hwp"), key=lambda p: len(words & set(re.findall(r"[가-힣A-Za-z0-9]{2,}", p.stem))),
               default=None)
    return best if best and len(words & set(re.findall(r"[가-힣A-Za-z0-9]{2,}", best.stem))) >= 2 else None


def save_hwp_photos(rid: str, path: Path, caps: dict[int, str]) -> list[dict[str, str]]:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    photos = [im for im in hwp.images(path) if len(im.data) >= MIN_PHOTO_BYTES]
    for n, im in enumerate(photos, 1):
        pic = Image.open(io.BytesIO(im.data)).convert("RGB")
        pic.thumbnail((MAX_PHOTO_PX, MAX_PHOTO_PX))
        name = f"{rid}_{n}.jpg"
        pic.save(IMG_DIR / name, "JPEG", quality=82, optimize=True, progressive=True)
        src = f"app/static/img/{name}"
        out.append({"src": src, "thumb": src, "caption": caps.get(n, "")})
    return out


# ---------- 조립 ----------
def build(refresh: bool = False) -> tuple[list[Release], list[dict[str, str]]]:
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    roster = load_roster(ROSTER_CSV)
    proposals: list[dict[str, str]] = []
    out: list[Release] = []
    for p in perf_rows():
        rid = int(p["id"])
        r = db_release(conn, rid)
        on_home = bool(p["링크"])
        if on_home:
            lines = (r["body"] or "").splitlines()
            images = homepage_images(homepage_html(p["링크"], refresh))
            subs = json.loads(r["subtitles"] or "[]") or subtitles_of(lines, r["title"])
            text = r["body"] or ""
        else:
            hp = find_hwp(r["title"])
            if hp is None:
                raise SystemExit(f"✗ 홈페이지에 없는 보도자료의 HWP 원본을 못 찾음: {r['title']} ({HWP_DIR})")
            lines = hwp.paragraphs(hp)
            images = save_hwp_photos(str(rid), hp, captions(lines))
            subs = subtitles_of(lines, r["title"])
            text = "\n".join(lines)
        if on_home:  # 홈페이지 사진 설명은 본문 끝 '[사진N]' 줄에 있을 때만
            for n, cap in captions(lines).items():
                if n <= len(images):
                    images[n - 1]["caption"] = cap
        blocks = body_blocks(lines)
        auto = extract_researchers(text)
        for a in auto:
            proposals.append({"release_id": str(rid), "제목": r["title"], "이름": a["name"], "소속": a["dept"],
                              "직함": a["role"], "확인": ""})
        out.append(Release(
            id=str(rid), date=p["배포일"], title=r["title"], subtitles=subs,
            summary=(blocks[0]["t"] if blocks else (r["lead"] or ""))[:220],
            body=blocks, researchers=roster.get(str(rid), {}).get("researchers", []), images=images, link=p["링크"],
            type=p.get("보도유형") or PENDING, research_field=p.get("연구분야") or PENDING,
            media_count=int(p["매체 수"] or 0), article_count=int(p["기사 수"] or 0),
            pending=int(p["검토대기 기사"] or 0), status=p["집계 상태"], first_article=p["첫 기사일"],
            on_homepage=on_home, articles=db_articles(conn, rid),
            contacts=roster.get(str(rid), {}).get("contacts", []),
        ))
    out.sort(key=lambda x: x.date, reverse=True)
    return out, proposals


def write_roster_proposal(proposals: list[dict[str, str]]) -> Path:
    p = ROOT / "data" / "연구자_자동추출.csv"
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["release_id", "제목", "이름", "소속", "직함", "확인"])
        w.writeheader()
        w.writerows(proposals)
    return p


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--roster-only", action="store_true", help="연구자.csv만 다시 반영(기사·사진·본문은 그대로)")
    a = ap.parse_args()
    if a.roster_only:
        payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        apply_roster(payload["releases"], load_roster(ROSTER_CSV))
        OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        n = sum(len(r["contacts"]) for r in payload["releases"])
        print(f"✓ {OUT_JSON.name}: 연구자·문의 담당 다시 반영 (문의·담당 {n}명은 연구자와 따로)")
        return
    rels, proposals = build(a.refresh)
    meta = json.loads((PERF_CSV.parent / "보도성과_meta.json").read_text(encoding="utf-8"))
    payload = {"basis": meta.get("기준일", ""), "built": date.today().isoformat(), "count_rule": meta.get("집계 기준", ""),
               "releases": [asdict(r) for r in rels]}
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    pp = write_roster_proposal(proposals)
    no_roster = [r.title[:20] for r in rels if not r.researchers]
    print(f"✓ {OUT_JSON.name}: 보도자료 {len(rels)}건 · 기사 {sum(len(r.articles) for r in rels)}건 · "
          f"사진 {sum(len(r.images) for r in rels)}장")
    print(f"  연구자 자동추출 제안 → {pp.name} (확정본 {ROSTER_CSV.name}의 '확인'=O 행만 화면에 나감)")
    if no_roster:
        print(f"  ⚠ 확정 연구자 없는 보도자료 {len(no_roster)}건: {no_roster[:5]}")


if __name__ == "__main__":
    main()
