"""성과 기록 시트(`응답` 탭)를 사람이 훑어보기 좋게 서식만 맞춘다 — 값은 한 칸도 바꾸지 않는다.

    python scripts\\format_sheet.py            # .streamlit/secrets.toml 의 시트·서비스 계정 사용

한 일(다시 돌려도 같은 결과 — 이미 있는 규칙은 건너뛴다)
    1. 머리글 1행 + 왼쪽 3열(제출시각·release_id·보도자료) 고정 — 25열을 옆으로 넘겨도 어느 기록인지 보인다
    2. 머리글 굵게·배경, 필터 — '진행 단계'·'확인'으로 거르기
    3. '확인' 칸에 O 드롭다운 — 오타(0, o, ㅇ)로 공개가 안 되는 일을 줄인다(집계는 대소문자 무시, 'O'만 공개)
    4. 확인 전 기록(제출시각은 있고 확인이 빈 줄)을 옅은 노랑으로 — 새 답변이 한눈에 보인다
"""
from __future__ import annotations

import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

from outcomes import CONFIRMED, SHEET_HEADER
from store import WORKSHEET

FROZEN_COLS = 3
PENDING_BG = {"red": 1.0, "green": 0.953, "blue": 0.8}   # 옅은 노랑 — 강조는 이것 하나
HEADER_BG = {"red": 0.906, "green": 0.937, "blue": 0.965}


def col_letter(i: int) -> str:
    """0부터 센 열 번호 → A, B, …, Z, AA."""
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def pending_formula() -> str:
    confirm = col_letter(SHEET_HEADER.index("확인"))
    return f'=AND($A2<>"",${confirm}2="")'


def requests(sheet_id: int, existing_formulas: set[str]) -> list[dict]:
    ncol = len(SHEET_HEADER)
    confirm = SHEET_HEADER.index("확인")
    body = {"sheetId": sheet_id, "startRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": ncol}  # 2행부터 끝까지
    reqs: list[dict] = [
        {"updateSheetProperties": {"properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 1, "frozenColumnCount": FROZEN_COLS}},
                                   "fields": "gridProperties.frozenRowCount,gridProperties.frozenColumnCount"}},
        {"repeatCell": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": ncol},
                        "cell": {"userEnteredFormat": {"textFormat": {"bold": True}, "backgroundColor": HEADER_BG}},
                        "fields": "userEnteredFormat(textFormat,backgroundColor)"}},
        {"setBasicFilter": {"filter": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "startColumnIndex": 0, "endColumnIndex": ncol}}}},
        {"setDataValidation": {"range": {**body, "startColumnIndex": confirm, "endColumnIndex": confirm + 1},
                               "rule": {"condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": CONFIRMED}]},
                                        "strict": False, "showCustomUi": True}}},
    ]
    if pending_formula() not in existing_formulas:
        reqs.append({"addConditionalFormatRule": {"index": 0, "rule": {
            "ranges": [body],
            "booleanRule": {"condition": {"type": "CUSTOM_FORMULA", "values": [{"userEnteredValue": pending_formula()}]},
                            "format": {"backgroundColor": PENDING_BG}}}}})
    return reqs


def main() -> None:
    import gspread

    sec = tomllib.loads((ROOT / ".streamlit" / "secrets.toml").read_text(encoding="utf-8"))
    gc = gspread.service_account_from_dict(dict(sec["gcp_service_account"]))
    gc.set_timeout(15)
    book = gc.open_by_key(sec["outcomes_sheet_key"])
    ws = book.worksheet(WORKSHEET)
    if ws.row_values(1) != SHEET_HEADER:
        sys.exit("응답 탭 머리글이 앱과 다릅니다 — 서식을 건드리지 않고 멈춥니다.")
    meta = book.fetch_sheet_metadata({"fields": "sheets(properties(sheetId,title),conditionalFormats)"})
    sheet = next(s for s in meta["sheets"] if s["properties"]["title"] == WORKSHEET)
    have = {v.get("userEnteredValue", "") for cf in sheet.get("conditionalFormats", [])
            for v in cf.get("booleanRule", {}).get("condition", {}).get("values", [])}
    book.batch_update({"requests": requests(ws.id, have)})
    print(f"서식 적용 완료 — 머리글·왼쪽 {FROZEN_COLS}열 고정, 필터, '확인' O 드롭다운, 확인 대기 줄 노랑")


if __name__ == "__main__":
    main()
