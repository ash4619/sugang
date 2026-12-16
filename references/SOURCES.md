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
| 2025학번 이전 교육과정 | 편람에서 연도 선택 가능 — 필요 시 추가 수집 |
