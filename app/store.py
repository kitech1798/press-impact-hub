"""성과 응답 저장소 — 구글 시트(운영) / 로컬 CSV(개발) / 미연결.

Streamlit Community Cloud는 재시작하면 디스크가 지워진다. 그래서 운영에선 반드시 시트에 쓴다.
시트 설정이 없으면 '미연결'로 두고 입력을 막는다 — 로컬 파일에 몰래 쓰면 응답이 사라진 줄도 모른다.

secrets.toml (Streamlit Cloud > App settings > Secrets)
    outcomes_sheet_key = "<시트 주소의 /d/ 와 /edit 사이 값>"
    [gcp_service_account]
    type = "service_account" ... (서비스 계정 JSON 그대로)
개발: 환경변수 OUTCOMES_LOCAL=1 이면 data/outcomes_local.csv 에 쓴다(깃에 올리지 않음).
"""
from __future__ import annotations

import csv
import logging
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol

from outcomes import SHEET_HEADER

log = logging.getLogger("press-impact.store")
LOCAL_CSV = Path(__file__).resolve().parents[1] / "data" / "outcomes_local.csv"
WORKSHEET = "응답"
UNAVAILABLE = "지금은 기록을 받을 수 없습니다. 전략홍보실에 알려 주세요."  # 화면 문구 — 원인(시트·권한)은 로그로만


class StoreError(RuntimeError):
    """사람에게 보여 줄 수 있는 문장만 담는다(키·주소·예외 원문은 로그로)."""


class Store(Protocol):
    kind: str  # "sheet" | "local" | "off"

    def append(self, row: list[str]) -> None: ...

    def rows(self) -> list[dict[str, Any]]: ...


class OffStore:
    kind = "off"

    def append(self, row: list[str]) -> None:
        raise StoreError(UNAVAILABLE)

    def rows(self) -> list[dict[str, Any]]:
        return []


class LocalStore:
    kind = "local"

    def __init__(self, path: Path = LOCAL_CSV) -> None:
        self.path = path

    def append(self, row: list[str]) -> None:
        new = not self.path.exists()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(SHEET_HEADER)
            w.writerow(row)

    def rows(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))


class SheetStore:
    kind = "sheet"

    def __init__(self, service_account: Mapping[str, Any], sheet_key: str) -> None:
        import gspread  # 운영에서만 필요 — 개발·테스트는 설치 없이 돈다

        try:
            gc = gspread.service_account_from_dict(dict(service_account))
            gc.set_timeout(15)  # 시트가 느려도 화면 전체가 멈추지 않게
            book = gc.open_by_key(sheet_key)
            try:
                self.ws = book.worksheet(WORKSHEET)
            except gspread.exceptions.WorksheetNotFound:
                self.ws = book.add_worksheet(WORKSHEET, rows=1000, cols=len(SHEET_HEADER))
            if self.ws.row_values(1) != SHEET_HEADER:
                if any(self.ws.row_values(1)):
                    log.error("응답 시트 머리글이 SHEET_HEADER와 다름: %s", self.ws.row_values(1))
                    raise StoreError(UNAVAILABLE)
                self.ws.update([SHEET_HEADER], "A1")
        except StoreError:
            raise
        except Exception as e:  # 인증·권한·네트워크 — 원문은 로그로만
            log.exception("시트 연결 실패")
            raise StoreError(UNAVAILABLE) from e

    def append(self, row: list[str]) -> None:
        try:
            # RAW: 사용자가 적은 '=…'를 수식으로 계산하지 않고 글자 그대로 저장
            self.ws.append_row(row, value_input_option="RAW", table_range="A1")
        except Exception as e:
            log.exception("시트 쓰기 실패")
            raise StoreError("저장하지 못했습니다. 잠시 뒤 다시 보내 주세요.") from e

    def rows(self) -> list[dict[str, Any]]:
        try:
            return self.ws.get_all_records(expected_headers=SHEET_HEADER, numericise_ignore=["all"])
        except Exception:
            log.exception("시트 읽기 실패")
            raise StoreError("기록된 성과를 불러오지 못했습니다.") from None


def open_store(secrets: Mapping[str, Any]) -> Store:
    """설정에 따라 저장소를 고른다. 시트 연결 실패는 숨기지 않고 StoreError로 올린다."""
    if secrets.get("outcomes_sheet_key") and secrets.get("gcp_service_account"):
        return SheetStore(secrets["gcp_service_account"], str(secrets["outcomes_sheet_key"]))
    if os.environ.get("OUTCOMES_LOCAL") == "1":
        return LocalStore()
    return OffStore()
