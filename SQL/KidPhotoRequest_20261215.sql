/* ==========================================================================
   KidPhotoRequest_20261215.sql
   2026년 아이 사진 다운로드 신청 — 접수 테이블
     - 누구나(로그인 없이) 아이 이름 + 정면 사진 + 이메일로 신청한다. 신청 1건 = 아이 1명.
     - 정면 사진 파일은 wwwroot 밖(App_Data/KidPhotoRequests)에 두고 FacePhotoPath 에 파일 이름만 적는다.
     - Status : RECEIVED(접수) → DONE(메일 보냄) / CANCELED(취소)
   여러 번 실행해도 안전하다(없을 때만 만든다). 새 코드를 올리기 전에 먼저 실행한다.
   ========================================================================== */
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET NOCOUNT ON;
GO

IF OBJECT_ID(N'dbo.KidPhotoRequest') IS NULL
BEGIN
    CREATE TABLE dbo.KidPhotoRequest (
        RequestId       INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_KidPhotoRequest PRIMARY KEY,
        ChildName       NVARCHAR(50)  NOT NULL,
        Email           NVARCHAR(200) NOT NULL,
        FacePhotoPath   NVARCHAR(200) NOT NULL,
        OriginalName    NVARCHAR(260) NULL,
        FileSizeBytes   BIGINT        NOT NULL CONSTRAINT DF_KidPhotoRequest_Size DEFAULT (0),
        Status          NVARCHAR(20)  NOT NULL CONSTRAINT DF_KidPhotoRequest_Status DEFAULT (N'RECEIVED'),
        RequestYear     INT           NOT NULL CONSTRAINT DF_KidPhotoRequest_Year DEFAULT (2026),
        UserName        NVARCHAR(256) NULL,   -- 로그인한 상태로 신청했으면 계정 아이디 (없어도 된다)
        IpAddress       NVARCHAR(64)  NULL,
        CreatedAt       DATETIME      NOT NULL,
        ProcessedAt     DATETIME      NULL,
        AdminMemo       NVARCHAR(500) NULL
    );
    CREATE INDEX IX_KidPhotoRequest_Status ON dbo.KidPhotoRequest (Status, CreatedAt);
END
GO
