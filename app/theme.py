"""디자인 시스템 — 토큰·CSS·HTML 부품. 전부 '문자열을 돌려주는 순수 함수'(tests/test_theme.py).

방향(유튜브 학습 노트 근거)
    Grainy Blur(인스타 노트 2-1): 번진 그라데이션 2~3덩어리 + 고운 입자 — 화면용·에너지 있는 기술 주제에 맞음. 히어로에만.
    연차보고서 수법(비핸스 노트 A1): 연도 숫자 하나를 화면 높이만큼 — 제목보다 '2026'이 먼저 읽힘.
    대시보드 수법(C1): 큰 숫자 지표 → 목록 → 표, 위에서 아래로 요약→상세. 강조색 하나, 나머지는 회색 계조.

규칙
    st.markdown(unsafe_allow_html=True)에 넣는 HTML은 한 줄이어야 한다(빈 줄·들여쓰기는 마크다운이 코드블록으로 바꾼다).
    동적 텍스트는 전부 esc()를 거친다. 링크는 safe_url()로 http(s)·앱 안 경로만 허용.
"""
from __future__ import annotations

import html
from collections.abc import Iterable, Mapping, Sequence
from typing import Any
from urllib.parse import quote, urlparse

from outcomes import BRANCHES, STAGES

# ── 토큰 ─────────────────────────────────────────────────────────
BG, S1, S2 = "#070D17", "#0E1928", "#152335"
INK, INK2, MUTE = "#F2F7FC", "#C9D8E7", "#9DADC2"
ACCENT = "#79DAD4"                                    # UI 강조 하나(링크·포커스·선택)
AURORA = ("#335FD1", "#207DA8", "#24B3A1", "#80E4D1")  # 히어로 빛에만
STAGE_COLORS = {  # 데이터 색 — 의미와 1:1. 기술이전=앰버(핵심), 연락 없음은 가장 어둡게
    "transfer": "#F4BE72", "startup": "#ED98B5", "project": "#60D4B2",
    "meeting": "#83B2F8", "contact": "#A6B6C8", "none": "#627187",
}
CUM_LABELS = {"contact": "연락 있음", "meeting": "미팅 이상"}  # 누적 구간 이름 — 분석 막대와 빈 상태 범례가 같이 쓴다
APP_NAME = "KITECH 보도 성과"
CREDIT = "정재혁"  # 우측 상단 만든 사람 표기(재혁님 지시 2026-12-17)
ORG = "한국생산기술연구원 전략홍보실"

_NOISE = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'>"
          "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/>"
          "</filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.9'/></svg>")


def esc(v: object) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def safe_url(u: str) -> str:
    """http(s) 절대 주소, 앱 안 정적 파일(app/static/…), 쿼리(?…)만. 그 밖(javascript: 등)은 빈 문자열."""
    u = (u or "").strip()
    if u.startswith(("?", "app/static/")):
        return esc(u)
    p = urlparse(u)
    return esc(u) if p.scheme in ("http", "https") and p.netloc else ""


def one_line(markup: str) -> str:
    return " ".join(markup.split("\n"))


def fmt_date(d: str) -> str:
    return d.replace("-", ".") if d else ""


