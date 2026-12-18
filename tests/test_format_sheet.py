"""시트 서식 스크립트 — 수식이 '확인' 열을 정확히 가리키고, 다시 돌려도 규칙이 쌓이지 않는다."""
import format_sheet as F
from outcomes import SHEET_HEADER


def test_col_letter() -> None:
    assert [F.col_letter(i) for i in (0, 25, 26, 27)] == ["A", "Z", "AA", "AB"]


def test_pending_formula_points_at_confirm_column() -> None:
    assert SHEET_HEADER.index("확인") == 23  # 열 순서가 바뀌면 이 테스트가 먼저 알려 준다
    assert F.pending_formula() == '=AND($A2<>"",$X2="")'


def test_rerun_does_not_duplicate_highlight_rule() -> None:
    first = F.requests(7, set())
    again = F.requests(7, {F.pending_formula()})
    assert sum("addConditionalFormatRule" in r for r in first) == 1
    assert sum("addConditionalFormatRule" in r for r in again) == 0
    assert len(first) - len(again) == 1  # 나머지(고정·필터·드롭다운)는 덮어써도 같은 결과
