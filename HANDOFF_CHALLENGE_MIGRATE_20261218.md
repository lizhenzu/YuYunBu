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
- 여러 번 눌러도 같다(같은 아이디는 바꿔 넣음). 중간에 멈추면 다시 누르면 처음부터 다시 보낸다
- 챌린지에 없는 역할 코드(예: T1007)는 미리 보기에 「건너뜀」으로 보이고 챌린지가 건너뛴다