# ── CSS ─────────────────────────────────────────────────────────
_CSS = """
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.css');
:root{--bg:__BG__;--s1:__S1__;--s2:__S2__;--ink:__INK__;--ink2:__INK2__;--mute:__MUTE__;--accent:__ACCENT__;
--line:rgba(255,255,255,.08);--line2:rgba(255,255,255,.16);--glass:rgba(20,35,53,.55);
--a1:__A1__;--a2:__A2__;--a3:__A3__;--a4:__A4__;--r:18px;--r-s:12px;--ease:cubic-bezier(.2,.8,.2,1);
--t1:clamp(30px,4.2vw,49px);--t2:clamp(25px,3vw,31px);--t3:20px;--t4:16px;--t5:13px;}
.stApp *:not([data-testid="stIconMaterial"]):not([class*="material"]):not([class*="Material"]){
font-family:'Pretendard Variable','Pretendard',-apple-system,BlinkMacSystemFont,system-ui,'Malgun Gothic',sans-serif !important;}
html,body,.stApp{background:var(--bg) !important;color:var(--ink);word-break:keep-all;-webkit-font-smoothing:antialiased;}
/* Streamlit 마크다운 요소는 word-break:break-word를 따로 걸어 body의 keep-all을 덮는다(1.57 실측) — 요소에 직접 건다 */
.stApp p,.stApp h1,.stApp h2,.stApp h3,.stApp li,.stApp span,.stApp label,.stApp a,.stApp div.k{word-break:keep-all !important;overflow-wrap:break-word;}
.stApp::after{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.045;background-image:url("__NOISE__");}
[data-testid="stAppViewContainer"],[data-testid="stHeader"]{position:relative;z-index:1;}
[data-testid="stHeader"]{background:transparent;height:0;}
[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none;}
.block-container{max-width:1280px;padding:0 24px 96px !important;}
@media(max-width:640px){.block-container{padding:0 16px 72px !important;}}
/* Streamlit 마크다운의 링크 색·밑줄이 부품을 덮지 않게 — 부품 링크는 전부 자기 색을 쓴다 */
.stApp .nav a,.stApp a.pc,.stApp a.back,.stApp a.btn-out,.stApp a.mchip,.stApp a.art,.stApp a.brand,.stApp a.rec-link{color:inherit !important;text-decoration:none !important;}
.stApp .navl a[aria-current="page"]{color:#081421 !important;}
.stApp .art .go{color:var(--accent) !important;}
[data-testid="stMainBlockContainer"]{padding-top:12px !important;}
:focus-visible{outline:2px solid var(--accent) !important;outline-offset:3px;border-radius:6px;}
.mono{font-variant-numeric:tabular-nums;}

/* ── 상단 바 ── */
.nav{position:sticky;top:0;z-index:50;display:flex;align-items:center;justify-content:space-between;gap:16px;
padding:16px 0;margin:0 0 8px;background:linear-gradient(var(--bg) 60%,transparent);}
.brand{display:flex;align-items:center;gap:10px;min-height:44px;font-weight:700;font-size:var(--t4);letter-spacing:-.01em;}
.brand img{width:32px;height:32px;object-fit:contain;flex:none;}@media(max-width:640px){.brand img{width:26px;height:26px;}.nav .brand{gap:6px;font-size:14px;white-space:nowrap}.nav .navl a{padding:0 8px;font-size:13px;white-space:nowrap}.nav{gap:6px}@media(max-width:360px){.nav{flex-wrap:wrap}}}
.brand small{color:var(--mute);font-weight:500;font-size:var(--t5);}
.navr{display:flex;align-items:center;gap:14px;}
.credit{font-size:var(--t5);font-weight:600;letter-spacing:.02em;white-space:nowrap;color:#CFF9F6;
background:linear-gradient(90deg,#FFFFFF 0%,#A9DCF9 45%,#80E4D1 100%);-webkit-background-clip:text;background-clip:text;
-webkit-text-fill-color:transparent;filter:drop-shadow(0 0 4px color-mix(in srgb,var(--a2) 70%,transparent)) drop-shadow(0 0 10px color-mix(in srgb,var(--a3) 35%,transparent));}
.credit b{font-weight:800;}
.navl{display:flex;gap:4px;background:var(--glass);border:1px solid var(--line);border-radius:999px;padding:4px;backdrop-filter:blur(14px);}
.navl a{min-height:44px;display:inline-flex;align-items:center;padding:0 18px;border-radius:999px;color:var(--ink2);font-weight:600;font-size:15px;
transition:background .18s var(--ease),color .18s var(--ease);}
.navl a:hover{color:var(--ink);background:rgba(255,255,255,.05);}
.navl a[aria-current="page"]{background:var(--ink);color:#081421;}
@media(max-width:640px){.brand small{display:none}.navr{flex-direction:column;align-items:flex-end;gap:4px;}.credit{font-size:11px;}.navl a{padding:0 12px;font-size:14px;}}

/* ── 히어로: Grainy Blur ── */
.hero{position:relative;overflow:hidden;border-radius:28px;border:1px solid var(--line);padding:56px 48px 40px;margin:8px 0 40px;
background:radial-gradient(120% 120% at 0% 0%,#101F36 0%,var(--bg) 60%);isolation:isolate;}
.hero .glow{position:absolute;inset:-20%;z-index:-2;filter:blur(70px) saturate(1.2);opacity:.85;
background:radial-gradient(32% 40% at 78% 28%,var(--a2),transparent 70%),radial-gradient(28% 36% at 92% 70%,var(--a3),transparent 70%),
radial-gradient(30% 34% at 58% 92%,var(--a1),transparent 72%),radial-gradient(22% 26% at 30% 10%,var(--a4),transparent 70%);
animation:drift 18s ease-in-out infinite alternate;}
.hero .grain{position:absolute;inset:0;z-index:-1;opacity:.22;mix-blend-mode:overlay;background-image:url("__NOISE__");}
.hero::before{content:"";position:absolute;right:6%;top:6%;width:36%;height:66%;z-index:-1;pointer-events:none;
background:url("__EMBLEM__") center/contain no-repeat;filter:drop-shadow(0 0 12px #61DFEF45);
animation:emblem-float 9s ease-in-out infinite alternate;}
@keyframes emblem-float{from{transform:translateY(-1%)}to{transform:translateY(2%)}}
/* 목록 히어로(.lh)만 지표 3칸 — 성과 분석 히어로는 4칸(확인 대기 포함)이라 같은 규칙을 쓰면 넷째 칸이 아랫줄로 떨어진다 */
.hero.lh .kpis{grid-template-columns:repeat(3,minmax(0,1fr));}
@media(max-width:640px){.hero.lh .kpis{gap:6px;margin-top:26px}.hero.lh .kpi{padding:14px 2px;text-align:center;border-radius:12px}
.hero.lh .kpi .v{font-size:clamp(20px,6vw,29px)}.hero.lh .kpi .v small{font-size:12px;margin-left:1px}
.hero.lh .kpi .k{font-size:clamp(11px,3vw,13px)}}
.hero .kpi .k{color:var(--ink2);}
.hero:not(.lh)::before{top:8%;height:48%;width:30%;}  /* 성과 분석: 엠블럼이 지표 줄을 덮지 않게 */
@media(max-width:1000px){.hero::before{width:31%;right:4%;top:10%;height:36%}}
/* 모바일: 엠블럼을 '2026' 숫자와 겹치지 않게 오른쪽 위 모서리(기준일 칩 옆)로 */
@media(max-width:640px){.hero::before{width:56px;height:56px;right:16px;top:18px;filter:brightness(1.4)}}
@media(max-width:375px){.hero.lh .year{font-size:28vw}.hero.lh h1{font-size:7.3vw}}
@media(prefers-reduced-motion:reduce){.hero::before{animation:none;background-image:url("__STILL__");}
.pc,.pc .ph img{transition:none;}.pc:hover,.pc:hover .ph img{transform:none;}}
@keyframes drift{to{transform:translate3d(-4%,3%,0) scale(1.06);}}
@media(prefers-reduced-motion:reduce){.hero .glow{animation:none;}}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:var(--t5);font-weight:600;letter-spacing:.08em;color:var(--ink2);
text-transform:uppercase;padding:6px 12px;border:1px solid var(--line2);border-radius:999px;background:rgba(7,13,23,.35);}
.eyebrow b{width:6px;height:6px;border-radius:50%;background:var(--a4);box-shadow:0 0 10px var(--a4);}
.year{font-size:clamp(112px,21vw,272px);line-height:.82;font-weight:800;letter-spacing:-.06em;margin:8px 0 32px -6px;
background:linear-gradient(180deg,#FFFFFF 10%,rgba(255,255,255,.55) 62%,rgba(255,255,255,.08) 100%);
-webkit-background-clip:text;background-clip:text;color:transparent;}
.hero h1{font-size:var(--t1);line-height:1.2;font-weight:750;letter-spacing:-.025em;margin:0 0 12px;max-width:16em;}
.hero .lede{font-size:18px;line-height:1.7;color:var(--ink2);max-width:36em;margin:0;}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:40px;}
.kpi{background:rgba(8,19,31,.5);border:1px solid var(--line);border-radius:var(--r);padding:20px 20px 18px;backdrop-filter:blur(16px);}
.kpi .v{font-size:clamp(31px,3.6vw,44px);font-weight:750;letter-spacing:-.03em;line-height:1;}
.kpi .v small{font-size:16px;font-weight:600;color:var(--ink2);margin-left:4px;letter-spacing:0;}
.kpi .k{margin-top:10px;font-size:14px;color:var(--mute);font-weight:500;}
.kpi.hl{border-color:rgba(244,190,114,.35);background:linear-gradient(160deg,rgba(244,190,114,.12),rgba(8,19,31,.55) 55%);}
.kpi.hl .v{color:#FFD18B;}
@media(max-width:900px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr));}.hero{padding:40px 24px 28px;}}

/* ── 섹션 머리 ── */
.sh{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;margin:8px 0 16px;}
.sh h2{font-size:var(--t2);font-weight:750;letter-spacing:-.02em;margin:0;line-height:1.25;}
.sh p{margin:6px 0 0;color:var(--mute);font-size:15px;}
.count{color:var(--mute);font-size:15px;white-space:nowrap;}
.count b{color:var(--ink);font-weight:700;}

/* ── 위젯(검색·필터·셀렉트) ── */
div[data-testid="stTextInput"] div[data-baseweb="input"]{min-height:52px;align-items:center;}
div[data-testid="stTextInput"] div[data-baseweb="base-input"]{background:transparent !important;}
div[data-testid="stTextInput"] input{font-size:16px !important;color:var(--ink) !important;background:transparent !important;}
.st-key-q div[data-baseweb="input"]{min-height:56px;}
.st-key-q div[data-testid="stTextInput"] input{font-size:17px !important;padding-left:48px !important;
background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='20' height='20' fill='none' stroke='%239298AB' stroke-width='2' stroke-linecap='round'><circle cx='9' cy='9' r='6.5'/><path d='m14 14 4 4'/></svg>") !important;
background-repeat:no-repeat !important;background-position:16px 50% !important;}
div[data-testid="stTextInput"] div[data-baseweb="input"]{border:1px solid var(--line2) !important;border-radius:16px !important;background:var(--s1) !important;}
div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within{border-color:var(--accent) !important;box-shadow:0 0 0 4px rgba(121,218,212,.18);}
div[data-testid="stTextInput"] label p,div[data-testid="stSelectbox"] label p,div[data-testid="stPills"] label p{color:var(--mute) !important;font-size:14px !important;}
div[data-baseweb="select"]>div{background:var(--s1) !important;border:1px solid var(--line2) !important;border-radius:16px !important;min-height:56px;align-items:center;}
button[data-testid^="stBaseButton-pills"]{min-height:44px;border-radius:999px !important;border:1px solid var(--line2) !important;background:transparent !important;
color:var(--ink2) !important;padding:0 16px !important;transition:all .18s var(--ease);}
button[data-testid^="stBaseButton-pills"]:hover{border-color:var(--ink2) !important;color:var(--ink) !important;}
button[data-testid="stBaseButton-pillsActive"]{background:var(--ink) !important;color:#081421 !important;border-color:var(--ink) !important;}
div[data-testid="stForm"]{border:1px solid var(--line) !important;border-radius:var(--r) !important;background:var(--s1);padding:28px !important;}
button[data-testid="stBaseButton-primary"],button[data-testid="stBaseButton-primaryFormSubmit"]{min-height:52px;border-radius:14px !important;font-weight:700 !important;
font-size:16px !important;background:linear-gradient(120deg,#3456B2,#17668D 55%,#08736F) !important;border:0 !important;color:#fff !important;
box-shadow:0 10px 30px -10px rgba(32,125,168,.7);transition:transform .16s var(--ease),box-shadow .16s var(--ease);}
button[data-testid="stBaseButton-primary"]:hover,button[data-testid="stBaseButton-primaryFormSubmit"]:hover{transform:translateY(-1px);box-shadow:0 14px 34px -10px rgba(32,125,168,.85);}
button[data-testid="stBaseButton-secondary"]{min-height:44px;border-radius:12px !important;border:1px solid var(--line2) !important;background:transparent !important;}
div[data-testid="stRadio"] label,div[data-testid="stCheckbox"] label{min-height:44px;align-items:center;}
div[data-testid="stExpander"] details{border:1px solid var(--line) !important;border-radius:var(--r) !important;background:var(--s1);}
div[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:var(--r-s);overflow:hidden;}
div[data-baseweb="tab-list"]{gap:4px;border-bottom:1px solid var(--line);}
button[data-baseweb="tab"]{background:transparent !important;padding:12px 16px !important;min-height:44px;}
button[data-baseweb="tab"] p{font-size:15px !important;font-weight:600 !important;color:var(--mute);}
button[data-baseweb="tab"][aria-selected="true"] p{color:var(--ink);}
div[data-baseweb="tab-highlight"]{background:var(--accent) !important;}
div[data-baseweb="tab-border"]{display:none;}

/* ── 카드 그리드 (포토뉴스형) ── */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:20px;margin:8px 0 24px;}
.pc{position:relative;display:flex;flex-direction:column;border-radius:var(--r);overflow:hidden;background:var(--s1);border:1px solid var(--line);
transition:transform .22s var(--ease),border-color .22s var(--ease),box-shadow .22s var(--ease);}
.pc:hover{transform:translateY(-4px);border-color:rgba(121,218,212,.58);box-shadow:0 0 25px rgba(55,181,189,.12),0 24px 48px -24px rgba(0,0,0,.8),0 0 0 1px rgba(121,218,212,.12);}
.pc .ph{position:relative;aspect-ratio:16/10;overflow:hidden;background:var(--s2);}
.pc .ph img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .4s var(--ease);}
.pc:hover .ph img{transform:scale(1.04);}
.pc .ph::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 45%,rgba(7,13,23,.75));}
.pc .tag{position:absolute;left:14px;top:14px;z-index:2;}
.pc .dt{position:absolute;right:14px;bottom:12px;z-index:2;font-size:13px;font-weight:600;color:var(--ink);opacity:.92;}
.pc .bd{display:flex;flex-direction:column;gap:10px;padding:18px 20px 20px;flex:1;}
.pc h3{font-size:19px;line-height:1.45;font-weight:700;letter-spacing:-.015em;margin:0;
display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.9em;}
.pc .who{font-size:14px;color:var(--ink2);display:flex;gap:6px;align-items:center;min-height:21px;}
.pc .who svg{flex:none;opacity:.7;}
.pc .ft{margin-top:auto;display:flex;align-items:center;justify-content:space-between;gap:8px;padding-top:14px;border-top:1px solid var(--line);}
.stat{display:flex;align-items:baseline;gap:6px;}
.stat b{font-size:24px;font-weight:750;letter-spacing:-.02em;}
.stat span{font-size:13px;color:var(--mute);}
.chip{display:inline-flex;align-items:center;gap:6px;height:28px;padding:0 11px;border-radius:999px;font-size:13px;font-weight:600;
background:rgba(7,13,23,.62);border:1px solid var(--line2);color:var(--ink);backdrop-filter:blur(10px);white-space:nowrap;}
.chip.soft{background:rgba(255,255,255,.04);}
.badge{display:inline-flex;align-items:center;gap:6px;height:28px;padding:0 10px;border-radius:8px;font-size:13px;font-weight:700;white-space:nowrap;}
.badge i{width:8px;height:8px;border-radius:50%;}
.badge.wait{color:var(--mute);background:rgba(255,255,255,.04);border:1px dashed var(--line2);font-weight:600;}
.ph-fallback{width:100%;height:100%;display:flex;align-items:flex-end;padding:18px;font-size:13px;color:var(--ink2);
background:radial-gradient(60% 80% at 80% 20%,rgba(32,125,168,.45),transparent 70%),radial-gradient(60% 70% at 10% 90%,rgba(51,95,209,.4),transparent 70%),var(--s2);}

/* ── 빈 상태 ── */
.empty{text-align:center;padding:64px 24px;border:1px dashed var(--line2);border-radius:var(--r);background:rgba(255,255,255,.015);margin:8px 0 24px;}
.empty .ic{width:56px;height:56px;margin:0 auto 16px;border-radius:16px;display:grid;place-items:center;background:var(--s2);}
.empty h3{font-size:var(--t3);margin:0 0 8px;font-weight:700;}
.empty p{color:var(--mute);margin:0;font-size:15px;line-height:1.7;}

/* ── 상세 ── */
.back{display:inline-flex;align-items:center;gap:8px;min-height:44px;color:var(--ink2);font-weight:600;font-size:15px;}
.back:hover{color:var(--ink);}
.dh{position:relative;overflow:hidden;border-radius:28px;border:1px solid var(--line);margin:4px 0 32px;min-height:420px;display:flex;align-items:flex-end;isolation:isolate;}
.dh .bgimg{position:absolute;inset:0;z-index:-2;background-size:cover;background-position:center 25%;transform:scale(1.02);}
.dh::before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(180deg,rgba(7,13,23,.15) 0%,rgba(7,13,23,.55) 45%,rgba(7,13,23,.96) 100%);}
.dh .in{padding:40px 44px;width:100%;}
.dh .meta{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px;}
.dh h1{font-size:var(--t1);line-height:1.22;font-weight:780;letter-spacing:-.028em;margin:0 0 14px;max-width:22em;text-shadow:0 2px 24px rgba(0,0,0,.5);}
.dh .subs{margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:6px;}
.dh .subs li{color:var(--ink2);font-size:17px;line-height:1.6;padding-left:16px;position:relative;}
.dh .subs li::before{content:"";position:absolute;left:0;top:.72em;width:6px;height:2px;background:var(--accent);}
@media(max-width:640px){.dh{min-height:360px;border-radius:20px}.dh .in{padding:24px 20px;}}
.strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:var(--r);overflow:hidden;margin:0 0 40px;}
.strip>div{background:var(--s1);padding:18px 20px;}
.strip .v{font-size:28px;font-weight:750;letter-spacing:-.02em;line-height:1.1;}
.strip .v.sm{font-size:18px;padding-top:6px;}
.strip .k{font-size:13px;color:var(--mute);margin-top:8px;}
@media(max-width:720px){.strip{grid-template-columns:repeat(2,minmax(0,1fr));}}
.prose{max-width:68ch;}
.prose p{font-size:17px;line-height:1.85;color:var(--ink);margin:0 0 18px;}
.prose p.sub{color:var(--ink2);padding-left:18px;border-left:2px solid var(--line2);margin:-6px 0 14px;font-size:16px;}
.prose p.note{font-size:14px;color:var(--mute);margin:-8px 0 16px;}
.lbl{font-size:13px;font-weight:700;letter-spacing:.08em;color:var(--mute);text-transform:uppercase;margin:0 0 14px;}
.side{position:sticky;top:84px;display:flex;flex-direction:column;gap:16px;}
.panel{background:var(--s1);border:1px solid var(--line);border-radius:var(--r);padding:20px;}
.person{display:flex;gap:12px;align-items:center;padding:10px 0;}
.person+.person{border-top:1px solid var(--line);}
.av{width:44px;height:44px;border-radius:14px;flex:none;display:grid;place-items:center;font-weight:750;font-size:17px;color:#081421;
background:linear-gradient(135deg,var(--a4),var(--a1));}
.person b{display:block;font-size:16px;font-weight:700;}
.person span{display:block;font-size:13px;color:var(--mute);line-height:1.5;}
.btn-out{display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;border-radius:14px;border:1px solid var(--line2);font-weight:600;
font-size:15px;color:var(--ink);transition:background .18s var(--ease);}
.btn-out:hover{background:rgba(255,255,255,.05);}
.photos{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:8px 0 40px;}
.photos figure{margin:0;border-radius:var(--r-s);overflow:hidden;background:var(--s2);border:1px solid var(--line);}
.photos figure:first-child{grid-column:1/-1;}
.photos img{width:100%;display:block;max-height:520px;object-fit:cover;}
.photos figure:not(:first-child) img{aspect-ratio:4/3;object-fit:contain;background:#0A1321;}
.photos figure:last-child:nth-child(even){grid-column:1/-1;}
.photos figcaption{font-size:13px;color:var(--mute);padding:10px 14px;line-height:1.6;}
.mchips{display:flex;flex-wrap:wrap;gap:8px;}
.mchip{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 14px;border-radius:12px;border:1px solid var(--line);background:var(--s2);
font-size:14px;font-weight:600;color:var(--ink);transition:border-color .18s var(--ease),transform .18s var(--ease);}
.mchip:hover{border-color:var(--accent);transform:translateY(-1px);}
.mchip em{font-style:normal;font-size:12px;color:var(--mute);font-weight:600;}
.arts{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px;}
.art{display:flex;flex-direction:column;gap:8px;padding:16px 18px;border-radius:var(--r-s);border:1px solid var(--line);background:var(--s1);
transition:border-color .18s var(--ease),background .18s var(--ease);}
.art:hover{border-color:var(--line2);background:var(--s2);}
.art .m{display:flex;justify-content:space-between;gap:8px;font-size:13px;color:var(--mute);}
.art .m b{color:var(--ink2);font-weight:700;}
.art .t{font-size:15px;line-height:1.55;font-weight:600;color:var(--ink);}
.art .go{font-size:13px;color:var(--accent);font-weight:600;}

/* ── 성과 ── */
.oc{display:flex;flex-wrap:wrap;align-items:center;gap:10px;}
.oc-hero{border-radius:var(--r);padding:24px;border:1px solid var(--line);background:
radial-gradient(80% 140% at 100% 0%,rgba(244,190,114,.10),transparent 60%),var(--s1);margin-bottom:16px;}
.oc-hero h3{margin:0 0 6px;font-size:var(--t3);font-weight:750;}
.oc-hero p{margin:0 0 14px;color:var(--mute);font-size:15px;line-height:1.7;}
.steps{display:flex;gap:8px;flex-wrap:wrap;margin:0;padding:0;list-style:none;}
.steps li{display:flex;align-items:center;gap:8px;font-size:14px;color:var(--ink2);padding:8px 12px;border-radius:10px;background:rgba(255,255,255,.03);border:1px solid var(--line);}
.steps li i{width:8px;height:8px;border-radius:50%;}
.notice{display:flex;gap:12px;align-items:flex-start;padding:16px 18px;border-radius:var(--r-s);font-size:15px;line-height:1.65;margin:8px 0 16px;}
.notice.ok{background:rgba(96,212,178,.08);border:1px solid rgba(96,212,178,.35);}
.notice.err{background:rgba(248,113,113,.08);border:1px solid rgba(248,113,113,.4);}
.notice.info{background:rgba(121,218,212,.07);border:1px solid rgba(121,218,212,.3);}
.funnel{display:flex;flex-direction:column;gap:10px;}
.anchor{scroll-margin-top:96px;}
.rec-link{display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;border-radius:14px;font-weight:700;font-size:15px;color:var(--ink);background:rgba(121,218,212,.10);border:1px solid rgba(121,218,212,.38);transition:background .18s var(--ease);}
.rec-link:hover{background:rgba(121,218,212,.18);}
.rec-link.m-only{display:none;margin:-16px 0 24px;}
@media(max-width:640px){.rec-link.m-only{display:flex;}}
.steps .grp{gap:8px;flex-wrap:wrap;border-style:dashed;background:none;}
.steps .grp b{font-size:13px;font-weight:700;color:var(--mute);}
.steps .grp span{display:inline-flex;align-items:center;gap:6px;}
.badges{display:inline-flex;flex-wrap:wrap;gap:6px;}
.plbl{font-size:13px;font-weight:700;color:var(--mute);margin:16px 0 4px;padding-top:16px;border-top:1px solid var(--line);}
.empty .steps{justify-content:center;margin:24px 0 0;}
.empty .steps-cap{margin:24px 0 0;font-size:13px;font-weight:700;color:var(--mute);}
.steps .to{background:none;border:0;padding:8px 0;color:var(--mute);}
.fgroup+.fgroup{margin-top:24px;padding-top:24px;border-top:1px solid var(--line);}
.fgroup h3{margin:0 0 4px;font-size:16px;font-weight:700;}
.fgroup>p{margin:0 0 16px;color:var(--mute);font-size:14px;line-height:1.6;}
.branches{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;}
.branch{border:1px solid var(--line);border-radius:var(--r-s);background:rgba(255,255,255,.02);padding:16px;}
.branch .n{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:600;color:var(--ink2);}
.branch .n i{width:8px;height:8px;border-radius:50%;}
.branch .v{margin-top:8px;font-size:28px;font-weight:750;letter-spacing:-.02em;}
.branch .v small{font-size:13px;font-weight:500;color:var(--mute);margin-left:6px;}
@media(max-width:640px){.branches{grid-template-columns:1fr;}.branch{display:flex;align-items:center;justify-content:space-between;}.branch .v{margin:0;}}
.fr{display:grid;grid-template-columns:120px 1fr 64px;align-items:center;gap:12px;}
.fr .n{font-size:15px;font-weight:600;color:var(--ink2);}
.fr .bar{height:36px;border-radius:10px;background:rgba(255,255,255,.04);overflow:hidden;}
.fr .bar i{display:block;height:100%;border-radius:10px;min-width:2px;transition:width .24s var(--ease);}
.fr .c{text-align:right;font-weight:750;font-size:18px;}
.fr .c small{display:block;font-size:12px;color:var(--mute);font-weight:500;}
.foot{margin-top:72px;padding-top:24px;border-top:1px solid var(--line);color:var(--mute);font-size:13px;line-height:1.8;}
"""


