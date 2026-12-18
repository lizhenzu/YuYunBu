-- ════════════════════════════════════════════════════════════════
--  2026-12-18 : 쉬운 글 개선 전 원문을 dbo.Prayer365.BodyOriginal 로 옮기고 백업 표(dbo.Prayer365_bak_20261215)를 지운다
--   · 옮기는 것은 Body(개선 전 본문)뿐 — 제목 · 구절 · 소제목은 개선 때 바꾸지 않았으므로 현재 값을 그대로 쓴다
--   · 여러 번 실행해도 안전 (이미 옮긴 줄은 건드리지 않는다)
--   · DROP 은 "백업 표의 모든 줄이 BodyOriginal 에 그대로 옮겨졌을 때만" 실행한다. 하나라도 다르면 지우지 않고 알려 준다
--   · SSMS 에서 위에서부터 한 번에 실행 (GO 로 나뉜 4덩이)
-- ════════════════════════════════════════════════════════════════

-- ① 실행 전 확인 (읽기만) ─ 줄 수 · 백업에만 있는 날 · 제목/구절이 달라진 날
IF OBJECT_ID(N'dbo.Prayer365_bak_20261215', N'U') IS NULL
    PRINT N'※ 백업 표가 없습니다 (이미 지웠거나 만들지 않음). ②~④ 는 건너뜁니다.';
ELSE
BEGIN
    SELECT (SELECT COUNT(*) FROM dbo.Prayer365)               AS 현재_줄수,
           (SELECT COUNT(*) FROM dbo.Prayer365_bak_20261215)  AS 백업_줄수;
    SELECT b.MonthDay AS 백업에만_있는_날
      FROM dbo.Prayer365_bak_20261215 b
     WHERE NOT EXISTS (SELECT 1 FROM dbo.Prayer365 t WHERE t.MonthDay = b.MonthDay);
    SELECT b.MonthDay AS 제목_구절이_달라진_날, b.Title AS 백업_제목, t.Title AS 현재_제목, b.VerseRef AS 백업_구절, t.VerseRef AS 현재_구절
      FROM dbo.Prayer365_bak_20261215 b JOIN dbo.Prayer365 t ON t.MonthDay = b.MonthDay
     WHERE b.Title <> t.Title OR ISNULL(b.VerseRef, N'') <> ISNULL(t.VerseRef, N'') OR ISNULL(b.VerseText, N'') <> ISNULL(t.VerseText, N'');
END
GO

-- ② 열 추가
IF COL_LENGTH(N'dbo.Prayer365', N'BodyOriginal') IS NULL
    ALTER TABLE dbo.Prayer365 ADD BodyOriginal NVARCHAR(MAX) NULL;   -- 쉬운 글 개선 전 원래 본문 (2026-12-15 백업 기준). 백업 없는 날은 NULL
GO

-- ③ 복사 (아직 비어 있는 줄만)
IF OBJECT_ID(N'dbo.Prayer365_bak_20261215', N'U') IS NOT NULL
BEGIN
    UPDATE t
       SET t.BodyOriginal = b.Body
      FROM dbo.Prayer365 t
      JOIN dbo.Prayer365_bak_20261215 b ON b.MonthDay = t.MonthDay
     WHERE t.BodyOriginal IS NULL;
    PRINT N'복사한 줄: ' + CAST(@@ROWCOUNT AS NVARCHAR(10));
END
GO

-- ④ 검증 후 DROP — 백업 표의 모든 줄이 BodyOriginal 에 똑같이 있을 때만
IF OBJECT_ID(N'dbo.Prayer365_bak_20261215', N'U') IS NOT NULL
BEGIN
    DECLARE @bad INT = (
        SELECT COUNT(*) FROM dbo.Prayer365_bak_20261215 b
         WHERE NOT EXISTS (SELECT 1 FROM dbo.Prayer365 t
                            WHERE t.MonthDay = b.MonthDay
                              AND t.BodyOriginal COLLATE Latin1_General_BIN2 = b.Body COLLATE Latin1_General_BIN2));
    IF @bad = 0
    BEGIN
        DROP TABLE dbo.Prayer365_bak_20261215;
        PRINT N'완료: 백업 표를 지웠습니다.';
    END
    ELSE
        PRINT N'※ 옮겨지지 않은 줄이 ' + CAST(@bad AS NVARCHAR(10)) + N'개 있어 백업 표를 지우지 않았습니다. ①의 결과를 확인하세요.';
END

-- 결과 확인
SELECT COUNT(*) AS 전체, SUM(CASE WHEN BodyOriginal IS NOT NULL THEN 1 ELSE 0 END) AS 원문_있는_날,
       SUM(CASE WHEN BodyOriginal IS NULL THEN 1 ELSE 0 END) AS 원문_없는_날
  FROM dbo.Prayer365;
