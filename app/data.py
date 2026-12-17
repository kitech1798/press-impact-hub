"""보도자료 데이터 읽기·검색·정렬 — 순수 함수(tests/test_data.py)."""
from __future__ import annotations

import json
import re
from collections import Counter, OrderedDict
from pathlib import Path
from typing import Any

DATA_JSON = Path(__file__).resolve().parents[1] / "data" / "releases.json"
PENDING = "분류 대기"
KIND_LABEL = {PENDING: "최근 보도"}  # 분류 전인 최근 보도자료 — 내부 용어(분류 대기)를 화면에 내지 않는다
# 기사 집계 기준 — 원천(보도성과 meta)의 운영자용 문장을 열람자 말로 옮긴 것. 원천은 '자동 확정 + 사람 O'를 센다:
# 자동 판정을 빼고 '홍보실이 확인한'이라고 쓰면 사실과 어긋나므로 '판정·확인된'으로 둘 다 담는다.
COUNT_RULE = ("기사 수는 네이버 뉴스에서 배포일 3일 전부터 60일 뒤까지 나온 기사를 모아 보도자료와 맞춰 보고, "
              "보도자료와 맞는 것으로 판정·확인된 기사만 셉니다. 확인을 기다리는 기사는 빠져 있어 실제 보도는 이보다 많을 수 있습니다. "
              "네이버 뉴스에 나오지 않는 매체(지면 전용 등)는 들어가지 않습니다.")
SORTS = {"latest": "최신순", "media": "보도 매체 많은 순", "articles": "기사 많은 순"}


def load(path: Path = DATA_JSON) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", (s or "").lower())


def haystack(r: dict[str, Any]) -> str:
    """검색 대상: 제목·부제·요약·본문·연구자(이름·소속)·매체명·기사 제목."""
    parts = [r["title"], *r["subtitles"], r["summary"], *(b["t"] for b in r["body"]),
             *(f'{p["name"]} {p["dept"]}' for p in [*r["researchers"], *r.get("contacts", [])]),
             *(a["media"] for a in r["articles"]), *(a["title"] for a in r["articles"])]
    return _norm(" ".join(parts))


def search(releases: list[dict[str, Any]], query: str, kind: str = "", sort: str = "latest") -> list[dict[str, Any]]:
    """띄어쓰기를 무시하고, 검색어 여러 개면 모두 들어간 것만(AND)."""
    terms = [_norm(t) for t in (query or "").split() if t.strip()]
    out = [r for r in releases
           if (not kind or r["type"] == kind) and all(t in haystack(r) for t in terms)]
    key = {"latest": lambda r: r["date"], "media": lambda r: (r["media_count"], r["date"]),
           "articles": lambda r: (r["article_count"], r["date"])}.get(sort, lambda r: r["date"])
    return sorted(out, key=key, reverse=True)


def kinds(releases: list[dict[str, Any]]) -> list[str]:
    """필터 칩 — 많은 순. '분류 대기'는 맨 뒤."""
    c = Counter(r["type"] for r in releases)
    return sorted(c, key=lambda k: (k == PENDING, -c[k], k))


def media_groups(articles: list[dict[str, str]]) -> OrderedDict[str, list[dict[str, str]]]:
    """매체별 기사 묶음 — 기사 많은 매체 먼저, 같으면 먼저 보도한 매체."""
    g: dict[str, list[dict[str, str]]] = {}
    for a in sorted(articles, key=lambda a: a["date"]):
        g.setdefault(a["media"] or "매체 미상", []).append(a)
    return OrderedDict(sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[1][0]["date"])))


def totals(releases: list[dict[str, Any]]) -> dict[str, int]:
    media = {a["media"] for r in releases for a in r["articles"] if a["media"]}
    return {"releases": len(releases), "articles": sum(r["article_count"] for r in releases),
            "media": len(media), "photos": sum(len(r["images"]) for r in releases)}


def by_id(releases: list[dict[str, Any]], rid: str) -> dict[str, Any] | None:
    return next((r for r in releases if r["id"] == rid), None)
