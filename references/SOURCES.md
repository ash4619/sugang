# 레퍼런스 출처 — 대구가톨릭대학교 컴퓨터소프트웨어학부(현 컴퓨터인공지능학부) 컴퓨터공학전공

확인일: 2026-12-16. 공식 자료(교육과정편람, e-Advisor)를 우선하고, 학부 홈페이지는 교차 확인용으로 사용.

## 공식 자료 (e-Advisor 교육과정편람, 2026학번)
| 자료 | 위치 | 원본 (`raw/`) | 반영 |
|------|------|---------------|------|
| 컴퓨터공학전공 편람: 졸업 130 / 교양필수 17 / 전공 72, 전공 교과목표 (전필 10, 전선 61, 교직 8) | e-Advisor → 수업/성적 → 교육과정 → 교육과정편람 → 2026 → 소프트웨어융합대학 → 컴퓨터소프트웨어학부 → 컴퓨터공학전공 | `eadvisor_handbook_2026_computer_engineering.md` | `2026/courses.csv`, `2026/graduation_rules.yaml` |
| 컴퓨터소프트웨어학부 공통 교과목 (전필 14, 전선 2) | 같은 메뉴 → 컴퓨터소프트웨어학부 | `eadvisor_handbook_2026_computer_software_school.md` | `2026/courses.csv` (`scope=school_common`) |
| 교양교육과정(2026) — 교양필수 영역·과목·학점 | https://blue.cu.ac.kr/DCU_Edu/form/SUE/STATIC/CURRICULUM/교양교육과정(2026).hwp | `hwp/교양교육과정(2026).hwp`, `.extracted.txt` | `graduation_rules.yaml` → `general_education_required` |
| 교육과정편성및운영기준(2026) — 학과별 이수학점 기준표, 크로스리스팅 21학점, 복수전공 39 | https://blue.cu.ac.kr/DCU_Edu/form/SUE/STATIC/CURRICULUM/교육과정편성및운영기준(2026).hwp | `hwp/교육과정편성및운영기준(2026).hwp`, `.extracted.txt` | `graduation_rules.yaml` → `credits` |

## 학부 홈페이지 (com.cu.ac.kr)
| 자료 | URL | 원본 | 반영 |
|------|-----|------|------|
| 교과목 대장 — 2026학번 이전 | https://com.cu.ac.kr/curriculum?year=2026 | `com_curriculum_table_2026_and_before.json` | `2026/courses.csv` (학년·학기·수업방식·시수) |
| 교과목 대장 — 2027학번 **개편안(미확정)** | https://com.cu.ac.kr/curriculum | `com_curriculum_table_2027_draft.json` | `2027/courses.csv` |
| 졸업인증제 요건 | https://com.cu.ac.kr/academics#graduation | `com_academics.md` | `graduation_rules.yaml` → `certification` |
| 졸업예정자 학과지정요건 서류 공지 | https://com.cu.ac.kr/notices/0c6f21fc-b57d-40dd-a265-fdacbba67623 | `com_notice_grad_dept_requirements_2027-02.md` | 참고 |
| 전공·트랙 안내 | https://com.cu.ac.kr/majors | `com_majors.md` | 추천 기능 트랙 참고 |
| COMi 챗봇 답변 (졸업 130/전공 72) | — | `com_comi_answer_grad_credits_2026-12-16.md` | 편람으로 재확인됨 |

## 대조 결과
- 편람(48과목)과 학부 사이트(50과목)의 과목코드·이수구분·학점이 일치함. 차이:
  - `110573 파이썬프로그래밍`: 편람에서는 AI빅데이터공학과 **크로스리스팅** 과목 (`scope=cross_listed`).
  - `114136 소프트웨어기초(수학/정보)`: 편람(2026) 미수록 (`in_handbook_2026=N`).
  - 자기학습설계(Ⅰ)(Ⅱ)의 학기 표기만 다름 (편람 `1,2`).
- 전공 교과목 합계(편람): 학부공통 전필 14 + 전선 2, 전공 전필 10 + 전선 61, 교직 8.

## 아직 확인하지 못한 항목
| 항목 | 상태 |
|------|------|
| 성적 환산표 (A+=4.5 등) | ⚠ 4.5 만점 가정값 (`grade_scale.yaml`, `verified: false`) — 학칙/학사운영규정 필요 |
| 선수과목 관계 | ❌ 공식 자료 없음 → 학년·학기 순서로 추정 예정 (편람 "교과목 로드맵"은 미확인) |
| AI·SW 학과선정 과목 (2020~2024학번) | ⚠ 학과가 지정한 1과목이 무엇인지 공개 자료에 없음 → 학생이 교양필수 항목을 직접 선택 |
| 균형교양 타계열 영역 중복 (2020~2021학번) | ⚠ '서로 다른 2개 영역' 조건은 앱이 검사하지 않음 |