def _emblem_uri(moving: bool) -> str:
    """Trace the emblem with nested curves and offset highlights."""
    green = [
        (76, 183, 137, 168, 163, 146, 177, 83, 208, -41, 387, -11, 382, 108,
         380, 175, 329, 199, 279, 207, 240, 213, 218, 243, 214, 276, 198, 208, 151, 171, 76, 183),
        (174, 165, 210, 143, 211, 89, 245, 67, 297, 29, 356, 93, 310, 134,
         288, 155, 252, 152, 228, 169, 217, 175, 212, 180, 207, 190, 196, 178, 183, 169, 174, 165),
    ]
    silver = [
        (275, 344, 211, 355, 166, 405, 177, 470, 165, 413, 149, 397, 82, 382,
         -32, 356, -11, 186, 91, 182, 158, 176, 199, 217, 210, 279, 217, 319, 242, 340, 275, 344),
        (184, 336, 170, 340, 161, 350, 155, 360, 143, 350, 120, 345, 94, 332,
         40, 314, 57, 239, 100, 239, 136, 239, 148, 267, 156, 292, 162, 311, 172, 326, 184, 336),
    ]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 -10 580 580"><defs>',
        ('<mask id="hole"><rect width="560" height="560" fill="white"/>'
         '<circle cx="449" cy="277" r="43" fill="black"/></mask></defs>'),
    ]
    for j, (shape, color) in enumerate(((silver, "#B1CDE7"), (silver, "#96C9E7"),
                                         (green, "#92F6BC"), (green, "#64C6FF"))):
        rotation = ' transform="rotate(180 280 280)"' if j % 2 else ""
        mask = ' mask="url(#hole)"' if j == 3 else ""
        parts.append(f'<g{mask}><g{rotation} fill="none" stroke="{color}">')
        for i in range(15):
            t = i / 14
            points = [f"{a + (b - a) * t:.1f}" for a, b in zip(*shape)]
            d = "M" + " ".join(points[:2]) + "C" + " ".join(points[2:]) + "Z"
            opacity = 0.86 if i == 0 else 0.58 - 0.023 * i
            parts.append(f'<path d="{d}" stroke-width="1.5" opacity="{opacity:.2f}"/>')
            if moving and i in (0, 4, 8):
                parts.append(
                    f'<path d="{d}" pathLength="100" stroke="#E4FFFC" stroke-width="2.3" '
                    f'stroke-dasharray="9 91" stroke-linecap="round" opacity=".8">'
                    f'<animate attributeName="stroke-dashoffset" from="100" to="0" '
                    f'dur="{8 + j}s" begin="-{j + i * 0.14}s" repeatCount="indefinite"/></path>'
                )
        parts.append('</g></g>')
    parts.append('<circle cx="449" cy="277" r="40" fill="none" stroke="#9DDFFF" stroke-width="2"/></svg>')
    return "data:image/svg+xml," + quote("".join(parts), safe="")


