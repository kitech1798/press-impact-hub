"""검색·정렬, HTML 부품의 이스케이프·링크 안전, 실제 데이터 파일의 공개 불변식."""
import json
import re
from pathlib import Path

import outcomes as O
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


def test_real_data_contact_persons_are_separate_from_researchers() -> None:
    """행사 담당·관련문의 창구는 '연구자'가 아니라 '문의·담당'으로 — 연구자.csv 규칙이 실제 데이터에 반영돼 있다."""
    rs = {r["id"]: r for r in PAYLOAD["releases"]}
    assert rs["9202605261"]["researchers"] == [] and [p["name"] for p in rs["9202605261"]["contacts"]] == ["배건열"]
    assert [p["name"] for p in rs["9202603051"]["researchers"]] == ["신명철"]
    assert {p["name"] for p in rs["9202603051"]["contacts"]} == {"정수화", "황기섭"}


def test_outcome_kpi_has_no_accent_on_zero() -> None:
    """0건에 앰버 강조를 칠하지 않고 덧붙임 문구도 없다. 1건 이상이면 강조."""
    zero, some = T.outcome_kpi(0), T.outcome_kpi(3)
    assert "kpi hl" not in zero and "기록해 주세요" not in zero and "성과가 확인된 보도자료" in zero
    assert "kpi hl" in some and "성과가 확인된 보도자료" in some
    assert "kpi hl" not in T.kpi(0, "건", "기술이전", highlight=True)


def test_count_status_uses_reader_words() -> None:
    assert T.count_status("집계 중 (D+22)") == ("집계 중", "기사 집계 · 배포 후 60일까지 집계")
    assert T.count_status("확정")[0] == "집계 끝"
    strip = T.stat_strip(rel(status="확정", first_article="2026-06-02"))
    assert "확정" not in strip and "집계 상태" not in strip


def test_people_panel_separates_contacts() -> None:
    html = T.people_panel(rel(researchers=[], contacts=[{"name": "배건열", "dept": "글로벌전략실", "role": "실장"}]))
    assert "연구책임자를 따로 적지 않았습니다" in html and "문의·담당" in html
    assert html.index("문의·담당") < html.index("배건열")
    assert "문의·담당" not in T.people_panel(rel())  # 문의 담당이 없으면 칸도 없다


def test_outcome_disclosure_notice_appears_once() -> None:
    html = T.outcome_summary((), 0, 2)
    assert html.count("확인한 기록만") == 1 and "<h3>" not in html  # 섹션 제목과 겹치는 소제목 없음
    assert "확인한 기록만" not in T.footer("2026-12-17", D.COUNT_RULE)


def test_analysis_empty_state_holds_legend_in_one_row() -> None:
    html = T.empty("아직 확인된 성과 기록이 없습니다", "안내", T.stage_legend())
    assert html.index("이런 단계로 모입니다") < html.rindex("</div>")  # 범례가 상자 안에
    assert html.count("<ul") == 1 and "→" in html


def test_reader_text_has_no_operator_words() -> None:
    """열람자에게 보이는 고정 문구에 운영자 말(하한값·검토대기·자동 확정·시트 O)과 해요체가 없다."""
    src = "".join((ROOT / "app" / f).read_text(encoding="utf-8") for f in ("streamlit_app.py", "theme.py", "store.py", "outcomes.py", "data.py"))
    shown = re.findall(r"[\"'][^\"'\n]*[가-힣][^\"'\n]*[\"']", src)
    bad = ["하한값", "검토대기", "자동 '확정'", "시트에서 확인", "구글 시트 연결됨", "사람 확인을 기다리는", "집계 상태",
           "어요", "해요", "있어요", "달라요", "셨어요"]
    hits = [(b, s) for s in shown for b in bad if b in s]
    assert hits == []


def test_branch_badges_have_no_rank_wording() -> None:
    """갈래가 둘 확인되면 둘 다 나란히, '가장 멀리 간'이라는 말 없이. 카드는 대표 하나 + '+1'."""
    head = T.outcome_summary(O.shown_stages(("transfer", "project")), 2, 0)
    assert "후속 과제" in head and "기술이전" in head and "가장 멀리" not in head
    assert "가장 멀리 간 단계" in T.outcome_summary(O.shown_stages(("meeting", "contact")), 2, 0)  # 연락→미팅 구간은 써도 된다
    c = T.card(rel(), O.shown_stages(("transfer", "project")))
    assert "후속 과제" in c and "+1" in c and "기술이전" in c  # 숨은 갈래는 title·aria-label로 남는다
    assert T.detail_header(rel(), ("project", "transfer")).count("class='badge'") == 2


def test_same_stage_same_name_across_analysis() -> None:
    """빈 상태 범례와 누적 막대가 같은 이름을 쓰고, 갈래는 '그 뒤 갈래' 묶음으로 보인다."""
    legend = T.stage_legend()
    assert T.CUM_LABELS["contact"] in legend and T.CUM_LABELS["meeting"] in legend
    assert "단순 연락" not in legend and "그 뒤 갈래" in legend
    src = (ROOT / "app" / "streamlit_app.py").read_text(encoding="utf-8")
    assert "성과 기록 확인" not in src and "확인된 기록 있음" in src


def test_article_count_wording_keeps_automatic_judgement() -> None:
    """원천은 '자동 확정 + 사람 O'를 센다 — 화면이 '홍보실이 확인한 기사만'이라고 사람 확인만 있는 듯 쓰지 않는다."""
    src = (ROOT / "app" / "streamlit_app.py").read_text(encoding="utf-8") + D.COUNT_RULE
    assert "홍보실이 확인한 기사" not in src and "판정·확인된 기사" in D.COUNT_RULE


def test_three_column_kpis_only_on_list_hero() -> None:
    """목록 히어로만 지표 3칸. 성과 분석 히어로(4칸 — '확인을 기다리는 기록' 포함)는 같은 .hero를 써도 한 줄을 지킨다.

    2026-12-18 회귀: '.hero .kpis'를 3칸으로 고정해 성과 분석의 확인 대기 지표가 아랫줄로 떨어졌다.
    """
    css = T.css()
    assert ".hero .kpis{grid-template-columns:repeat(3" not in css
    assert ".hero.lh .kpis{grid-template-columns:repeat(3" in css
    assert "class='hero lh'" in T.hero({"releases": 1, "articles": 2, "media": 3}, 0, "2026-12-17")
    src = (ROOT / "app" / "streamlit_app.py").read_text(encoding="utf-8")
    assert "<section class='hero' " in src and "확인을 기다리는 기록" in src