## 2020~2025학번 교육과정 (확인일 2026-12-17)

교육과정편람은 로그인 없이 열리는 공개 팝업 페이지에서 수집했다 (`YEAR` = 입학년도, `CSE=10314` 컴퓨터공학전공 · `CSE=10313` 컴퓨터소프트웨어학부).
교육과정편성및운영기준·교양교육과정 HWP는 2026과 같은 경로의 연도별 파일.

| 자료 | 위치 | 원본 (`raw/`) | 반영 |
|------|------|---------------|------|
| 교육과정편람 (연도별) — 전공·학부공통 교과목표, CROSS-LISTING 표 | https://blue.cu.ac.kr/DCU_Edu/SCH/Action/BZ_SUE145R01.do?SYS=SCH&SUBSYS=SUE&YEAR={연도}&SEQ={번호}&CSE=10314&VIEW_YN=N&DCU_POPUP=Y | `handbook/eadvisor_handbook_{연도}_*.txt` (2020~2026) | `{연도}/courses.csv` |
| 교육과정편성및운영기준(연도) — 학과별 이수학점 기준표, 크로스리스팅 인정 한도 | https://blue.cu.ac.kr/DCU_Edu/form/SUE/STATIC/CURRICULUM/교육과정편성및운영기준({연도}).hwp | `hwp/교육과정편성및운영기준({연도}).hwp`, `.extracted.txt` | `{연도}/graduation_rules.yaml` → `credits` |
| 교양교육과정(연도) — 영역별 이수기준, 계열필수·균형교양 과목 | https://blue.cu.ac.kr/DCU_Edu/form/SUE/STATIC/CURRICULUM/교양교육과정({연도}).hwp | `hwp/교양교육과정({연도}).hwp`, `.extracted.txt` | `{연도}/graduation_rules.yaml` → `general_education_required` |

### 학번별 차이 (컴퓨터공학전공, 단수전공)
| 학번 | 졸업 | 전공 | 교양필수 | 교양필수 구성 | 크로스리스팅 인정 |
|------|------|------|----------|---------------|-------------------|
| 2020~2021 | 130 | 72 | 24 | 가톨릭사상2·참삶의길2·인성캠프1, 외국어4, 독서와토론3, 소프트웨어(공통2·자연공학계열2·학과선정2), 균형교양(소속계열2·타계열 2개 영역 4) | 12학점 |
| 2022~2024 | 130 | 72 | 25 | 위 + 글쓰기와말하기2, 독서와토론 2학점, AI·SW, 균형교양(자연공학 '이해와탐구'2·인문사회2·예체능2) | 2022: 12학점, 2023~: 21학점 |
| 2025 | 130 | 72 | 17 | 참삶의길I·II, 인성캠프, 외국어4, 독서와토론2, AI·SW 6 (문제해결과 컴퓨팅적사고) — 2026과 같은 구조 | 21학점 |

- 2025 교과목은 2026과 과목코드·학점·학년·학기가 모두 같다.
- 편람 파서는 2026 편람을 기존 `2026/courses.csv`와 대조해 50과목이 일치함을 확인한 뒤 사용했다.
- 2020~2024 학과 편람 본문에는 "교양 25학점 이상(… 교양선택필수 4학점 등)"이라고 적혀 있으나, 대학 기준표(교육과정편성및운영기준)와 다르다. 2019학번부터 적용되다 2022년에 폐지된 '교양이수 상하한제'(교양 최소 25학점) 문구로 보인다. 앱은 대학 기준표를 따르고, 이 차이를 화면 안내(`notes`)로 보여준다.
- 크로스리스팅 과목(타 학과 개설)은 `scope=cross_listed`로 넣어 전공학점 인정(한도 적용)에만 쓰고, 추천·자동 계획에서는 뺀다.
- 선수과목(`prerequisites.csv`)은 2026 추정값 중 해당 연도에 양쪽 과목이 모두 있는 것만 복사 (`source=inferred`).

### 교양필수 외국어 (2020~2026학번 공통, 확인일 2026-12-17)
- 출처: 교양교육과정(각 연도) 【기초교양-외국어(22과목)】 표 — `raw/hwp/교양교육과정({연도}).extracted.txt`. 22과목 목록·학점·개설학기가 7개 연도 모두 같다.
- 1학기: 실용영어 I(말하기)·I(회화) 초/중/고급 각 1학점, 실용중국어·일본어·러시아어·스페인어·한국어 I 각 2학점.
- 2학기: 같은 과목의 II.
- 동일 외국어로 4학점 → `graduation_rules.yaml`의 `foreign_lang`에 `offered`(과목 목록)와 `steps`(1학기 I 2학점 → 2학기 II 2학점)로 반영. 자동 계획은 이 순서를 따른다.
- '동일 외국어' 조건(영어와 중국어를 섞으면 안 됨)은 앱이 검사하지 않는다.