def css() -> str:
    s = _CSS.replace("__EMBLEM__", _emblem_uri(True)).replace("__STILL__", _emblem_uri(False))
    for k, v in {"__BG__": BG, "__S1__": S1, "__S2__": S2, "__INK__": INK, "__INK2__": INK2, "__MUTE__": MUTE,
                 "__ACCENT__": ACCENT, "__A1__": AURORA[0], "__A2__": AURORA[1], "__A3__": AURORA[2],
                 "__A4__": AURORA[3], "__NOISE__": _NOISE}.items():
        s = s.replace(k, v)
    return "<style>" + s + "</style>"


# ── 아이콘(선 굵기 1.8 통일) ──────────────────────────────────────
def _icon(path: str, size: int = 16) -> str:
    return (f"<svg width='{size}' height='{size}' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.8' "
            f"stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>{path}</svg>")


ICON_USER = "<circle cx='12' cy='8' r='4'/><path d='M4 21a8 8 0 0 1 16 0'/>"
ICON_ARROW_L = "<path d='M19 12H5M11 18l-6-6 6-6'/>"
ICON_EXT = "<path d='M14 4h6v6M20 4l-9 9M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5'/>"
ICON_SEARCH = "<circle cx='11' cy='11' r='7'/><path d='m20 20-3.5-3.5'/>"
ICON_SPARK = "<path d='M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M5.6 18.4l2.8-2.8M15.6 8.4l2.8-2.8'/>"


