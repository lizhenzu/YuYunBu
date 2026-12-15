# 인수인계 — 2026년 아이 사진 다운로드 신청 (2026-12-15)

브랜치: `claude/intelligent-maxwell-6ihms6` (main 에 아직 안 합침)

## 목표 (전체 그림)
신청자에 한해, 앨범 사진 중 **그 아이가 나온 사진만 모아 ZIP 으로 이메일 전송**.

## 결정된 것
- 입구: 홈 맨 아래 카드 → `/KidPhotoRequest` (앨범 레이아웃 사용)
- 신청 자격: **누구나** (로그인 없음) — **이메일 필수**, 결과는 메일로
- 신청 1건 = **아이 1명** (이름 + 정면 사진 1장 + 이메일 + 동의)
- 대상 앨범 범위: **미정** — 지금은 **신청만 받는다**

## 끝난 것 (1단계: 접수)
| 파일 | 내용 |
|---|---|
| `SQL/KidPhotoRequest_20261215.sql` | 테이블 `dbo.KidPhotoRequest` (**배포 전 운영 DB 에 먼저 실행**) |
| `Models/KidPhoto/KidPhotoRequest.cs` | 모델 · Status: RECEIVED / DONE / CANCELED |
| `Services/KidPhoto/KidPhotoRequestService.cs` | 저장 · 목록 · 상태변경 (ADO.NET, DefaultConnection) |
| `Controllers/KidPhotoRequestController.cs` | Index(GET/POST) · Done · Admin · Photo · SetStatus |
| `Views/KidPhotoRequest/` | Index(신청) · Done(완료) · Admin(SuperAdmin 목록) |
| `Views/Shared/_Banner_HelpCards.cshtml` | 홈 맨 아래 카드 + 관리자 카드(SuperAdmin) |
| `Startup.cs` | `IKidPhotoRequestService` 등록 |

- 정면 사진 저장 위치: `ContentRoot/App_Data/KidPhotoRequests/` (wwwroot 밖 — 공개 주소 없음, 관리자 `/KidPhotoRequest/Photo/{id}` 로만 봄)
- 배포는 msdeploy `DoNotDeleteRule` 이라 App_Data 사진은 배포해도 남음
- 검증: 빌드 성공, 신청 화면 렌더링 확인. **DB 저장(POST)은 DB 없어 미검증**

## 남은 것 (다음 단계)
1. 운영 DB 에 SQL 실행 → 실제 신청 1건 넣어 보고 관리자 목록 확인
2. 대상 앨범 범위 결정 (2026년 전체 / 특정 앨범) — **사용자에게 물어볼 것**
3. 얼굴 매칭: SmarterASP 서버에선 어려움 → **관리자 PC 용 Python 도구**(face_recognition 등) 추천
   - 접수 목록 + 정면 사진 + 대상 앨범 사진 받기 → 매칭 → 아이별 ZIP
4. ZIP 전달: 이메일 첨부는 용량 문제 → **다운로드 링크(토큰)** 를 메일로 보내는 방식 추천
   - 참고: 기존 "나의 사진 받기"(`/Albums/MyPhotoPick`, `/images/MyPhotoDownLoad/{UserName}.zip`)
5. 개인정보: 보낸 뒤 정면 사진 삭제, ZIP 은 기간 뒤 삭제

## 개발 환경 메모
- .NET 9 (net9.0). 클라우드 세션에선 `apt-get install dotnet-sdk-10.0` 로 빌드 가능, 실행은 `DOTNET_ROLL_FORWARD=Major`
- 설명은 짧게 핵심만, 한국어로 (사용자 선호)
