"""데이터 빌더의 순수 함수 — 본문 블록·부제·사진 설명·연구자 후보."""
import build_data as B

LINES = [
    "한국생산기술연구원", "보 도 자 료", "* 관련문의", "한국생산기술연구원 OO부문 홍길동 수석연구원 (041-589-0000 / a@kitech.re.kr)",
    "- 연속 열분해로 하루 1톤 처리", "폐플라스틱에서 윤활유 원료 얻는다", "- 기어유 베이스오일 생산 길 열어",
    "□ 생기원이 시스템을 개발했다.", "ㅇ 생기원 저탄소배출제어연구부문 신명철 수석연구원 연구팀은 성공했다고 밝혔다.",
    "표 칸에서 끊긴", "* 열분해: 무산소 고온 분해", "□ 문의 041-589-1234 로", "[참고1] 행사 계획", "□ 행사 일정표",
    "자료사진", "[사진1] 연구팀이 개발한 시스템", "[사진2] 연구팀 사진", "(좌측부터 김성주 선임연구원, 신명철 수석연구원)",
]


def test_body_blocks_structure_and_cut() -> None:
    b = B.body_blocks(LINES)
    assert [x["k"] for x in b] == ["p", "sub", "note"]
    assert b[1]["t"].endswith("표 칸에서 끊긴")       # 끊긴 줄은 앞 블록에 이어 붙임
    assert all("041-" not in x["t"] for x in b)        # 연락처 문장은 빠진다
    assert all("행사 일정표" not in x["t"] for x in b)  # 참고 이후는 본문 아님


def test_subtitles_and_captions() -> None:
    assert B.subtitles_of(LINES, "") == ["연속 열분해로 하루 1톤 처리", "기어유 베이스오일 생산 길 열어"]
    caps = B.captions(LINES)
    assert caps[1] == "연구팀이 개발한 시스템" and caps[2].startswith("연구팀 사진 (좌측부터")


def test_researcher_candidates_skip_pr_office() -> None:
    text = ("생기원 저탄소배출제어연구부문 신명철 수석연구원 연구팀은 밝혔다. 생기원 전략홍보실 정재혁 실장. "
            "한양대 고민재 교수 연구팀.")
    got = B.extract_researchers(text)
    assert [g["name"] for g in got] == ["신명철"]


def test_clean_title_strips_naver_markup() -> None:
    assert B.clean_title("<b>생기원</b> &quot;페페&quot;") == '생기원 "페페"'


def test_contact_only_rows_are_not_researchers(tmp_path) -> None:
    """근거가 'HWP 관련문의'뿐인 사람은 문의·담당 — 연구자 칸에 섞이지 않는다(행사 담당·공동 문의처)."""
    assert B.is_contact_only("HWP 관련문의") and B.is_contact_only("HWP 관련문의(행사 담당)")
    assert not B.is_contact_only("HWP 관련문의·본문") and not B.is_contact_only("본문")
    p = tmp_path / "연구자.csv"
    p.write_text("release_id,이름,소속,직함,확인,근거\n"
                 "1,신명철,저탄소배출제어연구부문,수석연구원,O,HWP 관련문의·본문\n"
                 "1,정수화,저탄소배출제어연구부문,수석연구원,O,HWP 관련문의\n"
                 "2,배건열,글로벌전략실,실장,O,HWP 관련문의(행사 담당)\n"
                 "2,미확인,부서,직함,,본문\n", encoding="utf-8-sig")
    rels = B.apply_roster([{"id": "1"}, {"id": "2"}, {"id": "3"}], B.load_roster(p))
    assert [x["name"] for x in rels[0]["researchers"]] == ["신명철"] and [x["name"] for x in rels[0]["contacts"]] == ["정수화"]
    assert rels[1]["researchers"] == [] and [x["name"] for x in rels[1]["contacts"]] == ["배건열"]
    assert rels[2] == {"id": "3", "researchers": [], "contacts": []}


def test_config_does_not_pin_port() -> None:
    """config.toml에 server.port를 두면 Streamlit Cloud에서 앱이 8501이 아닌 그 포트로 떠 'Error running app'이 난다.

    2026-12-18 첫 배포 실패 원인. 로컬 8612는 '허브 실행.bat'의 --server.port로만 준다.
    """
    import tomllib
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    cfg = tomllib.loads((root /".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert "port" not in cfg.get("server", {})
    assert "--server.port 8612" in (root / "허브 실행.bat").read_text(encoding="utf-8")

def test_keep_awake_waits_for_real_app_name() -> None:
    """깨우기 스크립트는 앱 이름이 그려져야 성공으로 본다 — 앱 이름을 바꾸면 여기서 먼저 걸린다."""
    import keep_awake as K
    import theme as T
    assert K.READY_TEXT == T.APP_NAME
    assert K.APP_URL.startswith("https://") and K.APP_URL.endswith(".streamlit.app/")