# ── 부품 ────────────────────────────────────────────────────────
def nav(active: str) -> str:
    def link(key: str, href: str, label: str) -> str:
        cur = " aria-current='page'" if key == active else ""
        return f"<a href='{href}' target='_self'{cur}>{label}</a>"
    return (f"<nav class='nav' aria-label='주 메뉴'><a class='brand' href='?' target='_self'><img src='app/static/img/emblem.webp' alt=''>{APP_NAME}"
            f"<small>· {ORG}</small></a><div class='navr'><span class='credit'>made by <b>{esc(CREDIT)}</b></span>"
            f"<div class='navl'>{link('list', '?', '보도자료')}{link('impact', '?view=impact', '성과 분석')}</div></div></nav>")


def stage_badge(stage: str) -> str:
    if stage not in STAGES:
        return ""
    c = STAGE_COLORS[stage]
    return (f"<span class='badge' style='color:{c};background:{c}1A;border:1px solid {c}55'><i style='background:{c}'></i>"
            f"{esc(STAGES[stage])}</span>")


def stage_badges(stages: Iterable[str], compact: bool = False) -> str:
    """outcomes.shown_stages() 결과를 배지로. 갈래는 나란히(서열 없음). compact면 첫 배지 + '+n'."""
    st = [s for s in stages if s in STAGES]
    if not st:
        return ""
    if compact and len(st) > 1:
        extra = ", ".join(STAGES[s] for s in st[1:])
        return (f"<span class='badges'>{stage_badge(st[0])}<span class='badge wait' title='{esc(extra)}' "
                f"aria-label='그 밖에 {esc(extra)}'>+{len(st) - 1}</span></span>")
    return "<span class='badges'>" + "".join(stage_badge(s) for s in st) + "</span>"


