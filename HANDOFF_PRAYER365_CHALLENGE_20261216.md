# 인수인계 — 기도365 → 챌린지 방 전송 (2026-12-16)

## 상태: 완료 · 배포 완료 · 전체 365일 전송 성공 확인(사용자 확인)

## 한 일
### 챌린지 방 (`lizhenzu/ChallengeBible`, main `becd1db`)
- `PUT /api/platform/prayers365/{MMdd}` 기도문 입력 API 추가 (R-373, `docs/concept/03` 에 기록)
  - 본문: `title` · `body` 필수, `verseRef` · `verseText` · `isReviewed` 선택. 같은 월일을 다시 넣으면 바꿈(교정 기록 유지, 샘플 표시 뗌)
  - 인증은 말씀 · 퀴즈 API 와 같음: `X-Api-Key`, `ContentApi:Key`, `ContentApi:ActorUserName`(플랫폼 관리자)
  - 코드: `src/ChallengeBible.Web/Api/ContentApi.cs`, `Services/Prayer365Service.cs`(`UpsertAsync`), 시험 `tests/.../Web/Prayer365ApiTests.cs`
  - 최소 API 에서 `Prayer365Service` 는 `[FromServices]` 로 받는다(정적 `TryParse` 가 바인더로 오인됨)

### 유년부 (`lizhenzu/YuYunBu`, main `0170ec6`)
- `Services/ContentPlatform/ContentPlatformClient.cs`: `PushPrayerAsync(Prayer365Item)` (기존 말씀 · 퀴즈 클라이언트에 추가)
- `Controllers/Prayer365Controller.cs`: `POST /Prayer365/PushToChallenge`(md) — 저장된 기도문 하루를 보냄. 권한: `CanPush` = 기도 관리자(Basic · SuperAdmin 아이디) 또는 SuperAdmin 역할. TEMP-OPEN 과 상관없이 로그인 필수
- `Views/Prayer365/Edit.cshtml`: 하루 보내기 버튼 **챌린지 방으로 보내기**("저장" 옆)
- `Views/Prayer365/Admin.cshtml`: 필터 아래 회색 상자에 **전체 챌린지 방으로 보내기** + **1월 ~ 12월** 월별 버튼 + "검수 완료한 날만" 체크박스. 날을 하루씩 차례로 호출(서버 시간 제한 때문), 치명 오류(키 · 권한)면 중단
- 보낼 수 없으면 버튼이 회색이고 이유 문구가 화면에 나옴(`ViewBag.PushBlocked`)

## 설정(양쪽 서버)
- 챌린지 방: `ContentApi:Key`(32자 이상), `ContentApi:ActorUserName`
- 유년부: 환경 변수 `CONTENT_API_KEY`(위 키와 같은 값), `appsettings` 의 `QuizPlatform:BaseUrl`(챌린지 방 주소)

## 알아둘 것
- 유년부에서 기도문을 고치면 챌린지 방에 자동 반영되지 않는다 — 그 날을 다시 보내야 한다
- 서버가 둘 보였다: `bit2001-001-site4.dtempurl.com`(최신), `bit2001-001-site3.atempurl.com`(구버전), 운영은 `www.jamsilkids.com`. 배포 대상을 확인할 것
- 스크립트 안에 서버 값(한글)을 넣을 때는 Razor `@값` 이 HTML 인코딩되어 깨진다 → `Html.Raw(JsonSerializer.Serialize(..., UnsafeRelaxedJsonEscaping))` 사용(2026-12-16 확인창 깨짐 수정)
- 챌린지 방 CLAUDE.md 의 검증자 검토 · ADR 문서는 하지 않았음(필요하면 별도 작업)
- 일괄 전송은 클라이언트가 하루씩 부르므로 화면을 닫으면 중간에 멈춘다(다시 누르면 같은 날은 덮어씀)
