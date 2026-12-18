# 2026 보도자료 성과 허브

2026년 보도자료를 포토뉴스처럼 카드로 보고, 들어가면 본문·사진·보도 매체·기사(카드·표)를 보며,
연구자가 **보도 이후 성과**(단순 연락·미팅·후속 과제·기술이전·창업)를 기록하는 Streamlit 앱.

- 누가: 전략홍보실(성과 분석) · 연구자(성과 기록) · 원내 열람자
- 성공 조건: 2026년 보도자료 전부 열람 가능 + 연구자 기록이 사람 손 거치지 않고 보도자료 id에 붙는다
- 하지 않는 것: 2025년 이전 확장, 자동 독촉, AI 성과 추정, 별도 관리자 화면(시트로 충분)

## 실행

```powershell
cd C:\Users\admin\Desktop\교육\보도자료-성과허브
python -m pip install -r requirements-dev.txt     # 처음 한 번
.\허브 실행.bat                                     # http://localhost:8612 (개발 모드: 기록은 data\outcomes_local.csv)
python -m pytest -q                                # 테스트
```

## 데이터 갱신 (보도성과 주간 갱신 뒤)

```powershell
python scripts\build_data.py        # data\releases.json 다시 만들기 → 커밋·푸시하면 앱에 반영
```

| 원천 | 쓰는 것 |
|---|---|
| `..\보도자료 성과분석\data\coverage.db` | 본문, 기사(확정 또는 사람 O만) |
| `..\보도자료 성과분석\output\hub\보도성과.csv` | 기사·매체 수, 보도유형 (허브와 같은 숫자) |
| 홈페이지 보도자료 상세 | 사진 주소 |
| `..\기관-홍보-허브\추가보도자료\*.hwp` | 홈페이지에 없는 보도자료의 본문·사진(→ `app\static\img`) |
| `data\연구자.csv` | **사람이 본문과 대조해 확정한 연구자**. `확인`=O 행만 화면에 나간다 |

`근거`가 `HWP 관련문의`뿐인 행(행사 담당·공동 문의처)은 연구자가 아니라 **문의·담당**으로 따로 보인다(`근거`에 `본문`이 있으면 연구자). 연구자.csv만 고쳤다면 `python scripts\build_data.py --roster-only`로 연구자·문의 담당만 다시 붙인다.

새 보도자료의 연구자는 빌드 후 생기는 `data\연구자_자동추출.csv`(제안)를 보고 `연구자.csv`에 옮겨 `확인`=O. 자동 추출을 그대로 공개하지 않는 이유: 외부 교수만 잡거나 소속 앞부분('AI·')을 놓친 사례가 있었다.

## 성과 기록 — 구글 시트 연결 (배포 전에 한 번)

Streamlit Cloud는 재시작하면 디스크가 지워진다. 그래서 기록은 구글 시트에 쓴다. 연결 전에는 입력 버튼이 꺼지고 "저장소 미연결" 안내가 뜬다(열람은 정상).

1. Google Cloud 콘솔 → 프로젝트 만들기 → **Google Sheets API** 사용 설정
2. 서비스 계정 만들기 → 키(JSON) 내려받기
3. 구글 시트 새로 만들기(예: `2026 보도 성과 기록`) → 공유에 서비스 계정 메일(`…@….iam.gserviceaccount.com`)을 **편집자**로 추가
4. Streamlit Cloud → 앱 → Settings → Secrets 에 붙여 넣기:
   ```toml
   outcomes_sheet_key = "시트 주소의 /d/ 와 /edit 사이 값"
   [gcp_service_account]
   type = "service_account"
   project_id = "…"
   private_key_id = "…"
   private_key = "-----BEGIN PRIVATE KEY-----\n…\n-----END PRIVATE KEY-----\n"
   client_email = "…"
   client_id = "…"
   token_uri = "https://oauth2.googleapis.com/token"
   ```
5. 앱이 시트에 `응답` 탭과 머리글을 스스로 만든다.
6. `python scripts\format_sheet.py` 한 번 — 머리글·왼쪽 3열 고정, 필터, `확인` 칸 O 드롭다운, **확인 전 기록은 옅은 노랑**(서식만, 값은 안 바꿈. 다시 돌려도 같음).
   새 답변 알림을 메일로 받으려면 시트에서 **도구 → 알림 설정 → 수정사항 알림 → 변경사항이 생기면**을 켠다.

키 JSON은 깃에 올리지 않는다(`.streamlit/secrets.toml`은 `.gitignore`).

## 기록 확인 → 공개 (전략홍보실)

- 시트 `응답` 탭의 **`확인` 칸에 O**를 적은 기록만 화면에 단계 배지로 공개된다(1분 안에 반영).
- 입력은 누구나 할 수 있으므로(2026-12-17 결정), 장난·오입력은 O를 적지 않으면 공개되지 않는다.
- 기업명·금액·과제명·이름은 화면에 나가지 않는다 — `outcomes.summarize()`가 단계만 남기고 버린다(테스트로 고정).
- 연락 → 미팅·기술상담까지는 누적으로 센다(미팅이면 연락도 있었던 것). 후속 과제·기술이전·창업은 미팅 뒤 **서로 다른 갈래**라
  서열 없이 갈래마다 따로 센다 — 한 보도자료가 여러 갈래에 들 수 있다. 기록 없는 보도자료는 '연락 없음'이 아니라 '미응답'.
- 시트 열: 제출시각 · release_id(홈페이지 보도자료 번호 — 허브와 맞물리는 열쇠) · 보도자료(제목) · 배포일 · 이름 · …
  선택지는 화면에 보인 **한글 그대로** 저장한다. 집계는 '진행 단계'를 한글·옛 코드 둘 다 읽는다.

## 문항

정본은 `..\보도자료 성과분석\data\survey\form_kit_template.html`(2026-11-02)이고 `app\outcomes.py`에 코드로 옮겼다.
바꾼 점: 진행 단계에 **창업** 추가(2026-12-17). 선택지는 문구가 아니라 코드로 저장한다.

## 구조

```
app/streamlit_app.py  화면·라우팅(?r=<id> 상세, ?view=impact 성과 분석)
app/theme.py          디자인 토큰·CSS·HTML 부품(순수 함수)
app/data.py           검색·정렬·매체 묶음
app/outcomes.py       문항 코드·검증·공개 집계
app/store.py          구글 시트 / 로컬 CSV / 미연결
scripts/build_data.py 원천 → data/releases.json
scripts/hwp.py        HWP 5.0 본문·사진 추출
```

## 배포

GitHub 저장소(비공개 권장 — 본문·사진은 공개 보도자료지만 운영 문서가 함께 있음) → Streamlit Community Cloud에서
`app/streamlit_app.py` 지정 → Secrets 입력. 잠들기 방지는 기관 홍보허브와 같은 Checkly 점검에 주소를 하나 더하면 된다.