def pending_badge(n: int) -> str:
    return f"<span class='badge wait'>성과 확인 중 {n}건</span>" if n else ""


def hero(t: Mapping[str, int], outcomes_n: int, basis: str) -> str:
    return (
        "<section class='hero lh' aria-labelledby='hero-h'><div class='glow'></div><div class='grain'></div>"
        f"<span class='eyebrow'><b></b>보도성과 기준일 {esc(fmt_date(basis))}</span>"
        "<div class='year' aria-hidden='true'>2026</div>"
        "<h1 id='hero-h'>한국생산기술연구원 보도성과</h1>"
        "<div class='kpis'>"
        f"<div class='kpi'><div class='v mono'>{t['releases']}<small>건</small></div><div class='k'>2026년 보도자료</div></div>"
        f"<div class='kpi'><div class='v mono'>{t['articles']:,}<small>건</small></div><div class='k'>실린 기사</div></div>"
        f"<div class='kpi'><div class='v mono'>{t['media']}<small>곳</small></div><div class='k'>보도한 매체</div></div>"
        "</div></section>"
    )


def kpi(value: int, unit: str, label: str, highlight: bool = False, total: int | None = None) -> str:
    """큰 숫자 지표 한 칸. 강조(앰버)는 값이 0보다 클 때만 — 0에 강조색을 칠하지 않는다."""
    tail = f"<small>/ {total}</small>" if total is not None else f"<small>{esc(unit)}</small>"
    cls = "kpi hl" if highlight and value > 0 else "kpi"
    return f"<div class='{cls}'><div class='v mono'>{value}{tail}</div><div class='k'>{esc(label)}</div></div>"


def outcome_kpi(n: int) -> str:
    """목록 히어로 4번째 지표. 0이면 강조색만 끈다(첫 화면에서 '성과 없음'을 가장 크게 알리지 않도록).
    덧붙임 안내 문구는 재혁님 지시(2026-12-17)로 뺐다 — 다른 세 지표와 같은 모양을 유지."""
    return kpi(n, "건", "성과가 확인된 보도자료", highlight=n > 0)


def _photo(r: Mapping[str, Any], big: bool = False) -> str:
    imgs = r.get("images") or []
    if imgs:
        src = safe_url(imgs[0]["src" if big else "thumb"])
        if src:
            return f"<img src='{src}' alt='{esc(r['title'])} 대표 사진' loading='lazy' decoding='async'>"
    return f"<div class='ph-fallback'>{esc(r.get('type') or '보도자료')}</div>"


