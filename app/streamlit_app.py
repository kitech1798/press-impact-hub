"""2026 보도자료 성과 허브 — 보도자료 갤러리 · 상세(본문·사진·매체·기사) · 보도 이후 성과 기록 · 성과 분석.

    streamlit run app/streamlit_app.py --server.port 8612

화면 이동은 주소 쿼리로 한다: ?r=<보도자료 id> 상세, ?view=impact 성과 분석. 링크로 공유·북마크가 된다.
"""
from __future__ import annotations

import logging
import time
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import outcomes as O
import pandas as pd
import streamlit as st
import theme as T
from store import UNAVAILABLE, OffStore, StoreError, open_store

import data as D

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("press-impact")
KST = ZoneInfo("Asia/Seoul")
SUBMIT_COOLDOWN_S = 20  # 같은 화면에서 연달아 보내기(두 번 클릭·장난) 막기
ARTICLES_FIRST = 6  # 상세 화면에 먼저 펼쳐 두는 기사 카드 수 — 나머지는 '전체 보기'

st.set_page_config(page_title="한국생산기술연구원 2026년 보도성과", page_icon="✦", layout="wide",
                   initial_sidebar_state="collapsed")


def raw(markup: str) -> None:
    """st.html은 내용을 격리해 전역 CSS가 닿지 않는다(1.57 실측, 기관 홍보허브와 같은 이유) — markdown으로 넣는다."""
    st.markdown(T.one_line(markup), unsafe_allow_html=True)


raw(T.css())


# ── 데이터 ───────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def load_data() -> dict:
    return D.load()


@st.cache_resource
def get_store():
    try:
        return open_store(st.secrets), ""
    except StoreError as e:
        return OffStore(), str(e)
    except FileNotFoundError:  # secrets.toml이 아예 없는 로컬 실행
        return open_store({}), ""


@st.cache_data(ttl=60, show_spinner=False)
def load_summary() -> tuple[dict[str, O.ReleaseOutcome], str]:
    store, _ = get_store()
    try:
        return O.summarize(store.rows()), ""
    except StoreError as e:
        return {}, str(e)


payload = load_data()
RELEASES: list[dict] = payload["releases"]
STORE, STORE_ERR = get_store()
SUMMARY, SUMMARY_ERR = load_summary()


def outcome_of(rid: str) -> O.ReleaseOutcome:
    return SUMMARY.get(rid) or O.ReleaseOutcome("", 0, 0, ())


def shown(oc: O.ReleaseOutcome) -> tuple[str, ...]:
    """카드·머리 배지용 단계 — '연락 없음'은 배지로 띄우지 않는다."""
    return tuple(c for c in O.shown_stages(oc.stages) if c != "none")


def confirmed_count() -> int:
    """성과가 확인된 보도자료 = 연락 이상의 확인된 기록이 있는 보도자료(목록·분석 화면이 같은 숫자를 쓴다)."""
    return O.funnel(SUMMARY, [r["id"] for r in RELEASES])["contact"]


# ── 목록 ────────────────────────────────────────────────────────
def page_list() -> None:
    raw(T.nav("list"))
    raw(T.hero(D.totals(RELEASES), confirmed_count(), payload["basis"]))

    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    q = c1.text_input("보도자료 검색", key="q", placeholder="제목·연구자·매체·기사 제목으로 찾기 — 예: 배터리, 홍성우, 전자신문")
    sort = c2.selectbox("정렬", list(D.SORTS), format_func=D.SORTS.get, key="sort")
    kinds = D.kinds(RELEASES)
    kind = st.pills("보도 유형", ["전체", *kinds], default="전체", key="kind",
                    format_func=lambda k: D.KIND_LABEL.get(k, k)) or "전체"
    found = D.search(RELEASES, q, "" if kind == "전체" else kind, sort)

    raw(T.section_head("2026년 보도자료", "카드를 누르면 본문·사진·보도 기사·성과 기록을 볼 수 있습니다.",
                       f"<div class='count'><b class='mono'>{len(found)}</b> / {len(RELEASES)}건</div>"))
    if not found:
        raw(T.empty(f"‘{q}’에 맞는 보도자료가 없습니다" if q else "이 유형의 보도자료가 없습니다",
                    "띄어쓰기 없이 핵심어 하나로 다시 찾아보거나, 보도 유형을 ‘전체’로 바꿔 보세요."))
        return
    cards = []
    for r in found:
        oc = outcome_of(r["id"])
        cards.append(T.card(r, shown(oc), oc.pending))
    raw(T.grid(cards))


