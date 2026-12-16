# 인수인계 — 2026년 아이 사진 다운로드 신청 (2026-12-15 작성 · 12-16 갱신)

> 이 문서만 읽으면 이어서 작업할 수 있게 정리했다. (같은 날 한 **Prayer365 권한 변경**은 별개 작업 → `HANDOFF_PRAYER365_20261216.md`)

상태: **1단계(접수)까지 `main` 에 합쳐지고 운영 게시 완료.** 2단계(사진 찾기 · ZIP · 메일)는 아직 시작 전.
개발 브랜치: `claude/intelligent-maxwell-6ihms6` (main 과 같음)

## 시작하는 법
1. 이 문서를 끝까지 읽는다
2. 아래 "남은 것" 2번(대상 앨범 범위)부터 **사용자에게 하나씩 질문**한다 — 정해지지 않으면 구현하지 않는다
3. 정해진 것부터 구현 → 빌드 확인 → 개발 브랜치에 커밋 · 푸시 → 사용자가 요청하면 main 병합

## 목표 (전체 그림)
신청자에 한해, 앨범 사진 중 **그 아이가 나온 사진만 모아 ZIP 으로 이메일 전송**.

## 결정된 것
- 입구: 홈 맨 아래 카드 → `/KidPhotoRequest` (앨범 레이아웃 `_AlbumLayout` 사용)
- 관리자 목록 `/KidPhotoRequest/Admin` · 사진 보기 `/KidPhotoRequest/Photo/{id}` · 상태 변경은 **SuperAdmin 역할만**
- 신청 자격: **누구나** (로그인 없음) — **이메일 필수**, 결과는 메일로
- 신청 1건 = **아이 1명** (이름 + 정면 사진 1장 + 이메일 + 동의)
- 대상 앨범 범위: **미정** — 지금은 **신청만 받는다** (사용자가 "앨범범위는 미정, 우선 신청만 받을거야" 라고 함)
- 개인정보: 신청 때 동의 체크를 받는다. 정면 사진은 공개 폴더(wwwroot)에 두지 않는다

## 끝난 것 (1단계: 접수) — main 에 합쳐지고 게시까지 끝남 (2026-12-16)
| 파일 | 내용 |
|---|---|
| `SQL/KidPhotoRequest_20261215.sql` | 테이블 `dbo.KidPhotoRequest` — **운영 DB 에 실행 완료** |
| `Models/KidPhoto/KidPhotoRequest.cs` | 모델 · Status: RECEIVED / DONE / CANCELED |
| `Services/KidPhoto/KidPhotoRequestService.cs` | 저장 · 목록 · 상태변경 (ADO.NET, DefaultConnection) |
| `Controllers/KidPhotoRequestController.cs` | Index(GET/POST) · Done · Admin · Photo · SetStatus |
| `Views/KidPhotoRequest/` | Index(신청) · Done(완료) · Admin(SuperAdmin 목록 — **반응형 카드**, 표 아님) |
| `Views/Shared/_Banner_KidPhotoRequest.cshtml` | 홈 카드: **오렌지 그라데이션 · 아이콘 없음 · "신청하기" 버튼 오른쪽 · 높이 약 136~168px** |
| `Views/Home/Index.cshtml` | 카드를 **홈 맨 아래**(`_Banner_HelpCards` 다음, 푸터 위)에서 부름 |
| `Views/Shared/_Banner_HelpCards.cshtml` | SuperAdmin 용 "아이 사진 신청 목록" 카드만 남아 있음 |
| `Startup.cs` | `IKidPhotoRequestService` 등록 |
| `mockup_kidphoto_card.html/.png` | 색 시안 3가지(A 파랑 · B 오렌지 · C 초록) — 참고용, 사이트와 무관 |

- 정면 사진 저장 위치: `ContentRoot/App_Data/KidPhotoRequests/` (wwwroot 밖 — 공개 주소 없음, 관리자 `/KidPhotoRequest/Photo/{id}` 로만 봄)
- 배포는 msdeploy `DoNotDeleteRule` 이라 App_Data 사진은 배포해도 남음
- 운영 확인: 홈 카드 · 신청 화면 정상, 신청 1건 테스트 → 관리자 목록에 보임 (사용자 확인)
- 관리자 목록 카드화는 게시 성공까지만 확인(로그인이 필요해 화면은 사용자가 확인)
- 테스트 신청(#1 이진수 aa@ss.com)이 운영 DB 에 남아 있음 — 삭제 기능은 아직 없음(취소 상태로만 바꿀 수 있음)

## 겪은 일 (같은 실수 방지)
- 사용자가 "상단/하단" 이 섞인 문장으로 요청하면 뜻이 둘로 읽힘 → **위치를 옮기기 전에 꼭 되물을 것.** (카드가 맨 아래 → 맨 위로 잘못 올라갔다가 다시 맨 아래로 되돌림)
- 홈 전체(`/`)는 로컬에 DB 가 없어 500 → 카드만 따로 렌더링해서 확인함

## 작업 흐름 (이 사용자 방식)
1. 개발 브랜치 `claude/intelligent-maxwell-6ihms6` 에 커밋 · 푸시
2. 사용자가 "main 에 합쳐서 푸시해줘" 라고 하면 → 최신 `origin/main` 위에서 `--no-ff` 병합 후 푸시 (로컬 main 은 오래돼 있으니 `git reset --hard origin/main` 먼저)
3. 사용자가 GitHub Actions "Publish to SmarterASP" 를 직접 실행(게시)해야 운영에 반영됨 — **main 에 합쳐야만 게시에 들어감**
4. main 푸시는 사용자가 그때그때 명시적으로 허락할 때만

## 남은 것 (다음 단계)
1. (끝남) 운영 DB SQL 실행 · 신청 테스트 · 관리자 목록 확인
2. 대상 앨범 범위 결정 (2026년 전체 / 특정 앨범) — **사용자에게 물어볼 것**
3. 얼굴 매칭: SmarterASP 서버에선 어려움 → **관리자 PC 용 Python 도구**(face_recognition 등) 추천
   - 접수 목록 + 정면 사진 + 대상 앨범 사진 받기 → 매칭 → 아이별 ZIP
4. ZIP 전달: 이메일 첨부는 용량 문제 → **다운로드 링크(토큰)** 를 메일로 보내는 방식 추천
   - 참고: 기존 "나의 사진 받기"(`/Albums/MyPhotoPick`, `/images/MyPhotoDownLoad/{UserName}.zip`)
5. 개인정보: 보낸 뒤 정면 사진 삭제, ZIP 은 기간 뒤 삭제
6. 관리자 목록에 "삭제" 기능(DB 행 + 정면 사진 파일) 추가 — 테스트 신청 정리용 (사용자가 원하면)
7. 이메일 발송 방식 확인: 저장소에 `IEmailSender` 류가 있는지 먼저 찾아볼 것 (이번 세션에선 못 찾음)

## 개발 환경 메모
- .NET 9 (net9.0). 클라우드 세션에선 `apt-get install dotnet-sdk-10.0` 로 빌드 가능, 실행은 `DOTNET_ROLL_FORWARD=Major`
- 설명은 짧게 핵심만, 한국어로 (사용자 선호)