def people_line(r: Mapping[str, Any]) -> str:
    ps = r.get("researchers") or []
    if not ps:
        return ""
    names = ", ".join(p["name"] for p in ps[:3]) + (f" 외 {len(ps) - 3}명" if len(ps) > 3 else "")
    return f"{esc(names)} <span style='color:var(--mute)'>· {esc(ps[0]['dept'])}</span>"


def card(r: Mapping[str, Any], stages: Sequence[str] = (), pending: int = 0) -> str:
    who = people_line(r)
    rid = quote(str(r["id"]))
    tag = f"<span class='chip'>{esc(r['type'])}</span>" if r.get("type") and r["type"] != "분류 대기" else ""
    right = stage_badges(stages, compact=True) or pending_badge(pending)
    return (
        f"<a class='pc' href='?r={rid}' target='_self' aria-label='{esc(r['title'])} 자세히 보기'>"
        f"<div class='ph'>{_photo(r)}<div class='tag'>{tag}</div><div class='dt mono'>{esc(fmt_date(r['date']))}</div></div>"
        f"<div class='bd'><h3>{esc(r['title'])}</h3>"
        f"<div class='who'>{_icon(ICON_USER, 15) + who if who else ''}</div>"
        f"<div class='ft'><div class='stat'><b class='mono'>{r['media_count']}</b><span>매체</span>"
        f"<b class='mono' style='margin-left:10px'>{r['article_count']}</b><span>기사</span></div>{right}</div></div></a>"
    )


def grid(cards: Iterable[str]) -> str:
    return "<div class='grid'>" + "".join(cards) + "</div>"


def empty(title: str, hint: str, extra: str = "") -> str:
    """빈 상태 상자. extra(이미 안전한 HTML)는 상자 안 맨 아래에 붙는다."""
    return (f"<div class='empty' role='status'><div class='ic'>{_icon(ICON_SEARCH, 24)}</div><h3>{esc(title)}</h3>"
            f"<p>{esc(hint)}</p>{extra}</div>")


def section_head(title: str, sub: str = "", right: str = "") -> str:
    return (f"<div class='sh'><div><h2>{esc(title)}</h2>{f'<p>{esc(sub)}</p>' if sub else ''}</div>"
            f"{right}</div>")


def back_link() -> str:
    return f"<a class='back' href='?' target='_self'>{_icon(ICON_ARROW_L, 18)}전체 보도자료</a>"


def detail_header(r: Mapping[str, Any], stages: Sequence[str] = (), pending: int = 0) -> str:
    imgs = r.get("images") or []
    bg = safe_url(imgs[0]["src"]) if imgs else ""
    bg_html = (f"<div class='bgimg' style=\"background-image:url('{bg}')\"></div>" if bg else
               "<div class='bgimg' style='background:radial-gradient(60% 80% at 80% 20%,#207DA8,transparent 70%),"
               "radial-gradient(60% 70% at 10% 90%,#335FD1,transparent 70%),#152335'></div>")
    tag = f"<span class='chip'>{esc(r['type'])}</span>" if r.get("type") and r["type"] != "분류 대기" else ""
    subs = "".join(f"<li>{esc(s)}</li>" for s in r.get("subtitles") or [])
    return (f"<header class='dh'>{bg_html}<div class='in'><div class='meta'><span class='chip mono'>{esc(fmt_date(r['date']))}</span>"
            f"{tag}{stage_badges(stages) or pending_badge(pending)}</div><h1>{esc(r['title'])}</h1>"
            f"{f'<ul class=subs>{subs}</ul>' if subs else ''}</div></header>")


COUNT_WINDOW_NOTE = "배포 후 60일까지 집계"


def count_status(status: str) -> tuple[str, str]:
    """원천의 '집계 중 (D+22)'·'확정' → 열람자 말(값, 설명). 원천 값이 바뀌어도 화면 말은 여기서만 정한다."""
    s = (status or "").strip()
    if s.startswith("집계 중"):
        return "집계 중", f"기사 집계 · {COUNT_WINDOW_NOTE}"
    if s.startswith("확정"):
        return "집계 끝", "기사 집계 · 배포 후 60일 기준"
    return "—", "기사 집계"


def stat_strip(r: Mapping[str, Any]) -> str:
    value, note = count_status(str(r.get("status") or ""))
    first = fmt_date(r.get("first_article") or "") or "—"
    return (f"<div class='strip'><div><div class='v mono'>{r['media_count']}</div><div class='k'>보도한 매체</div></div>"
            f"<div><div class='v mono'>{r['article_count']}</div><div class='k'>실린 기사</div></div>"
            f"<div><div class='v sm mono'>{esc(first)}</div><div class='k'>첫 기사</div></div>"
            f"<div><div class='v sm'>{esc(value)}</div><div class='k'>{esc(note)}</div></div></div>")


def prose(blocks: Iterable[Mapping[str, str]]) -> str:
    cls = {"p": "", "sub": "sub", "note": "note"}
    out = [f"<p class='{cls.get(b['k'], '')}'>{esc(b['t'])}</p>" for b in blocks]
    return "<article class='prose'>" + "".join(out) + "</article>"


def photos(r: Mapping[str, Any]) -> str:
    imgs = [i for i in (r.get("images") or []) if safe_url(i["src"])]
    if not imgs:
        return ""
    figs = "".join(
        f"<figure><img src='{safe_url(i['src'])}' alt='{esc(i.get('caption') or r['title'])}' loading='lazy'>"
        f"<figcaption>{esc(i.get('caption') or '보도자료 첨부 이미지')}</figcaption></figure>" for i in imgs[:6])
    return f"<div class='photos'>{figs}</div>"


def _person(p: Mapping[str, str]) -> str:
    return (f"<div class='person'><div class='av'>{esc(p['name'][:1])}</div><div><b>{esc(p['name'])} "
            f"<span style='display:inline;font-weight:500'>{esc(p['role'])}</span></b>"
            f"<span>{esc(p['dept'])}</span></div></div>")


def people_panel(r: Mapping[str, Any]) -> str:
    """연구자와 문의·담당을 나눠 보인다. 문의·담당(보도자료의 관련문의 창구)은 연구자로 세지 않는다."""
    ps = r.get("researchers") or []
    contacts = r.get("contacts") or []
    if not ps:
        body = ("<p style='margin:0;color:var(--mute);font-size:14px;line-height:1.7'>기관 소식·행사 보도자료라 "
                "연구책임자를 따로 적지 않았습니다.</p>")
    else:
        body = "".join(_person(p) for p in ps)
    extra = ("<div class='plbl'>문의·담당</div>" + "".join(_person(p) for p in contacts)) if contacts else ""
    return f"<div class='panel'><div class='lbl'>연구자</div>{body}{extra}</div>"


