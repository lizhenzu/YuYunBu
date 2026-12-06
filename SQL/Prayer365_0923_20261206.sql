-- 자녀를 위한 365일 축복 기도문 (한치호 지음 · 도서출판 두돌비) — 9/23 (1편)
-- 2026-12-06 · 사용자가 붙여 넣은 글자 인식 결과를 Claude 가 교정 (오타 · 이상한 문구만) · IsReviewed = 1
-- 같은 날짜가 이미 있으면 덮어씁니다. 여러 번 실행해도 안전합니다.
SET XACT_ABORT ON;
BEGIN TRAN;

MERGE dbo.Prayer365 AS t
USING (VALUES
('0923', N'소성케 하심을 누리게 하옵소서', N'잠 23:24',
 N'의인의 아비는 크게 즐거울 것이요 지혜로운 자식을 낳은 자는 그를 인하여 즐거울 것이니라',
 N'새 날을 주신 하나님,
평강에서 평강으로 이어지는 삶을 살게 하셨음에 감사드립니다. 늘 품어 주시는 은혜에 감사하면서 찬양을 바치는 예배를 드리게 하옵소서. 하나님께서 그의 자녀들을 만나주시는 예배의 자리로 나아가 즐겁게 찬양하게 하옵소서. 기쁘게 소리를 높여 영원히 찬송을 부르게 하옵소서.
소망의 하나님,
오늘 예배하는 한 시간으로 하늘의 문이 열림을 믿습니다. 위로부터 내려주시는 은혜에 따라 소성케 하심을 누리게 하옵소서. 이제, 저의 아이가 하나님의 뜻 안에서 소원을 품으면 그대로 이루어 주실 것을 믿게 하옵소서. 그리하여 주님의 섭리를 바라보며, 그 품에서 자신의 소원을 갖게 하옵소서.
하나님 아버지,
저의 아이가 주님의 크신 사랑으로 예수님을 알지 못하는 친구들에게 다가가게 하옵소서. 밤이 되면, 하늘의 별들의 아름다움을 보면서, 형제들과 자매들의 모습을 떠올리게 하옵소서. 주님의 품 안에서 그가 만나는 이들을 사랑하고 싶어 하는 마음으로 뜨겁게 해 주옵소서. 그들은 제 아이가 꼭 사랑해야 될 사람들입니다. 하나님의 사랑이 그에게 찾아오심처럼, 그들을 향한 그의 사랑이 달려 갈 수 있도록 힘을 주실 줄 믿으면서 예수님의 이름으로 기도드립니다. 아멘.',
 N'[{"From":"ㅠ / *","To":"(날짜 앞뒤 잡글자 — 뺌)"},{"From":"크비줄거울","To":"크게 즐거울"},{"From":"자식은 낳은","To":"자식을 낳은"},{"From":"것이 너라","To":"것이니라"},{"From":"새 날을 주신 하나님","To":"새 날을 주신 하나님,"},{"From":"품 어","To":"품어"},{"From":"하읍소서","To":"하옵소서"},{"From":"찬 양하게","To":"찬양하게"},{"From":"소망의 하나님, (문단 끝에 붙음)","To":"소망의 하나님, (호칭 줄로 옮김)"},{"From":"아 이가","To":"아이가"},{"From":"하나님아버지,","To":"하나님 아버지,"},{"From":"에수님을","To":"예수님을"},{"From":"형제 들과","To":"형제들과"},{"From":"만나 는","To":"만나는"},{"From":"주읍소서","To":"주옵소서"},{"From":"될사람들입니다","To":"될 사람들입니다"},{"From":"찾아오심 처럼","To":"찾아오심처럼"},{"From":"믿으면 서","To":"믿으면서"}]')
) AS s (MonthDay, Title, VerseRef, VerseText, Body, Fixes)
ON t.MonthDay = s.MonthDay
WHEN MATCHED THEN UPDATE SET Title = s.Title, VerseRef = s.VerseRef, VerseText = s.VerseText, Body = s.Body, Fixes = s.Fixes,
     IsReviewed = 1, UpdatedAt = DATEADD(HOUR, 9, SYSUTCDATETIME()), UpdatedBy = N'Claude'
WHEN NOT MATCHED THEN INSERT (MonthDay, Title, VerseRef, VerseText, Body, Fixes, IsReviewed, UpdatedAt, UpdatedBy)
     VALUES (s.MonthDay, s.Title, s.VerseRef, s.VerseText, s.Body, s.Fixes, 1, DATEADD(HOUR, 9, SYSUTCDATETIME()), N'Claude');

COMMIT;

SELECT MonthDay, Title, VerseRef, IsReviewed, LEN(Body) AS BodyLen
FROM dbo.Prayer365 WHERE MonthDay = '0923';
