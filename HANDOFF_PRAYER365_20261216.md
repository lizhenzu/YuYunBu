# 인수인계 — Prayer365 접근 권한 변경 · 복구 안내 (2026-12-16)

> 기도문 **입력 작업** 인수인계는 `HANDOFF_PRAYER365_20261204.md` (규칙 · 답변 방식). 이 문서는 **접근 권한(로그인 · 관리자)을 바꾼 이력과 복구 방법**만 다룬다.
> ⚠ **지금 운영에는 임시 조치가 켜져 있다 — 로그인하지 않은 누구나 기도문을 고칠 수 있다. 작업이 끝나면 바로 복구해야 한다.**

브랜치: 모두 `main` 에 합쳐지고 게시(Publish to SmarterASP)까지 끝남. (개발 브랜치 `claude/intelligent-maxwell-6ihms6`)

## 1. 한눈에 보기
| 단계 | 한 일 | 스위치 (`Models/Prayer365/Prayer365Models.cs`) | 지금 값 |
|---|---|---|---|
| ① 누구나 보기 | 로그인 없이 `/Prayer365?view=user` 열람 · "오늘 기도했어요" 누르기 | `StaffOnly` | **false** (원래 true) |
| ② 임시 전체 해제 | 로그인 없이 기도문 **수정 · 365일 관리판 · 참여자 목록**까지 | `OpenAccess` | **true** (새로 만든 스위치) |

## 2. 왜 이렇게 했나
- `StaffOnly = true` 는 한치호 목사님 · 출판사 **허락 전**이라 막아 둔 스위치였다 (코드 주석: "허락을 받으면 false"). 사용자가 열어 달라고 해서 false 로 바꿨다. **저작권 허락은 사용자 책임**이라고 앞 인수인계서에 적혀 있다.
- `OpenAccess` 는 사용자 요청(2026-12-16)으로 **임시**로 만든 것. 나중에 다 복구한다고 했다.

## 3. 바뀐 파일 · 위치
- `Models/Prayer365/Prayer365Models.cs` — `StaffOnly=false`, `OpenAccess=true` (둘 다 `const bool`)
- `Controllers/Prayer365Controller.cs` — `// TEMP-OPEN` 표시가 붙은 곳 (검색해서 찾는다)
  - `IsStaff` = `Cfg.OpenAccess || 관리자 계정` → 누구나 관리자처럼 취급
  - `IsRealManager` (새로 추가) — 진짜 관리자 계정만. 조회 수에서 관리자를 빼는 판단에만 쓴다 (누구나 관리자가 되어도 방문자 조회 수가 그대로 올라가게)
  - `[Authorize]` 4곳을 **주석 처리**: `Participants` · `Admin` · `Edit`(GET) · `Edit`(POST)
  - 참여자 요약 줄 · `Participants` 안의 권한 검사에 `Cfg.OpenAccess ||` 추가
- 홈 카드 · 배너(`_Banner_TodayPrayer`, `_Banner_26_Daily_Prayer`, `_Banner_Prayer365`, `PrayHome/Index`, `HomeController`)는 **고치지 않았다.** `StaffOnly` 만 읽어서 자동으로 따라간다 → 이제 로그인 안 한 사람에게도 오늘의 365 기도 제목이 보이고 "🔒 회원 미리보기" 표시는 사라진다.

## 4. 복구 방법 (순서대로)
1. `Prayer365Models.cs` 에서 `OpenAccess = false`
2. `Prayer365Controller.cs` 에서 `TEMP-OPEN` 을 검색해 **주석 처리한 `// [Authorize]` 4줄의 `//` 를 지운다**
3. 다시 "허락 전" 상태로 돌리려면 `StaffOnly = true` (로그인한 회원만 열람)
4. 빌드 → `main` 에 합쳐서 푸시 → 사용자가 게시(Publish to SmarterASP) 실행
5. 확인: 로그아웃(시크릿 창)에서 `/Prayer365/Admin` · `/Prayer365/Edit` 가 **로그인 화면으로 넘어가면** 복구 성공
- `OpenAccess` 와 `[Authorize]` 는 **둘 다** 되돌려야 한다 (하나만 되돌리면 구멍이 남는다)

## 5. 주의
- 열려 있는 동안 **주소만 알면 누구나 기도문 본문을 저장 · 덮어쓸 수 있다.** 수정 기록(`UpdatedBy`)은 로그인 안 한 사람이면 비어 있다.
- 열기 전에 `dbo.Prayer365` 를 SSMS 에서 **백업**해 두길 권했다 (사용자가 했는지는 모른다).
- 다른 기도 화면(치유 · 입시 · 부부 기도)은 건드리지 않았다.
- 검증: 빌드 성공. 로컬에 DB 가 없어 **실제 저장은 못 해 봤다.** 게시 후 동작도 사용자가 확인한 기록은 없다 → 복구 전에 한 번 확인해 달라고 할 것.

## 6. 다음 사람이 할 일
1. 사용자에게 "임시 해제를 아직 켜 둘까요?" 먼저 물어본다. 끝났다고 하면 4번대로 복구한다.
2. 기도문 입력 작업을 이어가면 `HANDOFF_PRAYER365_20261204.md` 를 읽는다.

## 7. 작업 방식 (이 사용자)
- 답은 한국어, 짧고 핵심만
- 개발 브랜치에 커밋 · 푸시 → 사용자가 "main에 합쳐서 푸시해줘" 하면 최신 `origin/main` 위에서 `--no-ff` 병합 (로컬 main 은 오래돼 있으니 `git reset --hard origin/main` 먼저) → 사용자가 게시를 직접 실행
- main 푸시는 사용자가 그때그때 명시적으로 말할 때만
