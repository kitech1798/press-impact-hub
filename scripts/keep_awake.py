"""성과 허브(Streamlit Community Cloud)가 잠들지 않게 실제 브라우저로 방문한다.

왜 브라우저인가
    Community Cloud는 한동안 '보는 사람'이 없으면 앱을 재운다. curl 같은 HTTP 호출은 인증 리다이렉트에서 멈춰
    앱 세션이 생기지 않으므로 타이머가 리셋되지 않는다 — Chromium이 페이지를 끝까지 열어야 한다.
    (기관 홍보허브 scripts/keep_awake.py 와 같은 방식 — 그쪽에서 검증된 동작을 옮겼다)

어디서 돌리나
    GitHub Actions(.github/workflows/keep-awake.yml)가 3시간마다 실행한다 — PC가 꺼져 있어도 돈다.
    잠들어 있으면 'Yes, get this app back up!' 버튼을 눌러 깨우고, 앱 제목이 그려질 때까지 기다린다.

    python scripts/keep_awake.py          # 결과 한 줄 출력, 실패면 종료 코드 1(Actions가 실패로 표시·메일)
"""
from __future__ import annotations

import sys
from datetime import datetime

APP_URL = "https://kitech2026.streamlit.app/"
WAKE_TEXT = "get this app back up"   # 잠든 앱 화면의 버튼: "Yes, get this app back up!"
READY_TEXT = "KITECH 보도 성과"       # 앱이 실제로 그려졌다는 증거(내비 브랜드 = theme.APP_NAME, 테스트로 묶음)


def visit(url: str = APP_URL) -> str:
    """'awake'(이미 깨어 있음) / 'woken'(깨움) / 'fail:<이유>'."""
    from playwright.sync_api import TimeoutError as PWTimeout
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=90_000)
            page.wait_for_timeout(6_000)
            state = "awake"
            # 잠든 앱 화면은 앱 iframe 바깥(최상위 문서)에 버튼이 뜬다. 역할이 빠져도 문구로 찾는다(이중화)
            btn = page.get_by_role("button", name=WAKE_TEXT, exact=False)
            if btn.count() == 0:
                btn = page.get_by_text(WAKE_TEXT, exact=False)
            if btn.count() > 0:
                btn.first.click(timeout=10_000)
                state = "woken"
            # 앱 본문은 iframe 안에서 그려진다 — 모든 프레임에서 제목을 찾는다
            deadline = 240_000 if state == "woken" else 90_000  # 깨우면 컨테이너 부팅에 1~3분
            step = 5_000
            for _ in range(deadline // step):
                if any(f.get_by_text(READY_TEXT).count() > 0 for f in page.frames):
                    page.wait_for_timeout(5_000)  # 세션이 잡히도록 잠시 머문다
                    return state
                page.wait_for_timeout(step)
            return f"fail:{state} 후 {deadline // 1000}초 안에 앱이 그려지지 않음"
        except PWTimeout as e:
            return f"fail:시간 초과 {e.message[:80]}"
        finally:
            browser.close()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = visit()
    except Exception as e:  # noqa: BLE001 — 브라우저 실행 실패 등 무엇이든 한 줄로 남기고 실패 코드로 끝낸다
        result = f"fail:{type(e).__name__} {e}"[:200]
    print(f"{datetime.now():%Y-%m-%d %H:%M} | {APP_URL} | {result}")
    return 1 if result.startswith("fail") else 0


if __name__ == "__main__":
    sys.exit(main())
