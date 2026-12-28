# 인수인계 — 챌린지 방으로 계정 이관 버튼 (2026-12-18)

## 한 일
- 아바타를 누르면 나오는 정보 관리 화면, 「사이트 운영 · 점검」 맨 아래 **챌린지 방으로 이관**(SuperAdmin 만): `/ChallengeMigrate`
  - 미리 보기: 유년부 · 초등부 · 부서 미정 · 관리자 수, 묶음별 명단(이름 · 아이디 · 역할 · 학년)
  - [챌린지 방으로 이관]: 25명씩 차례로 `POST /ChallengeMigrate/Send` 가 챌린지 `POST /api/platform/import/yuyunbu`
- 코드: `Controllers/ChallengeMigrateController.cs`, `Services/ChallengeMigrate/ChallengeMigrateService.cs`(예전 DB 는 읽기만), `Views/ChallengeMigrate/Index.cshtml`, `ContentPlatformClient.PushAccountsAsync`
- 나누기 규칙 · 챌린지 쪽 설계는 챌린지 저장소 `docs/design/0156-유년부-계정-이관-버튼.md`(R-394)

## 설정
- 기존 콘텐츠 보내기와 같다: 환경 변수 `CONTENT_API_KEY`, `appsettings` 의 `QuizPlatform:BaseUrl`

## 알아둘 것
- 여러 번 눌러도 같다(2026-12-28부터: 이미 있는 아이디는 그대로 두고 빈 전화번호만 채움). 중간에 멈추면 다시 누르면 처음부터 다시 보낸다
- 챌린지에 없는 역할 코드(예: T1007)는 미리 보기에 「건너뜀」으로 보이고 챌린지가 건너뛴다

## 통독 실적 반영 (2026-12-25)
- 화면: 정보 관리 › 사이트 운영 · 점검 › 「통독 실적 반영」(`/ChallengeMigrate/Reading`, SuperAdmin). 누르는 그때의 통독 기록(몇 독 · 어디까지)을 챌린지에 넣는다. 챌린지에 있던 그 사람의 통독 기록은 바뀐다. 여러 번 눌러도 같다.
- 코드: `Services/ChallengeMigrate/ChallengeReadingService.cs` · `Views/ChallengeMigrate/Reading.cshtml`. 예전 DB 는 읽기만 하고, 이 사이트에서 실행할 SQL 은 없다.
- 설정은 계정 이관과 같다(`QuizPlatform:BaseUrl` · `CONTENT_API_KEY`).
- 먼저 할 일: 챌린지에 `migrate-reading-import-site.sql` 실행, 그다음 챌린지 게시, 그다음 이 사이트 게시. 자세한 것은 챌린지 ADR 0169.
