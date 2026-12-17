"""검색·정렬, HTML 부품의 이스케이프·링크 안전, 실제 데이터 파일의 공개 불변식."""
import json
import re
from pathlib import Path

import theme as T
from store import LocalStore, OffStore, StoreError, open_store

import data as D

ROOT = Path(__file__).resolve().parents[1]


def rel(rid="1", title="배터리 수명 높인다", date="2026-06-01", media=3, arts=4, kind="연구성과·기술개발", **kw):
    r = {"id": rid, "title": title, "date": date, "subtitles": [], "summary": "", "body": [{"k": "p", "t": "본문"}],
             "researchers": [{"name": "임진섭", "dept": "에너지나노그룹", "role": "수석연구원"}], "images": [], "link": "",
             "type": kind, "media_count": media, "article_count": arts,
             "articles": [{"media": "전자신문", "grade": "전문지", "title": "실리콘 음극", "date": date, "url": "https://e.kr/1"}]}
    r.update(kw)
    return r


def test_search_ignores_spaces_and_ands_terms() -> None:
    rs = [rel("1"), rel("2", title="AI 기기 발열 잡는다", researchers=[]), rel("3", title="배터리 소재", kind="행사")]
    assert [r["id"] for r in D.search(rs, "배 터리")] == ["1", "3"]
    assert [r["id"] for r in D.search(rs, "전자신문 발열")] == ["2"]          # 매체명 + 제목
    assert [r["id"] for r in D.search(rs, "배터리", kind="행사")] == ["3"]
    assert D.search(rs, "없는말") == []


def test_sort_by_media() -> None:
    rs = [rel("1", media=3), rel("2", media=9), rel("3", media=5)]
    assert [r["id"] for r in D.search(rs, "", sort="media")] == ["2", "3", "1"]


def test_media_groups_most_articles_first() -> None:
    arts = [{"media": "A", "date": "2026-01-02", "title": "", "url": ""}, {"media": "B", "date": "2026-01-01", "title": "", "url": ""},
            {"media": "B", "date": "2026-01-03", "title": "", "url": ""}]
    assert list(D.media_groups(arts)) == ["B", "A"]


def test_html_escapes_and_blocks_bad_links() -> None:
    r = rel(title="<script>alert(1)</script>", images=[{"src": "javascript:alert(1)", "thumb": "javascript:x", "caption": ""}])
    html = T.card(r) + T.detail_header(r) + T.photos(r)
    assert "<script>" not in html and "javascript:" not in html
    assert T.safe_url("app/static/img/1_1.jpg") and T.safe_url("https://www.kitech.re.kr/x") and not T.safe_url("data:x")
    assert "\n" not in T.one_line(T.card(rel()))


def test_stage_badge_unknown_is_empty() -> None:
    assert T.stage_badge("hack") == "" and "기술이전" in T.stage_badge("transfer")


def test_store_selection_and_off_store_refuses() -> None:
    assert isinstance(open_store({}), OffStore)
    try:
        OffStore().append([])
        raise AssertionError
    except StoreError:
        pass


def test_local_store_roundtrip(tmp_path) -> None:
    s = LocalStore(tmp_path / "o.csv")
    from outcomes import SHEET_HEADER
    s.append(["x"] * len(SHEET_HEADER))
    assert len(s.rows()) == 1 and list(s.rows()[0]) == SHEET_HEADER


# ── 실제 데이터 파일 ──
PAYLOAD = json.loads((ROOT / "data" / "releases.json").read_text(encoding="utf-8"))


def test_real_data_has_2026_releases_including_homepage_missing_three() -> None:
    rs = PAYLOAD["releases"]
    ids = {r["id"] for r in rs}
    assert {"9202603051", "9202603161", "9202605261", "14426"} <= ids
    assert all(r["date"] >= "2026-01-01" for r in rs)
    assert all(len(r["articles"]) == r["article_count"] for r in rs)  # 기사 목록 = 허브 숫자
    assert next(r for r in rs if r["id"] == "14426")["date"] == "2026-10-19"


def test_real_data_privacy_invariant() -> None:
    """공개 데이터에 전화번호·메일·기자 이름 칸이 없다."""
    text = (ROOT / "data" / "releases.json").read_text(encoding="utf-8")
    assert not re.search(r"\d{2,4}-\d{3,4}-\d{4}", text)
    assert not re.search(r"[\w.+-]+@[\w-]+\.(re\.kr|com|net|kr)", text)
    assert '"reporter"' not in text and "기자 이름" not in text


def test_real_data_local_images_exist() -> None:
    for r in PAYLOAD["releases"]:
        for im in r["images"]:
            if im["src"].startswith("app/static/"):
                assert (ROOT / im["src"]).exists(), im["src"]
