"""보도 이후 성과 — 문항(코드)·검증·집계. Streamlit 없이 테스트한다(tests/test_outcomes.py).

문항 정본: ../보도자료 성과분석/data/survey/form_kit_template.html (2026-11-02 확정)의 문구·선택지를 코드로 옮겼다.
바꾼 점 한 가지 — 진행 단계에 '창업'을 더했다(2026-12-17 재혁님 요청: 기술이전·후속 과제·창업·단순 연락).

저장은 선택지 '문구'가 아니라 '코드'로 한다. 문구를 다듬어도 지난 응답과 계속 비교할 수 있다.

공개 원칙 (2026-12-17 결정)
    입력은 누구나 할 수 있다. 화면에는 '단계'만 보이고, 기업명·금액·과제명은 시트에서만 본다.
    단계도 재혁님이 시트의 '확인' 칸에 O를 적은 응답만 공개한다 — 장난 입력 한 건이 '기술이전' 배지를 띄우지 못하게.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime

# ── 진행 단계: 멀리 간 순서(앞일수록 큼) ─────────────────────────
STAGES: dict[str, str] = {
    "transfer": "기술이전",
    "startup": "창업",
    "project": "후속 과제",
    "meeting": "미팅·기술상담",
    "contact": "단순 연락",
    "none": "연락 없음",
}
STAGE_RANK = {code: len(STAGES) - i for i, code in enumerate(STAGES)}  # transfer=6 … none=1
STAGE_CHOICES = {  # 연락이 있었을 때 '어디까지 진행됐나' 질문의 선택지(문구는 정본 + 창업)
    "contact": "연락만 받았다 (문의·자료 요청)",
    "meeting": "미팅·기술상담까지 했다",
    "project": "공동연구·후속 과제로 이어졌다 (협의 중 포함)",
    "transfer": "기술이전으로 이어졌다 (협의 중 포함)",
    "startup": "창업으로 이어졌다 (준비 중 포함)",
}

USED = {"meeting_material": "기업·기관 미팅 자료로", "proposal": "과제 제안서·평가 자료로", "talk": "학회·강연 발표에",
        "recruit": "채용·학생 모집에", "none": "활용한 적 없음"}
FROM = {"company": "기업", "university": "대학", "institute": "연구기관", "public": "공공기관·지자체",
        "investor": "투자사", "press": "언론(추가 취재)", "other": "기타"}
COUNT = {"1": "1곳", "2-3": "2~3곳", "4-9": "4~9곳", "10+": "10곳 이상"}
FIRST = {"1w": "1주 이내", "1m": "1개월 이내", "3m": "3개월 이내", "6m": "6개월 이내", "6m+": "6개월 이후",
         "unknown": "기억나지 않음"}
FIRST_DAYS = {"1w": 7, "1m": 30, "3m": 91, "6m": 182}  # 이 기간이 지나야 고를 수 있는 다음 구간이 생긴다
ORIGIN = {"article": "상대가 기사를 보고 연락했다고 함", "broadcast": "상대가 방송·유튜브를 보고 연락했다고 함",
          "known": "원래 알던 사이 (보도와 무관)", "event": "행사·전시회에서 만남", "unknown": "잘 모르겠음"}
IMPACT = {"decisive": "보도가 없었다면 성사되지 않았을 것", "helped": "보도가 도움이 됐다",
          "unrelated": "보도와 무관했다", "unknown": "잘 모르겠다"}
PROJECT_STATUS = {"negotiating": "협의 중", "confirmed": "확정·수행 중"}
TRANSFER_STATUS = {"negotiating": "협의 중", "contracted": "계약 완료"}
STARTUP_STATUS = {"preparing": "준비 중", "founded": "설립 완료"}
AMOUNT = {"lt10m": "1천만 원 미만", "10m-50m": "1천만~5천만 원", "50m-100m": "5천만~1억 원", "gte100m": "1억 원 이상",
          "undisclosed": "미정·비공개"}

# 시트 열 — 순서가 곧 계약. 앞쪽은 앱이 쓰고, '확인'·'검토 메모'는 재혁님이 시트에서 쓴다.
# 선택지는 코드가 아니라 화면에 보인 한글 그대로 적는다 — 시트를 읽는 사람이 표 없이 판단할 수 있게(2026-12-17 결정).
# 집계(summarize)는 '진행 단계'를 한글·코드 둘 다 읽는다(STAGE_CODE).
SHEET_HEADER = [
    "제출시각", "release_id", "보도자료", "배포일", "이름", "기사 활용", "연락", "연락 주체", "곳 수", "첫 연락", "시작 경로",
    "본 매체", "사례", "진행 단계", "과제명", "과제 상태", "협력 기관", "기업명", "기술이전 상태", "금액 구간",
    "창업 기업명", "창업 상태", "보도 영향", "확인", "검토 메모",
]
STAGE_CODE = {**{c: c for c in STAGES}, **{label: c for c, label in STAGES.items()}}  # 한글·코드 → 코드
CONFIRMED = "O"
MAX_TEXT = 300
NAME_LEN = (2, 20)


class InvalidSubmission(ValueError):
    pass


@dataclass(frozen=True)
class Submission:
    release_id: str
    release_title: str
    name: str
    used: tuple[str, ...]
    contacted: bool
    from_: tuple[str, ...] = ()
    count: str = ""
    first: str = ""
    origin: str = ""
    media: tuple[str, ...] = ()
    case: str = ""
    stage: str = "none"
    project_name: str = ""
    project_status: str = ""
    partner: str = ""
    company: str = ""
    transfer_status: str = ""
    amount: str = ""
    startup_name: str = ""
    startup_status: str = ""
    impact: str = ""
    release_date: str = ""  # 'YYYY-MM-DD' — 시트에서 보도자료를 날짜로 정렬·대조하려고 함께 적는다


def first_options(released: date, today: date) -> dict[str, str]:
    """배포일로 보아 있을 수 없는 '첫 연락' 구간은 숨긴다 — 배포 20일째에 '3개월 이내'는 고를 수 없다.

    구간 k는 직전 구간의 상한(일)이 지났을 때만 나온다. '1주 이내'·'기억나지 않음'은 언제나.
    """
    elapsed = (today - released).days
    out: dict[str, str] = {}
    prev_limit = 0
    for code, label in FIRST.items():
        if code == "unknown" or elapsed > prev_limit or code == "1w":
            out[code] = label
        prev_limit = FIRST_DAYS.get(code, prev_limit)
    return out


def clean_text(v: str, limit: int = MAX_TEXT) -> str:
    """앞뒤 공백 제거·길이 제한·수식 주입 차단(=,+,-,@ 로 시작하면 ' 를 붙여 글자로 저장)."""
    s = " ".join((v or "").split())[:limit]
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s


def validate(sub: Submission, released: date, today: date) -> Submission:
    """검증 통과한 정리본을 돌려준다. 고칠 점이 있으면 InvalidSubmission(사람이 읽을 문장)."""
    name = clean_text(sub.name, NAME_LEN[1])
    if len(name) < NAME_LEN[0]:
        raise InvalidSubmission("이름을 2자 이상 적어 주세요.")
    if not sub.used:
        raise InvalidSubmission("기사 활용 여부를 하나 이상 골라 주세요.")
    if "none" in sub.used and len(sub.used) > 1:
        raise InvalidSubmission("'활용한 적 없음'은 다른 활용과 함께 고를 수 없습니다.")
    if not set(sub.used) <= USED.keys():
        raise InvalidSubmission("알 수 없는 선택지가 있습니다.")
    if not sub.contacted:
        return Submission(sub.release_id, sub.release_title, name, sub.used, False, stage="none",
                          release_date=sub.release_date)
    need = [(sub.from_, "연락 주체"), (sub.count, "연락 온 곳 수"), (sub.first, "첫 연락 시기"),
            (sub.origin, "연락이 시작된 경로"), (sub.stage, "진행 단계")]
    for v, label in need:
        if not v:
            raise InvalidSubmission(f"{label}을(를) 골라 주세요.")
    if not (set(sub.from_) <= FROM.keys() and sub.count in COUNT and sub.origin in ORIGIN and sub.stage in STAGE_CHOICES):
        raise InvalidSubmission("알 수 없는 선택지가 있습니다.")
    if sub.first not in first_options(released, today):
        raise InvalidSubmission("배포일로 보아 고를 수 없는 첫 연락 시기입니다.")
    detail = {"project": [(sub.project_name, "과제명"), (sub.project_status, "과제 상태"), (sub.impact, "보도 영향")],
              "transfer": [(sub.company, "기업명"), (sub.transfer_status, "기술이전 상태"), (sub.amount, "금액 구간"),
                           (sub.impact, "보도 영향")],
              "startup": [(sub.startup_name, "창업 기업명"), (sub.startup_status, "창업 상태"), (sub.impact, "보도 영향")]}
    for v, label in detail.get(sub.stage, []):
        if not str(v).strip():
            raise InvalidSubmission(f"{label}을(를) 적어 주세요.")
    keep = sub.stage  # 고른 단계의 세부만 남긴다 — 단계를 바꿨다가 남은 다른 칸이 저장되지 않게
    return Submission(
        release_id=sub.release_id, release_title=sub.release_title, name=name, used=sub.used, contacted=True,
        from_=sub.from_, count=sub.count, first=sub.first, origin=sub.origin,
        media=tuple(clean_text(m, 40) for m in sub.media[:10] if m.strip()), case=clean_text(sub.case), stage=sub.stage,
        project_name=clean_text(sub.project_name) if keep == "project" else "",
        project_status=sub.project_status if keep == "project" else "",
        partner=clean_text(sub.partner) if keep == "project" else "",
        company=clean_text(sub.company) if keep == "transfer" else "",
        transfer_status=sub.transfer_status if keep == "transfer" else "",
        amount=sub.amount if keep == "transfer" else "",
        startup_name=clean_text(sub.startup_name) if keep == "startup" else "",
        startup_status=sub.startup_status if keep == "startup" else "",
        impact=sub.impact if keep in detail else "",
        release_date=sub.release_date,
    )


def _label(table: Mapping[str, str], code: str) -> str:
    return table.get(code, code)


def to_row(sub: Submission, now: datetime) -> list[str]:
    """SHEET_HEADER 순서의 한 줄. 선택지는 화면에 보인 한글로 적는다. '확인'·'검토 메모'는 비워 둔다(사람이 채움)."""
    def many(table: Mapping[str, str], codes: Iterable[str]) -> str:
        return ", ".join(_label(table, c) for c in codes)

    return [now.strftime("%Y-%m-%d %H:%M"), sub.release_id, clean_text(sub.release_title, 120), sub.release_date,
            sub.name, many(USED, sub.used), "있음" if sub.contacted else "없음", many(FROM, sub.from_),
            _label(COUNT, sub.count), _label(FIRST, sub.first), _label(ORIGIN, sub.origin), ", ".join(sub.media), sub.case,
            _label(STAGES, sub.stage), sub.project_name, _label(PROJECT_STATUS, sub.project_status), sub.partner,
            sub.company, _label(TRANSFER_STATUS, sub.transfer_status), _label(AMOUNT, sub.amount),
            sub.startup_name, _label(STARTUP_STATUS, sub.startup_status), _label(IMPACT, sub.impact), "", ""]


# ── 집계 (공개용) ────────────────────────────────────────────────
@dataclass(frozen=True)
class ReleaseOutcome:
    stage: str            # 확인된 응답 중 가장 멀리 간 단계, 없으면 ""
    confirmed: int        # 확인된 응답 수
    pending: int          # 확인 전 응답 수(화면에는 '확인 중 n건'만)
    stages: tuple[str, ...]  # 확인된 응답의 단계들(중복 제거, 큰 순)


def furthest(stages: Iterable[str]) -> str:
    valid = [s for s in stages if s in STAGE_RANK]
    return max(valid, key=STAGE_RANK.__getitem__) if valid else ""


def summarize(rows: Iterable[Mapping[str, object]]) -> dict[str, ReleaseOutcome]:
    """시트 행 → 보도자료별 공개 요약. 세부(기업·금액·과제명·이름)는 여기서 버린다 — 화면은 이 결과만 받는다."""
    by: dict[str, dict[str, list[str]]] = {}
    for r in rows:
        rid = str(r.get("release_id", "")).strip()
        if not rid:
            continue
        bucket = by.setdefault(rid, {"ok": [], "wait": []})
        ok = str(r.get("확인", "")).strip().upper() == CONFIRMED
        raw_stage = str(r.get("진행 단계", "")).strip()
        bucket["ok" if ok else "wait"].append(STAGE_CODE.get(raw_stage, raw_stage))
    out = {}
    for rid, b in by.items():
        uniq = sorted({s for s in b["ok"] if s in STAGE_RANK}, key=STAGE_RANK.__getitem__, reverse=True)
        out[rid] = ReleaseOutcome(stage=furthest(b["ok"]), confirmed=len(b["ok"]), pending=len(b["wait"]),
                                  stages=tuple(uniq))
    return out


# 연락 → 미팅은 한 줄로 이어지는 누적 단계다(미팅까지 갔다면 연락은 있었다).
# 후속 과제·기술이전·창업은 미팅 뒤에 갈라지는 서로 다른 갈래 — 기술이전이 창업이나 과제를 '넘어선' 것이 아니다.
# 그래서 셋은 누적하지 않고 갈래마다 따로 센다(한 보도자료에 확인된 기록이 여럿이면 여러 갈래에 들 수 있다).
BEYOND_CONTACT = frozenset({"contact", "meeting", "project", "transfer", "startup"})
BEYOND_MEETING = frozenset({"meeting", "project", "transfer", "startup"})
BRANCHES = ("project", "transfer", "startup")


def shown_stages(stages: Iterable[str]) -> tuple[str, ...]:
    """화면에 보일 단계. 갈래(후속 과제·기술이전·창업)가 확인됐으면 확인된 갈래를 모두 — 순서는 BRANCHES 고정이며 서열이 아니다.
    갈래가 없으면 연락 → 미팅 사이에서 가장 멀리 간 단계 하나(이 구간만 '가장 멀리'가 뜻을 가진다). 없으면 ().
    """
    got = set(stages)
    branches = tuple(b for b in BRANCHES if b in got)
    if branches:
        return branches
    for code in ("meeting", "contact", "none"):
        if code in got:
            return (code,)
    return ()


def funnel(summary: Mapping[str, ReleaseOutcome], release_ids: Iterable[str]) -> dict[str, int]:
    """보도자료 단위 집계.

    answered    확인된 기록이 있는 보도자료 / unanswered 확인된 기록이 없는 보도자료(미응답 ≠ 연락 없음)
    no_contact  확인된 기록이 '연락 없음'뿐인 보도자료
    contact     연락이 있었던 보도자료(연락 이상, 누적) / meeting 미팅 이상(누적)
    project·transfer·startup  갈래별 — 그 단계의 확인된 기록이 있는 보도자료. 서로 겹칠 수 있고 서로를 포함하지 않는다.
    """
    out = dict.fromkeys(("answered", "unanswered", "no_contact", "contact", "meeting", *BRANCHES), 0)
    for rid in release_ids:
        s = summary.get(rid)
        if not s or not s.stage:
            out["unanswered"] += 1
            continue
        out["answered"] += 1
        got = set(s.stages)
        if got & BEYOND_CONTACT:
            out["contact"] += 1
        else:
            out["no_contact"] += 1
        if got & BEYOND_MEETING:
            out["meeting"] += 1
        for b in BRANCHES:
            if b in got:
                out[b] += 1
    return out