# ── 상세 ────────────────────────────────────────────────────────
def page_detail(rid: str) -> None:
    raw(T.nav("list"))
    r = D.by_id(RELEASES, rid)
    if r is None:
        raw(T.back_link())
        raw(T.empty("보도자료를 찾을 수 없습니다", "주소가 바뀌었거나 2026년 보도자료가 아닙니다. 전체 목록에서 다시 골라 주세요."))
        return
    oc = outcome_of(rid)
    raw(T.back_link())
    raw(T.detail_header(r, shown(oc), oc.pending))
    raw(T.record_link(mobile=True))
    raw(T.stat_strip(r))

    left, right = st.columns([7, 4], gap="large")
    with left:
        raw("<div class='lbl'>보도자료 본문</div>" + T.prose(r["body"]))
        if r["images"]:
            raw("<div class='lbl' style='margin-top:24px'>사진</div>" + T.photos(r))
    with right:
        raw("<div class='side'>" + T.people_panel(r) + T.record_link() + T.source_button(r) +
            (f"<div class='panel'><div class='lbl'>보도한 매체 {r['media_count']}곳</div>"
             f"{T.media_chips(D.media_groups(r['articles']))}"
             "<p style='margin:12px 0 0;font-size:13px;color:var(--mute)'>매체를 누르면 그 매체의 첫 기사로 이동합니다.</p></div>"
             if r["articles"] else "") + "</div>")

    raw(T.section_head(f"보도 기사 {len(r['articles'])}건", "보도자료와 맞는 것으로 판정·확인된 기사만 셉니다. 실제 보도는 이보다 많을 수 있습니다."))
    if not r["articles"]:
        raw(T.empty("아직 확인된 기사가 없습니다",
                    "배포 직후이거나 확인을 기다리는 기사만 있을 수 있습니다. 매주 월요일에 다시 집계합니다."))
    else:
        t1, t2 = st.tabs(["기사 카드", "표로 보기"])
        with t1:
            arts = r["articles"]
            raw(T.article_cards(arts[:ARTICLES_FIRST]))
            if len(arts) > ARTICLES_FIRST:  # 기사가 많아도 성과 기록까지 스크롤이 길어지지 않게
                with st.expander(f"기사 {len(arts) - ARTICLES_FIRST}건 더 — 전체 보기"):
                    raw(T.article_cards(arts[ARTICLES_FIRST:]))
        with t2:
            df = pd.DataFrame(r["articles"]).rename(columns={"date": "날짜", "media": "매체", "grade": "등급", "title": "기사 제목", "url": "링크"})
            st.dataframe(df[["날짜", "매체", "등급", "기사 제목", "링크"]], hide_index=True, width="stretch",
                         column_config={"링크": st.column_config.LinkColumn("원문", display_text="열기 ↗", width="small"),
                                        "기사 제목": st.column_config.TextColumn(width="large")})
    if r["pending"]:
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        st.caption(f"확인을 기다리는 기사 {r['pending']}건은 아직 위 숫자에 넣지 않았습니다.")

    st.markdown("<div style='height:32px'></div>", unsafe_allow_html=True)
    raw(T.anchor("record"))
    raw(T.section_head("보도 이후 성과 기록", "이 보도가 실제로 어떤 연결을 만들었는지 남겨 주세요. 연락이 없었다면 15초면 끝납니다."))
    raw(T.outcome_summary(O.shown_stages(oc.stages), oc.confirmed, oc.pending))
    outcome_form(r)


