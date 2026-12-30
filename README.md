# 쇼핑몰 DB 설계 학습 교안

쇼핑몰 하나를 요구사항 분석부터 ERD, 물리 설계, 테이블 생성까지 따라가며 설계하는 입문 교안입니다. 데이터베이스 설계를 처음 배우는 학생이 혼자서도 실습할 수 있습니다.

**웹 교안: https://sinaboro.github.io/shopping-mall-erd/** (PC·휴대폰에서 장별로 읽기, 코드 복사 단추)

- **교안 PDF:** [쇼핑몰_DB설계_학습교안.pdf](쇼핑몰_DB설계_학습교안.pdf)
- **내려받기:** 위쪽의 초록색 **Code** 버튼 → **Download ZIP**. 압축을 풀면 PDF와 `sql` 폴더가 함께 있습니다.
- **실습 환경:** ERDCloud, MySQL 8.0.16 이상, MySQL Workbench

![물리 ERD](images/16-physical-erd.png)

## 진행 순서 (권장 12시간)

| 장 | 내용 |
|---|---|
| 0장 | 과정 안내와 실습 준비 |
| 1장 | 요구사항 분석 |
| 2장 | ERD 읽는 법 |
| 3장 | 개념 설계 - 엔터티와 관계 찾기 |
| 4장 | 논리 설계 - 키, M:N, 정규화 |
| 5장 | 물리 설계 - 타입, 제약조건, 인덱스 |
| 6장 | ERDCloud로 ERD 그리기 |
| 7장 | 테이블 생성과 검증 |
| 8장 | 종합 실습 - 쇼핑몰 확장하기 |
| 부록 | 오류 해결, 용어 풀이, 문제 풀이, 테이블 정의서, 전체 SQL |

## 폴더 구성

| 경로 | 내용 |
|---|---|
| [docs/교안.md](docs/교안.md) | 교안 원고 |
| [docs/테이블정의서.md](docs/테이블정의서.md) | 테이블 10개의 컬럼과 제약조건 |
| [images/](images/) | 교안 그림 |
| [sql/](sql/) | 실습용 SQL. `00`부터 번호 순서대로 사용 |
| [tools/](tools/) | 그림, PDF, 웹 교안을 만드는 스크립트 |

## 교안 고치기

Python 3와 Chrome 또는 Edge가 필요합니다.

- **글을 고칠 때:** `docs/교안.md`를 고친 뒤 `python tools/make_pdf.py`(PDF)와 `python tools/build_site.py`(웹 교안)를 실행합니다. 웹 교안은 `docs/index.html`과 `docs/guide/`에 만들어지고, push하면 사이트가 바뀝니다.
- **강사명과 저장소 주소:** `tools/make_pdf.py` 맨 위의 `AUTHOR`, `REPO`에 적습니다.
- **컬럼을 고칠 때:** `tools/model.py`를 고친 뒤 `python tools/build.py`를 실행하면 ERD 그림, DDL, 테이블 정의서가 갱신됩니다. 교안 본문의 표와 샘플 데이터는 직접 고칩니다.
- **ERDCloud 캡처(`images/25`~`30`, `35`):** 실제 화면을 찍은 것이라 스크립트로 다시 만들지 않습니다. 화면이 바뀌면 새로 찍어 같은 이름으로 바꿉니다.
- **테이블을 추가할 때:** `tools/build.py`의 `erd` 함수에 위치와 관계선을, `ddl` 함수에 생성 순서를 넣습니다.
