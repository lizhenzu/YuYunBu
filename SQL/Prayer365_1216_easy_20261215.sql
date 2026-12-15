-- 자녀를 위한 365일 축복 기도문 — 12/16 쉬운 글 샘플 (2026-12-15)
-- 소제목 3개 · 제목 · 말씀 · 아멘 은 그대로 두고, 본문만 쉬운 말로 바꾸고 어려운 단어는 괄호로 풀이했습니다.
-- 바꾸기 전 글은 dbo.Prayer365_bak_20261215 에 있습니다 (비교 화면: /Prayer365?md=1216).
-- 되돌리려면 맨 아래 "되돌리기" 를 실행하세요.
SET XACT_ABORT ON;
BEGIN TRAN;

UPDATE dbo.Prayer365
SET Body = N'영광중에 계신 하나님,
대강절(예수님 오시기를 기다리는 절기) 셋째 주일입니다. 하나님을 기쁘게 하는 제 아이를 축복해 주세요. 하나님이 이 땅에서 이루신 구원의 계획(섭리)을 아이가 기뻐하게 해 주셔서 감사합니다. 성탄절을 기다리며 하나님의 사랑을 더 깊이 배우게 해 주세요.
성탄의 하나님,
하나님은 백성을 죄에서 구해 주실 메시야(구원자)를 약속하셨습니다. 그 약속대로 예수님이 아기로 오셨습니다. 하나님이 얼마나 자비로우신지 아이가 알게 해 주세요. 희망 없이 살던 유대 사람들에게 빛이 비친 은혜도 알게 해 주세요. 그 거룩한 은혜로 제 아이가 예수님을 그리스도(구원자)로 믿게 해 주세요.
하나님 아버지,
처음 성탄절에 동방 박사들이 황금, 몰약(향기 나는 약재), 유향(향을 내는 나무 진)을 아기 예수님께 드렸습니다. 저희도 대강절에 지은 죄를 고백하고 용서를 구하게 해 주세요. 예수님이 다시 오시는 날, 저희가 영원한 생명으로 살아나게 해 주세요. 성령님이 심령(마음 깊은 곳)에 가득하셔서, 빛으로 오신 예수님을 기억하는 믿음을 보이게 해 주세요. 예수님의 이름으로 기도합니다. 아멘.',
    UpdatedAt = DATEADD(HOUR, 9, SYSUTCDATETIME()),
    UpdatedBy = N'Claude'
WHERE MonthDay = '1216';

-- 정확히 1줄만 바뀌었는지 확인 — 아니면 되돌린다
IF @@ROWCOUNT <> 1
BEGIN
    ROLLBACK;
    RAISERROR(N'1216 이 정확히 1줄이 아니라서 되돌렸어요.', 16, 1);
    RETURN;
END

COMMIT;

SELECT MonthDay, Title, LEN(Body) AS BodyLen, UpdatedAt, UpdatedBy
FROM dbo.Prayer365 WHERE MonthDay = '1216';

/* ── 되돌리기 (필요할 때만 실행) ──────────────────────────────
UPDATE t SET t.Body = b.Body, t.UpdatedAt = DATEADD(HOUR, 9, SYSUTCDATETIME()), t.UpdatedBy = N'Claude(되돌림)'
FROM dbo.Prayer365 t JOIN dbo.Prayer365_bak_20261215 b ON b.MonthDay = t.MonthDay
WHERE t.MonthDay = '1216';
────────────────────────────────────────────────────────────── */