def outcome_form(r: dict) -> None:
    rid = r["id"]
    nonce = st.session_state.setdefault(f"nonce_{rid}", 0)
    k = lambda name: f"{name}_{rid}_{nonce}"
    if msg := st.session_state.pop(f"ok_{rid}", ""):
        raw(T.notice("ok", msg))
    if STORE.kind == "off":
        raw(T.notice("info", STORE_ERR or f"{UNAVAILABLE} 보도자료 열람은 그대로 됩니다."))
    elif STORE.kind == "local":
        raw(T.notice("info", "개발 모드 — 기록은 이 PC에만 저장됩니다."))

    released = date.fromisoformat(r["date"])
    today = datetime.now(KST).date()
    with st.container(border=True):
        name = st.text_input("이름", key=k("name"), max_chars=O.NAME_LEN[1], placeholder="예: 홍길동")
        used = st.pills("이 보도 기사를 직접 활용한 적이 있나요? (해당하는 것 모두)", list(O.USED), format_func=O.USED.get,
                        selection_mode="multi", key=k("used"))
        contacted = st.radio("보도 이후, 이 연구와 관련해 외부에서 연락이 왔나요?", ["no", "yes"], index=None, horizontal=True,
                             format_func={"no": "없었다", "yes": "있었다"}.get, key=k("contacted"))
        sub: dict[str, Any] = {"from_": [], "count": None, "first": None, "origin": None, "media": [], "case": "", "stage": None, "project_name": "",
                   "project_status": None, "partner": "", "company": "", "transfer_status": None, "amount": None, "startup_name": "",
                   "startup_status": None, "impact": None}
        if contacted == "yes":
            st.caption("연락이 여러 곳이면, 가장 멀리 진행된 연락 한 건을 기준으로 답해 주세요. "
                       "과제·기술이전·창업처럼 서로 다른 성과로 이어졌다면 한 건씩 따로 기록해 주세요.")
            sub["from_"] = st.pills("어디에서 연락이 왔나요? (복수)", list(O.FROM), format_func=O.FROM.get, selection_mode="multi", key=k("from"))
            a, b = st.columns(2)
            sub["count"] = a.radio("대략 몇 곳인가요?", list(O.COUNT), index=None, format_func=O.COUNT.get, key=k("count"))
            fo = O.first_options(released, today)
            sub["first"] = b.radio("보도 후 첫 연락은 언제쯤?", list(fo), index=None, format_func=fo.get, key=k("first"))
            sub["origin"] = st.radio("가장 멀리 진행된 연락은 어떻게 시작됐나요?", list(O.ORIGIN), index=None,
                                     format_func=O.ORIGIN.get, key=k("origin"))
            media_opts = ["기억나지 않음", *D.media_groups(r["articles"]).keys()]
            sub["media"] = st.multiselect("상대가 본 매체 (기억나면 · 목록에 없으면 직접 입력)", media_opts, key=k("media"),
                                          accept_new_options=True, placeholder="매체 고르기")
            sub["case"] = st.text_input("기억나는 사례 한 줄 (선택)", key=k("case"), max_chars=O.MAX_TEXT,
                                        placeholder="예: ○○기업이 기사 보고 연락 → 현장 방문 후 공동 과제 신청")
            sub["stage"] = st.radio("그 연락은 어디까지 진행됐나요?", list(O.STAGE_CHOICES), index=None,
                                    format_func=O.STAGE_CHOICES.get, key=k("stage"))
            stage = sub["stage"]
            if stage in ("project", "transfer", "startup"):
                st.caption("아래 내용은 전략홍보실 내부 집계에만 쓰고 화면에 공개하지 않습니다.")
            if stage == "project":
                sub["project_name"] = st.text_input("과제명", key=k("pn"), max_chars=O.MAX_TEXT)
                c, d = st.columns(2)
                sub["project_status"] = c.radio("과제 상태", list(O.PROJECT_STATUS), index=None, format_func=O.PROJECT_STATUS.get, key=k("ps"))
                sub["partner"] = d.text_input("함께하는 기관 (선택)", key=k("pt"), placeholder="예: ○○대학교, ㈜○○")
            elif stage == "transfer":
                sub["company"] = st.text_input("기업명", key=k("co"), max_chars=O.MAX_TEXT)
                c, d = st.columns(2)
                sub["transfer_status"] = c.radio("기술이전 상태", list(O.TRANSFER_STATUS), index=None, format_func=O.TRANSFER_STATUS.get, key=k("ts"))
                sub["amount"] = d.radio("금액 구간", list(O.AMOUNT), index=None, format_func=O.AMOUNT.get, key=k("am"))
            elif stage == "startup":
                sub["startup_name"] = st.text_input("창업 기업명 (설립 전이면 가칭)", key=k("sn"), max_chars=O.MAX_TEXT)
                sub["startup_status"] = st.radio("창업 상태", list(O.STARTUP_STATUS), index=None, horizontal=True,
                                                 format_func=O.STARTUP_STATUS.get, key=k("ss"))
            if stage in ("project", "transfer", "startup"):
                sub["impact"] = st.radio("이 성과에 보도가 얼마나 영향을 줬나요?", list(O.IMPACT), index=None,
                                         format_func=O.IMPACT.get, key=k("im"))

        sent = st.button("성과 기록 보내기", type="primary", width="stretch", disabled=STORE.kind == "off", key=k("send"))
    if not sent:
        return
    last = st.session_state.get("last_submit", 0.0)
    if time.time() - last < SUBMIT_COOLDOWN_S:
        raw(T.notice("err", "방금 보내셨습니다. 잠시 뒤 다시 보내 주세요."))
        return
    try:
        s = O.Submission(
            release_id=rid, release_title=r["title"], release_date=r["date"], name=name or "", used=tuple(used or ()), contacted=contacted == "yes",
            from_=tuple(sub["from_"] or ()), count=sub["count"] or "", first=sub["first"] or "", origin=sub["origin"] or "",
            media=tuple(sub["media"] or ()), case=sub["case"] or "", stage=sub["stage"] or ("none" if contacted == "no" else ""),
            project_name=sub["project_name"] or "", project_status=sub["project_status"] or "", partner=sub["partner"] or "",
            company=sub["company"] or "", transfer_status=sub["transfer_status"] or "", amount=sub["amount"] or "",
            startup_name=sub["startup_name"] or "", startup_status=sub["startup_status"] or "", impact=sub["impact"] or "")
        if contacted is None:  # 이름·기사 활용부터 위에서 아래 순서로 알려 준다
            O.validate(s, released, today)
            raise O.InvalidSubmission("연락이 왔는지 골라 주세요.")
        clean = O.validate(s, released, today)
        with st.spinner("저장하는 중…"):
            STORE.append(O.to_row(clean, datetime.now(KST)))
    except O.InvalidSubmission as e:
        raw(T.notice("err", str(e)))
        return
    except StoreError as e:
        raw(T.notice("err", f"{e} 적어 두신 내용은 그대로 남아 있습니다."))
        return
    log.info("성과 기록 저장 release=%s stage=%s", rid, clean.stage)
    st.session_state["last_submit"] = time.time()
    st.session_state[f"nonce_{rid}"] = nonce + 1
    st.session_state[f"ok_{rid}"] = (f"기록해 주셔서 고맙습니다. ‘{O.STAGES[clean.stage]}’ 단계로 접수했고, "
                                     "전략홍보실이 확인하면 이 화면에 반영됩니다.")
    load_summary.clear()
    st.rerun()


