"""성과 기록 — 검증·집계 규칙과 공개 불변식(세부는 화면으로 새지 않는다)."""
from datetime import date, datetime

import outcomes as O
import pytest

REL = date(2026, 10, 1)


def sub(**kw) -> O.Submission:
    base = {"release_id": "14447", "release_title": "페페", "name": "홍길동", "used": ("meeting_material",), "contacted": True,
                "from_": ("company",), "count": "1", "first": "1w", "origin": "article", "stage": "contact"}
    base.update(kw)
    return O.Submission(**base)


def test_no_contact_is_15_second_path_and_drops_other_fields() -> None:
    s = O.validate(sub(contacted=False, stage="", company="몰래 남은 값"), REL, date(2026, 12, 1))
    assert s.stage == "none" and s.company == "" and s.from_ == ()


@pytest.mark.parametrize("kw,msg", [
    ({"name": " 김 "}, "이름"),
    ({"used": ()}, "기사 활용"),
    ({"used": ("none", "talk")}, "함께 고를 수 없"),
    ({"stage": ""}, "진행 단계"),
    ({"stage": "transfer"}, "기업명"),
    ({"stage": "startup", "startup_name": "㈜새싹"}, "창업 상태"),
    ({"stage": "project", "project_name": "과제", "project_status": "confirmed"}, "보도 영향"),
    ({"used": ("hack",)}, "알 수 없는"),
])
def test_validation_messages(kw, msg) -> None:
    with pytest.raises(O.InvalidSubmission, match=msg):
        O.validate(sub(**kw), REL, date(2026, 12, 1))


def test_only_chosen_stage_details_are_kept() -> None:
    """과제로 골랐다가 기술이전 칸을 채운 뒤 다시 과제로 돌아와도 기술이전 값은 저장되지 않는다."""
    s = O.validate(sub(stage="project", project_name="공동과제", project_status="confirmed", impact="helped",
                       company="㈜남은값", amount="gte100m"), REL, date(2026, 12, 1))
    assert (s.project_name, s.company, s.amount) == ("공동과제", "", "")


def test_first_contact_options_hide_impossible_ranges() -> None:
    assert list(O.first_options(REL, date(2026, 10, 5))) == ["1w", "unknown"]
    assert list(O.first_options(REL, date(2026, 10, 20))) == ["1w", "1m", "unknown"]
    assert "6m+" not in O.first_options(REL, date(2027, 3, 31))  # 정확히 181일째
    assert "6m+" in O.first_options(REL, date(2027, 4, 2))
    with pytest.raises(O.InvalidSubmission, match="배포일"):
        O.validate(sub(first="6m+"), REL, date(2026, 10, 20))


def test_formula_injection_is_neutralised() -> None:
    s = O.validate(sub(name="=HYPERLINK(1)", case="+cmd", media=("@evil", "전자신문")), REL, date(2026, 12, 1))
    row = O.to_row(s, datetime(2026, 12, 17, 9))
    assert all(not str(v).startswith(("=", "+", "-", "@")) for v in row)
    assert len(row) == len(O.SHEET_HEADER) and row[-2:] == ["", ""]  # 확인·검토 메모는 사람이 채운다


def rows(*items):
    return [{"release_id": rid, "진행 단계": st, "확인": ok, "기업명": "㈜비밀", "금액 구간": "gte100m", "이름": "홍길동"}
            for rid, st, ok in items]


def test_summary_uses_only_confirmed_and_takes_furthest() -> None:
    s = O.summarize(rows(("1", "contact", "O"), ("1", "transfer", "o"), ("1", "startup", ""), ("2", "transfer", "")))
    assert s["1"].stage == "transfer" and s["1"].confirmed == 2 and s["1"].pending == 1
    assert s["2"].stage == "" and s["2"].pending == 1  # 확인 전 '기술이전'은 배지가 되지 않는다


def test_summary_never_carries_private_detail() -> None:
    s = O.summarize(rows(("1", "transfer", "O")))
    text = repr(s)
    assert "비밀" not in text and "gte100m" not in text and "홍길동" not in text


def test_funnel_separates_unanswered_from_no_contact() -> None:
    s = O.summarize(rows(("a", "transfer", "O"), ("b", "meeting", "O"), ("c", "none", "O"), ("d", "project", "")))
    f = O.funnel(s, ["a", "b", "c", "d", "e"])
    assert f["answered"] == 3 and f["no_contact"] == 1
    assert f["unanswered"] == 2  # d는 확인 전, e는 기록 없음 — 둘 다 '연락 없음'이 아니다


def test_funnel_contact_and_meeting_are_cumulative() -> None:
    """연락 → 미팅만 누적: 미팅·과제·기술이전·창업까지 간 보도자료는 '연락 있음'과 '미팅 이상'에 모두 든다."""
    s = O.summarize(rows(("a", "contact", "O"), ("b", "meeting", "O"), ("c", "project", "O"),
                         ("d", "transfer", "O"), ("e", "startup", "O")))
    f = O.funnel(s, list("abcde"))
    assert f["contact"] == 5 and f["meeting"] == 4


def test_funnel_branches_are_not_nested() -> None:
    """기술이전은 '창업 이상'·'후속 과제 이상'에 들지 않는다. 창업도 후속 과제에 들지 않는다."""
    s = O.summarize(rows(("t", "transfer", "O"), ("s", "startup", "O"), ("p", "project", "O")))
    f = O.funnel(s, ["t", "s", "p"])
    assert (f["transfer"], f["startup"], f["project"]) == (1, 1, 1)
    only_transfer = O.funnel(O.summarize(rows(("t", "transfer", "O"))), ["t"])
    assert only_transfer["startup"] == 0 and only_transfer["project"] == 0 and only_transfer["meeting"] == 1
    only_startup = O.funnel(O.summarize(rows(("s", "startup", "O"))), ["s"])
    assert only_startup["project"] == 0 and only_startup["transfer"] == 0


def test_funnel_one_release_can_sit_in_several_branches() -> None:
    """확인된 기록이 둘(과제·기술이전)이면 두 갈래 모두에 센다. 확인 전 기록은 갈래에 넣지 않는다."""
    s = O.summarize(rows(("a", "project", "O"), ("a", "transfer", "O"), ("a", "startup", "")))
    f = O.funnel(s, ["a"])
    assert (f["project"], f["transfer"], f["startup"]) == (1, 1, 0) and f["contact"] == 1


def test_shown_stages_lists_branches_side_by_side_without_rank() -> None:
    """갈래가 둘 이상 확인되면 모두 보인다 — 기술이전이 과제·창업을 '넘어선' 단계로 대신하지 않는다."""
    assert O.shown_stages(("transfer", "project", "contact")) == ("project", "transfer")
    assert O.shown_stages(("startup", "transfer")) == ("transfer", "startup")
    assert O.shown_stages(("meeting", "contact")) == ("meeting",)  # 연락 → 미팅 구간만 '가장 멀리'
    assert O.shown_stages(("none",)) == ("none",) and O.shown_stages(()) == ()


def test_stage_rank_order_is_contract() -> None:
    assert list(O.STAGES) == ["transfer", "startup", "project", "meeting", "contact", "none"]
    assert set(O.STAGE_CHOICES) == set(O.STAGES) - {"none"}
