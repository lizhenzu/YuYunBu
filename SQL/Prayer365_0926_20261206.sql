-- 자녀를 위한 365일 축복 기도문 (한치호 지음 · 도서출판 두돌비) — 9/26 (1편)
-- 2026-12-06 · 사용자가 붙여 넣은 글자 인식 결과를 Claude 가 교정 (오타 · 이상한 문구만) · IsReviewed = 1
-- 같은 날짜가 이미 있으면 덮어씁니다. 여러 번 실행해도 안전합니다.
SET XACT_ABORT ON;
BEGIN TRAN;

MERGE dbo.Prayer365 AS t
USING (VALUES
('0926', N'순종하는 손과 발을 갖게 하옵소서', N'고전 4:17',
 N'이를 인하여 내가 주 안에서 내 사랑하고 신실한 아들 디모데를 너희에게 보내었노니 저가 너희로 하여금 그리스도 예수 안에서 나의 행사 곧 내가 각처 각 교회에서 가르치는 것을 생각나게 하리라',
 N'사랑의 하나님,
저의 아이의 삶이 곧 하나님의 일하심에 대한 기록이기를 소망합니다. 아직 어리고 공부하는 중에 있으나, 어린 성도로서 하나님의 증거가 되는 생활을 하게 하옵소서. 하나님을 섬김에서 지혜를 가져 공부를 하게 하시고, 기도를 하는 생활을 통해 주님의 뜻에 순종하는 손과 발을 갖게 하옵소서. 성령님의 강권하시는 은혜로 순종을 즐거워하게 하옵소서.
의로우신 하나님,
지금 저의 아이들이 마음을 상하게 한 일로 복수를 하고 싶어 하는 마음으로 요동하고 있습니다. 다스려 주시고, 원수를 갚는 것을 처리하는 방법을 배우기 원합니다. 정말 참기 어려운 순간이라 하여도, 하나님께 영광을 나타내 드려야 한다는 거룩함을 잃지 말게 하옵소서. 시므이가 저주를 할 때, 다윗이 여호와 하나님이 원통함을 감찰하신다 했던 것처럼, 하나님께서 공의로 판단하시기를 소망하게 하옵소서.
말씀으로 세우시는 하나님,
저의 아이가 하나님의 말씀을 사랑하기 원합니다. 조금씩의 분량이지만 매일 읽는 말씀으로 말미암아 장래의 소망을 갖도록 이끌어 주옵소서. 생명의 말씀으로 말미암아 하늘나라를 소망하게 하옵소서. 그리고 가정에서는 자녀의 자리, 학교에서는 학생의 자리에서 자신의 본분을 다하는 지혜를 주시기를 원하면서 예수님의 이름으로 기도드립니다. 아멘.',
 N'[{"From":"디모데률","To":"디모데를"},{"From":"너회에게","To":"너희에게"},{"From":"보내었노너","To":"보내었노니"},{"From":"저 가","To":"저가"},{"From":"사랑의 하나님","To":"사랑의 하나님,"},{"From":"되 는","To":"되는"},{"From":"마 음으로","To":"마음으로"},{"From":"거룩합을","To":"거룩함을"},{"From":"것처 럼","To":"것처럼"},{"From":"하읍소서","To":"하옵소서"},{"From":"분량이지 만","To":"분량이지만"},{"From":"주옵소 서","To":"주옵소서"},{"From":"본분을다 하는","To":"본분을 다하는"},{"From":"에수님의","To":"예수님의"},{"From":"아엔","To":"아멘"}]')
) AS s (MonthDay, Title, VerseRef, VerseText, Body, Fixes)
ON t.MonthDay = s.MonthDay
WHEN MATCHED THEN UPDATE SET Title = s.Title, VerseRef = s.VerseRef, VerseText = s.VerseText, Body = s.Body, Fixes = s.Fixes,
     IsReviewed = 1, UpdatedAt = DATEADD(HOUR, 9, SYSUTCDATETIME()), UpdatedBy = N'Claude'
WHEN NOT MATCHED THEN INSERT (MonthDay, Title, VerseRef, VerseText, Body, Fixes, IsReviewed, UpdatedAt, UpdatedBy)
     VALUES (s.MonthDay, s.Title, s.VerseRef, s.VerseText, s.Body, s.Fixes, 1, DATEADD(HOUR, 9, SYSUTCDATETIME()), N'Claude');

COMMIT;

SELECT MonthDay, Title, VerseRef, IsReviewed, LEN(Body) AS BodyLen
FROM dbo.Prayer365 WHERE MonthDay = '0926';