# ── 성과 분석 ───────────────────────────────────────────────────
def page_impact() -> None:
    raw(T.nav("impact"))
    ids = [r["id"] for r in RELEASES]
    fun = O.funnel(SUMMARY, ids)
    answered = fun["answered"]
    pend = sum(outcome_of(i).pending for i in ids)
    total = len(ids)
    raw("<section class='hero' style='padding:44px 44px 32px'><div class='glow' style='opacity:.55'></div><div class='grain'></div>"
        "<span class='eyebrow'><b></b>보도자료 단위 · 확인된 기록만</span>"
        "<h1 style='margin-top:20px'>보도는 어디까지 이어졌나</h1>"
        "<p class='lede'>연구자가 남긴 기록을 전략홍보실이 확인한 것만 셉니다. 연락·미팅은 이어지는 단계로, "
        "후속 과제·기술이전·창업은 서로 다른 갈래로 따로 셉니다. 기록이 없는 보도자료는 ‘연락 없음’이 아니라 ‘미응답’입니다.</p>"
        "<div class='kpis'>"
        + T.kpi(fun["contact"], "건", "성과가 확인된 보도자료", total=total)
        + T.kpi(fun["transfer"], "건", "기술이전으로 이어진 보도자료", highlight=True)
        + T.kpi(fun["project"], "건", "후속 과제로 이어진 보도자료")
        + T.kpi(pend, "건", "확인을 기다리는 기록")
        + "</div></section>")
    if SUMMARY_ERR:
        raw(T.notice("err", f"{SUMMARY_ERR} 잠시 뒤 새로고침해 주세요."))

    raw(T.section_head("단계별 보도자료 수", f"2026년 보도자료 {total}건 기준 · 연락·미팅은 누적, 그 뒤 세 갈래는 따로"))
    if answered == 0:
        raw(T.empty("아직 확인된 성과 기록이 없습니다",
                    "연구자가 보도자료 상세 화면에서 성과를 기록하고, 전략홍보실이 확인하면 여기에 모입니다.",
                    T.stage_legend()))
    else:
        cumulative = [(T.CUM_LABELS[c], T.STAGE_COLORS[c], fun[c], total) for c in ("contact", "meeting")]
        branches = [(O.STAGES[c], T.STAGE_COLORS[c], fun[c], total) for c in O.BRANCHES]
        raw("<div class='panel' style='padding:24px'>"
            "<div class='fgroup'><h3>연락에서 미팅까지</h3><p>미팅까지 간 보도자료는 ‘연락 있음’에도 함께 셉니다.</p>"
            + T.funnel_rows(cumulative) + "</div>"
            "<div class='fgroup'><h3>미팅 뒤 이어진 갈래</h3><p>후속 과제·기술이전·창업은 서로를 포함하지 않습니다. "
            "확인된 기록이 여럿이면 한 보도자료가 여러 갈래에 들 수 있습니다.</p>"
            + T.branch_tiles(branches) + "</div>"
            f"<p style='margin:24px 0 0;color:var(--mute);font-size:13px'>연락 없음 {fun['no_contact']}건 · "
            f"미응답 {fun['unanswered']}건 — 미응답은 연락이 없었다는 뜻이 아닙니다.</p></div>")

    st.markdown("<div style='height:32px'></div>", unsafe_allow_html=True)
    raw(T.section_head("보도자료별 성과", "보도 규모와 성과 단계를 나란히 — 매체가 많았던 보도가 실제 성과로도 이어졌는지 봅니다."))
    df = pd.DataFrame([{
        "배포일": r["date"], "보도자료": r["title"], "보도 유형": D.KIND_LABEL.get(r["type"], r["type"]), "매체": r["media_count"], "기사": r["article_count"],
        "성과 단계": " · ".join(O.STAGES[c] for c in O.shown_stages(outcome_of(r["id"]).stages)) or "미응답", "확인 대기": outcome_of(r["id"]).pending,
        "상세": f"?r={r['id']}",
    } for r in RELEASES])
    st.dataframe(df, hide_index=True, width="stretch", column_config={
        "매체": st.column_config.ProgressColumn("매체", min_value=0, max_value=int(df["매체"].max() or 1), format="%d"),
        "상세": st.column_config.LinkColumn("상세", display_text="보기 →", width="small"),
        "보도자료": st.column_config.TextColumn(width="large")})

    by_type = df.groupby("보도 유형").agg(보도자료=("보도자료", "count"), 매체_중앙값=("매체", "median"),
                                      성과_기록=("성과 단계", lambda s: int((s != "미응답").sum()))).reset_index()
    with st.expander("보도 유형별로 보기"):
        st.dataframe(by_type.rename(columns={"매체_중앙값": "매체 수 중앙값", "성과_기록": "확인된 기록 있음"}), hide_index=True, width="stretch")
    if STORE.kind == "local":  # 개발 모드에서만 — 평소 화면에는 저장소 이야기를 내지 않는다
        st.caption("개발 모드 — 성과 기록은 이 PC에만 저장됩니다.")


# ── 라우팅 ──────────────────────────────────────────────────────
qp = st.query_params
if rid := qp.get("r"):
    page_detail(str(rid))
elif qp.get("view") == "impact":
    page_impact()
else:
    page_list()
raw(T.footer(payload["basis"], D.COUNT_RULE))
