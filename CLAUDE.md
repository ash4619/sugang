# CLAUDE.md

## 목표

**대구가톨릭대학교(DCU) 학생 누구나 쓸 수 있는 수강계획 도우미**를 만든다.
학생이 자기 학과·학번을 고르고 수강내역을 넣으면, 졸업까지 남은 요건을 보여주고 다음 학기에 무엇을 들을지 계획하도록 돕는다.

- 대상: DCU 재학생 전체 (특정 학과 전용이 아님). 지금은 컴퓨터공학전공 2020~2026학번 데이터가 있음 (학번별 폴더).
- 핵심 가치: "졸업하려면 뭘 더 들어야 하지?"에 정확하고 빠르게 답한다.
- 학교 공식 시스템(e-Advisor 졸업요건확인, AI시간표 추천)이 이미 있으므로, 그보다 **쉽고, 미리 계획해 볼 수 있고(가정 시나리오), 학과 간 비교가 되는** 쪽으로 차별화한다.

## 현재 상태

- Python 3.12 + uv. PySide6 데스크톱 앱 `uv run sugang`, 웹 버전 `uv run sugang-web`(FastAPI + 정적 HTML/JS), 테스트 `uv run pytest`.
- 웹 서버는 무상태: 학생 수강내역은 브라우저 localStorage에만 두고 요청마다 보낸다. 서버·로그에 개인 성적을 저장하지 않는다.
- 기능: 학과·학번 선택(온보딩), 홈 대시보드, 수강내역 CRUD, 졸업요건 검사, 학기별 계획·자동 계획·예상 졸업 학기, What-If(가정 성적/계획/다른 교육과정), 평점 계산, 다음 학기 추천.
- 학기 계획은 SQLite `plans` 테이블. `auto=1`은 자동 생성분(재생성 시 교체), 직접 넣은 항목은 `auto=0`.
- 구조: `src/sugang/` — `models/`(도메인), `repository/`(데이터 로딩·SQLite), `services/`(계산 로직, UI 독립), `ui/`(PySide6), `web/`(FastAPI API + `static/` 화면). 데스크톱과 웹은 같은 `services/`를 쓴다.
- 경쟁·참고 서비스 조사: `references/competitors/`.

## 데이터 원칙

- 학과 데이터는 `data/<학교>/<학과>/<교육과정연도>/` (courses.csv, graduation_rules.yaml, prerequisites.csv). 학과·학번을 늘릴 때 **코드가 아니라 데이터 폴더를 추가**한다.
- 모든 수치에는 출처를 남긴다: `references/SOURCES.md`에 URL·확인일, 원본은 `references/raw/`.
- 공식 자료로 확인 못 한 값은 숨기지 않는다: `verified: false`, `source=inferred` 등으로 표시하고 화면에도 안내한다.
- 우선순위: e-Advisor 교육과정편람(공식) > 학부 홈페이지 > 학부 챗봇 답변.
- 학교 시스템 로그인이 필요한 수집은 Orca 브라우저를 열고 **사용자가 직접 로그인**한다.

## 개인정보

- 학생 개인 수강내역·성적은 `user_data/`에만 저장한다 (git 제외).
- 포털에서 본 이름·학번·성적을 레퍼런스 파일이나 커밋에 넣지 않는다. 커밋 전 `git grep --cached`로 확인한다.
- 개발자(사용자) 본인은 컴퓨터공학전공이 아니다. 본인 포털 화면의 학과별 수치를 컴공 데이터로 쓰지 않는다.

## 작업 규칙

- 계산 로직은 `services/`에 두고 pytest로 검증한다. UI 테스트는 offscreen(`QT_QPA_PLATFORM=offscreen`)으로 돌린다 — 테스트 중 실제 창을 띄우지 않는다.
- `python -m sugang`이나 `import sugang.__main__`은 앱 창을 띄운다. 검증 목적이면 offscreen으로 실행한다.
- Windows 콘솔은 cp949라 한글 출력이 깨질 수 있다: `PYTHONIOENCODING=utf-8`을 붙이거나 파일로 저장해 읽는다.