def record_link(anchor: str = "record", mobile: bool = False) -> str:
    """성과 기록으로 바로 내려가는 버튼. mobile=True는 좁은 화면에서만 보인다(열이 쌓이면 오른쪽 패널이 본문 아래로 밀리므로)."""
    cls = "rec-link m-only" if mobile else "rec-link"
    return f"<a class='{cls}' href='#{esc(anchor)}' target='_self'>이 보도 이후 성과 기록하기 ↓</a>"


def anchor(name: str) -> str:
    return f"<div id='{esc(name)}' class='anchor'></div>"


def source_button(r: Mapping[str, Any]) -> str:
    link = safe_url(r.get("link") or "")
    if not link:
        return ("<div class='panel' style='font-size:14px;color:var(--mute);line-height:1.7'>홈페이지 게시판에 올라가지 않은 "
                "보도자료입니다. 본문은 배포한 원본(HWP)에서 옮겼습니다.</div>")
    return (f"<a class='btn-out' href='{link}' target='_blank' rel='noopener'>{_icon(ICON_EXT, 16)}"
            "홈페이지 원문 보기</a>")


def media_chips(groups: Mapping[str, Sequence[Mapping[str, str]]]) -> str:
    out = []
    for media, arts in groups.items():
        url = safe_url(arts[0]["url"])
        n = f"<em>{len(arts)}건</em>" if len(arts) > 1 else ""
        out.append(f"<a class='mchip' href='{url}' target='_blank' rel='noopener' title='{esc(arts[0]['title'])}'>"
                   f"{esc(media)}{n}</a>" if url else f"<span class='mchip'>{esc(media)}{n}</span>")
    return "<div class='mchips'>" + "".join(out) + "</div>"


def article_cards(arts: Iterable[Mapping[str, str]]) -> str:
    out = []
    for a in arts:
        url = safe_url(a["url"])
        inner = (f"<div class='m'><b>{esc(a['media'])}</b><span class='mono'>{esc(fmt_date(a['date']))}</span></div>"
                 f"<div class='t'>{esc(a['title'])}</div>")
        out.append(f"<a class='art' href='{url}' target='_blank' rel='noopener'>{inner}<span class='go'>기사 열기 ↗</span></a>"
                   if url else f"<div class='art'>{inner}</div>")
    return "<div class='arts'>" + "".join(out) + "</div>"


def stage_legend() -> str:
    """성과 분석의 빈 상태 안 한 줄 범례 — 연락 있음 → 미팅 이상(누적), 그 뒤는 세 갈래 묶음(순서 아님)."""
    def dot(c: str, label: str) -> str:
        return f"<i style='background:{STAGE_COLORS[c]}'></i>{esc(label)}"
    arrow = "<li class='to' aria-hidden='true'>→</li>"
    grp = "".join(f"<span>{dot(c, STAGES[c])}</span>" for c in BRANCHES)
    items = (f"<li>{dot('contact', CUM_LABELS['contact'])}</li>{arrow}<li>{dot('meeting', CUM_LABELS['meeting'])}</li>{arrow}"
             f"<li class='grp'><b>그 뒤 갈래</b>{grp}</li>")
    return (f"<p class='steps-cap'>이런 단계로 모입니다</p><ul class='steps' aria-label='성과 단계: 연락 있음, 미팅 이상, "
            f"그 뒤 갈래 후속 과제·기술이전·창업'>{items}</ul>")


def outcome_summary(stages: Sequence[str], confirmed: int, pending: int) -> str:
    """상세 화면 성과 칸 머리. stages는 outcomes.shown_stages() 결과. '확인한 기록만 공개' 안내는 여기 한 번만 둔다."""
    if confirmed:
        st = list(stages)
        if any(s in BRANCHES for s in st):
            note = f"확인된 기록 {confirmed}건 · 이어진 갈래"
        elif st and st[0] in ("contact", "meeting"):
            note = f"확인된 기록 {confirmed}건 중 가장 멀리 간 단계"
        else:
            note = f"확인된 기록 {confirmed}건"
        head = f"<div class='oc'>{stage_badges(st)}<span style='color:var(--mute);font-size:14px'>{note}</span></div>"
    else:
        head = "<p>아직 확인된 성과 기록이 없습니다. 이 보도 이후 연락·미팅·과제·기술이전·창업이 있었다면 아래에 남겨 주세요.</p>"
    wait = f"<p style='margin:10px 0 0'>{pending_badge(pending)}</p>" if pending else ""
    return (f"<div class='oc-hero'>{head}{wait}"
            "<p style='margin:14px 0 0;font-size:13px'>전략홍보실이 확인한 기록만 단계로 공개합니다. "
            "기업명·금액·과제명은 공개하지 않습니다.</p></div>")


def notice(kind: str, text: str) -> str:
    return f"<div class='notice {esc(kind)}' role='status'>{esc(text)}</div>"


def funnel_rows(rows: Iterable[tuple[str, str, int, int]]) -> str:
    """(라벨, 색, 값, 전체) → 가로 막대. 막대 길이는 전체 대비 비율."""
    out = []
    for label, color, v, total in rows:
        pct = (v / total * 100) if total else 0
        out.append(f"<div class='fr'><div class='n'>{esc(label)}</div><div class='bar' role='img' aria-label='{esc(label)} {v}건'>"
                   f"<i style='width:{pct:.1f}%;background:{color}'></i></div>"
                   f"<div class='c mono'>{v}<small>{pct:.0f}%</small></div></div>")
    return "<div class='funnel'>" + "".join(out) + "</div>"


def branch_tiles(items: Iterable[tuple[str, str, int, int]]) -> str:
    """(라벨, 색, 값, 전체) → 나란한 칸. 서로 포함하지 않는 갈래라 막대 깔때기로 줄 세우지 않는다."""
    out = []
    for label, color, v, total in items:
        pct = (v / total * 100) if total else 0
        out.append(f"<div class='branch'><div class='n'><i style='background:{color}'></i>{esc(label)}</div>"
                   f"<div class='v mono'>{v}<small>건 · {pct:.0f}%</small></div></div>")
    return "<div class='branches'>" + "".join(out) + "</div>"


def footer(basis: str, rule: str) -> str:
    return (f"<footer class='foot'>{esc(ORG)} · 보도성과 기준일 {esc(fmt_date(basis))}<br>{esc(rule)}<br>"
            "기자 이름·연락처는 싣지 않습니다.</footer>")
