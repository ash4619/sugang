# 수강계획 도우미

대구가톨릭대학교 학생이 학과·학번을 고르고 수강내역을 넣으면 졸업까지 남은 요건, 학기별 계획과 예상 졸업 학기, 가정 시나리오(What-If)를 보여주는 PySide6 데스크톱 앱입니다. 현재 데이터: 컴퓨터공학전공 2020~2026학번 교육과정 (학번마다 교양필수·크로스리스팅 기준이 다름 — `references/SOURCES.md`).

## 실행

```bash
uv sync
uv run sugang                 # 데스크톱 앱 실행
uv run sugang-web             # 웹 버전 실행 → http://127.0.0.1:8000
uv run pytest                 # 테스트
```

처음 실행하면 학과·입학년도를 고르는 창이 뜹니다 (나중에 메뉴 **설정 > 학과·학번 변경**).

옵션: `--catalog dcu/computer_engineering/2026` (교육과정 직접 지정), `--db <파일>` (저장 위치, 기본 `user_data/sugang.db`).

학과·학번 추가: `data/<학교>/<학과>/<연도>/`에 `courses.csv`, `graduation_rules.yaml`(+ 학과 폴더에 `grade_scale.yaml`)을 넣으면 선택 목록에 나타납니다. 학번에 맞는 폴더가 없으면 그 이전 가장 최근 교육과정을 쓰고 화면에 경고합니다.

## 웹 버전

`uv run sugang-web` (옵션 `--port 8000`, 외부 접속 허용은 `--host 0.0.0.0`). 데스크톱과 같은 7개 탭을 브라우저에서 씁니다.

- 계산은 데스크톱과 같은 `services/`를 FastAPI(`src/sugang/web/app.py`)로 감싸서 합니다. 화면은 빌드 과정 없는 HTML/JS(`src/sugang/web/static/`).
- **서버는 학생 데이터를 저장하지 않습니다.** 수강내역·계획은 브라우저 localStorage에만 있고, 계산할 때마다 요청에 실어 보냅니다. [백업 내보내기/불러오기]로 JSON 파일로 옮길 수 있습니다.
- API 문서: `/api/docs`.

## 기능

| 탭 | 내용 |
|----|------|
| 홈 | 카드 3개: ① 졸업요건 진행률 ② 졸업까지 계획(예상 졸업 학기) ③ 다음 학기 계획/추천 |
| 수강내역 | 과목 추가/수정/삭제. 교육과정 과목을 고르면 과목명·학점·이수구분 자동 입력. 성적 비우면 "수강중" |
| 졸업요건 | 졸업 130 / 전공 72 / 교양필수 17학점 진행률, 교양필수 항목별 이수 여부, 미이수 전공필수, 졸업인증제 체크 |
| 학기 계획 | 졸업까지 학기별 계획. [자동 계획 생성]이 남은 전공필수·교양필수·전공선택·자유선택을 학년·개설학기·선수과목에 맞춰 배치(학기당 최대 학점 지정). 직접 추가/수정한 항목은 재생성해도 유지. 수강하게 되면 [수강내역으로 옮기기] |
| What-If | 수강중 과목 가정 성적(F 포함), 계획 과목 모두 이수, 다른 교육과정 적용 시 졸업요건·평점을 현재와 비교 |
| 성적 | 학기별 평점, 누적 평점 (재수강은 최근 성적만, P는 평점 제외) |
| 수강 추천 | **학번·학년·학기**를 골라 추천 (학번에 맞는 교육과정 사용, 실제 학기 표시 예: 2025학번 3학년 1학기 = 2027-1학기). 내 수강내역 반영 시: 미이수 전공필수 → 해당 학년 과목 → 다음 학년 선이수, 선수과목 미이수 표시. 끄면 그 학년·학기 교육과정 과목만 |

## 구조

```
data/dcu/computer_engineering/
  2020/ … 2025/                학번별 교육과정 (교육과정편람·운영기준·교양교육과정 연도별)
  2026/courses.csv            교과목 (편람 + 학부 홈페이지 대조)
  2026/graduation_rules.yaml  졸업요건
  2026/prerequisites.csv      선수과목 (⚠ 추정값)
  2027/courses.csv            신 교육과정 개편안 (미확정)
  grade_scale.yaml            성적 환산 (⚠ 4.5 만점 가정)
references/                   원본 자료와 출처 (SOURCES.md)
src/sugang/
  models/       도메인 모델
  repository/   데이터 로딩(catalog.py), 수강내역 SQLite(store.py)
  services/     enrollment · gpa · graduation · recommend · planner · whatif
  ui/           PySide6 화면
  web/          웹 버전 (FastAPI API + static/ 화면)
tests/
user_data/      개인 수강내역 (git 제외)
```

## 데이터 주의사항

- 출처와 확인일은 `references/SOURCES.md` 참고.
- `prerequisites.csv`의 선수과목 관계는 공식 자료가 없어 교육과정 순서로 추정한 값(`source=inferred`)입니다.
- `grade_scale.yaml`은 학교 규정으로 확인하지 않은 가정값(`verified: false`)입니다.
