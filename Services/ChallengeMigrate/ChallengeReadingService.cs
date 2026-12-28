// Services/ChallengeMigrate/ChallengeReadingService.cs
// 챌린지 방(도전!!! 성경말씀)에 통독 실적 반영 (2026-12-25 사용자, 챌린지 ADR 0169 · R-404)
using System.Text.Json;
using BulletinBoard.Services.ContentPlatform;
using Microsoft.Data.SqlClient;

namespace BulletinBoard.Services.ChallengeMigrate
{
    /// <summary>통독 기록이 있는 사람 한 명: 몇 독 · 지금 회차에서 어디까지</summary>
    public class ReadingPerson
    {
        public string UserName { get; set; } = "";
        public string Name { get; set; } = "";
        public int Completed { get; set; }          // 완독 횟수
        public int Chapters { get; set; }           // 지금 회차에서 다 읽은 장
        public int Verses { get; set; }             // 지금 회차에서 읽은 절
        public string? LastBook { get; set; }       // 마지막으로 읽은 곳
        public int LastChapter { get; set; }
        public int LastVerse { get; set; }
        public DateTime? LastAt { get; set; }
    }

    /// <summary>한 사람을 보낸 결과. Ok = 챌린지에 합쳐진 값이 보낸 값보다 모자라지 않다.</summary>
    public class ReadingSendRow
    {
        public string UserName { get; set; } = "";
        public bool Ok { get; set; }
        public string Text { get; set; } = "";
    }

    public class ReadingSendResult
    {
        public bool Ok { get; set; }
        public string Message { get; set; } = "";
        public List<ReadingSendRow> Rows { get; set; } = new();
    }

    public interface IChallengeReadingService
    {
        Task<string?> BlockedAsync();
        Task<List<ReadingPerson>> LoadAsync();
        Task<ReadingSendResult> SendAsync(IReadOnlyList<string> userNames);
    }

    /// <summary>
    /// 예전 DB 는 읽기만 한다. 통독 기록은 통합 표(DM2_ReadingRound · DM2_ReadingVerse · DM2_ReadingChapterProgress)에서 읽는다 — 챌린지와 모양이 같다.
    ///  · 몇 독: 완독 회차 + 횟수만 있고 회차 줄이 없는 것(UserBibleProgressCompleted.readBibleAllCount)도 채워 보낸다
    ///  · 어디까지: 읽는 중인 회차의 읽은 절과 보던 위치
    ///  · 시각은 한국 시각으로 적혀 있어 UTC 로 바꿔 보낸다
    /// 챌린지는 그 사람의 챌린지 통독 기록과 합친다(2026-12-28). 아무 기록도 지우지 않고, 몇 번 보내도 결과는 같다.
    /// </summary>
    public class ChallengeReadingService : IChallengeReadingService
    {
        private const int TotalChapters = 1189;
        /// <summary>완독한 날도, 다음 회차도 없는 완독에 적는 날 — 누를 때마다 바뀌지 않게 고정(2026-01-01 한국)</summary>
        private static readonly DateTime UnknownDate = new(2025, 12, 31, 15, 0, 0, DateTimeKind.Utc);
        private readonly string _connStr;
        private readonly IContentPlatformClient _platform;

        public ChallengeReadingService(IConfiguration config, IContentPlatformClient platform)
        {
            _connStr = config.GetConnectionString("DefaultConnection") ?? throw new InvalidOperationException("DefaultConnection is missing.");
            _platform = platform;
        }

        /// <summary>통합 통독 기록(2026-11-09)으로 바뀌기 전이면 최신 기록이 옛 표에 있어 보낼 수 없다.</summary>
        public async Task<string?> BlockedAsync()
        {
            using var conn = new SqlConnection(_connStr);
            await conn.OpenAsync();
            using var cmd = new SqlCommand(@"SELECT CASE WHEN OBJECT_ID(N'dbo.DM2_ReadingRound') IS NULL OR OBJECT_ID(N'dbo.DM2_VerseKey') IS NULL OR OBJECT_ID(N'dbo.DM2_ReadingChapterProgress') IS NULL
     OR OBJECTPROPERTY(OBJECT_ID(N'dbo.UserBibleProgress'), 'IsView') <> 1 THEN 1 ELSE 0 END", conn);
            return Convert.ToInt32(await cmd.ExecuteScalarAsync()) == 1 ? "통합 통독 기록 표가 준비되지 않았어요(SQL/ReadingRecord · ReadingPosition · ReadingRecord_Swap 20261109)." : null;
        }

        // SuperAdmin 은 챌린지로 옮기지 않으므로 뺀다. 한 절도 안 읽고 완독도 없는 사람은 보낼 것이 없다.
        private const string ListSql = @"
SELECT v.UserName, v.RoundNo, v.BookId, v.Chapter, COUNT(*) AS N, MAX(v.ReadAt) AS LastAt
INTO #ch
FROM dbo.DM2_ReadingVerse v
JOIN dbo.DM2_ReadingRound r ON r.UserName = v.UserName AND r.RoundNo = v.RoundNo AND r.CompletedAt IS NULL AND r.ClosedAt IS NULL
GROUP BY v.UserName, v.RoundNo, v.BookId, v.Chapter;
WITH K AS (SELECT BookId, Chapter, COUNT(*) AS N FROM dbo.DM2_VerseKey GROUP BY BookId, Chapter),
O AS (SELECT c.UserName, SUM(c.N) AS Verses, SUM(CASE WHEN c.N >= K.N THEN 1 ELSE 0 END) AS Chapters FROM #ch c JOIN K ON K.BookId = c.BookId AND K.Chapter = c.Chapter GROUP BY c.UserName),
D AS (SELECT UserName, COUNT(*) AS N FROM dbo.DM2_ReadingRound WHERE CompletedAt IS NOT NULL GROUP BY UserName),
C AS (SELECT UserName, MAX(ISNULL(readBibleAllCount, 0)) AS N FROM dbo.UserBibleProgressCompleted GROUP BY UserName)
SELECT u.UserName, LTRIM(RTRIM(ISNULL(u.LastName, N'') + ISNULL(u.FirstName, N''))) AS Name,
       CASE WHEN ISNULL(D.N, 0) > ISNULL(C.N, 0) THEN ISNULL(D.N, 0) ELSE ISNULL(C.N, 0) END AS Completed,
       ISNULL(O.Chapters, 0) AS Chapters, ISNULL(O.Verses, 0) AS Verses, L.BookName, L.Chapter AS LastChapter, L.Verse AS LastVerse, L.ReadAt AS LastAt
FROM [Identity].[User] u
LEFT JOIN O ON O.UserName = u.UserName
LEFT JOIN D ON D.UserName = u.UserName
LEFT JOIN C ON C.UserName = u.UserName
OUTER APPLY (SELECT TOP 1 v.Chapter, v.Verse, v.ReadAt, e.BibleText AS BookName
             FROM (SELECT TOP 1 * FROM #ch c WHERE c.UserName = u.UserName ORDER BY c.LastAt DESC, c.BookId DESC, c.Chapter DESC) t
             JOIN dbo.DM2_ReadingVerse v ON v.UserName = t.UserName AND v.RoundNo = t.RoundNo AND v.BookId = t.BookId AND v.Chapter = t.Chapter
             JOIN dbo.DM2_VerseKey k ON k.BookId = v.BookId AND k.Chapter = v.Chapter AND k.Verse = v.Verse
             JOIN dbo.eBible e ON e.Id = k.VerseId
             ORDER BY v.ReadAt DESC, v.Verse DESC) L
WHERE (ISNULL(O.Verses, 0) > 0 OR ISNULL(D.N, 0) > 0 OR ISNULL(C.N, 0) > 0)
  AND NOT EXISTS (SELECT 1 FROM [Identity].[UserRoles] ur JOIN [Identity].[Role] r ON r.[Id] = ur.[RoleId] WHERE ur.[UserId] = u.[Id] AND r.[NormalizedName] = N'SUPERADMIN')
ORDER BY Completed DESC, Chapters DESC, Verses DESC, Name;";

        public async Task<List<ReadingPerson>> LoadAsync()
        {
            var list = new List<ReadingPerson>();
            using var conn = new SqlConnection(_connStr);
            await conn.OpenAsync();
            using var cmd = new SqlCommand(ListSql, conn) { CommandTimeout = 120 };
            using var r = await cmd.ExecuteReaderAsync();
            while (await r.ReadAsync())
                list.Add(new ReadingPerson
                {
                    UserName = Convert.ToString(r["UserName"]) ?? "",
                    Name = Convert.ToString(r["Name"]) ?? "",
                    Completed = Convert.ToInt32(r["Completed"]),
                    Chapters = Convert.ToInt32(r["Chapters"]),
                    Verses = Convert.ToInt32(r["Verses"]),
                    LastBook = r["BookName"] == DBNull.Value ? null : Convert.ToString(r["BookName"]),
                    LastChapter = r["LastChapter"] == DBNull.Value ? 0 : Convert.ToInt32(r["LastChapter"]),
                    LastVerse = r["LastVerse"] == DBNull.Value ? 0 : Convert.ToInt32(r["LastVerse"]),
                    LastAt = r["LastAt"] == DBNull.Value ? null : Convert.ToDateTime(r["LastAt"]),
                });
            return list;
        }

        private sealed class Round
        {
            public int No; public DateTime StartedAt; public DateTime? CompletedAt, ClosedAt;
            public List<object> Verses = new(), Positions = new();
            public int Chapters, VerseCount;
        }

        /// <summary>예전 DB 는 한국 시각으로 적혀 있다 — 챌린지는 UTC 로 저장</summary>
        private static DateTime Utc(object korea) => DateTime.SpecifyKind(Convert.ToDateTime(korea).AddHours(-9), DateTimeKind.Utc);
        private static DateTime? UtcOrNull(object v) => v == DBNull.Value ? null : Utc(v);

        /// <summary>1, 2, 3, 7 → "1-3,7"</summary>
        public static string Ranges(IReadOnlyList<int> sorted)
        {
            var parts = new List<string>();
            for (int i = 0; i < sorted.Count;)
            {
                int j = i;
                while (j + 1 < sorted.Count && sorted[j + 1] == sorted[j] + 1) j++;
                parts.Add(i == j ? $"{sorted[i]}" : $"{sorted[i]}-{sorted[j]}");
                i = j + 1;
            }
            return string.Join(",", parts);
        }

        private const string PersonSql = @"
SELECT RoundNo, StartedAt, CompletedAt, ClosedAt FROM dbo.DM2_ReadingRound WHERE UserName = @u ORDER BY RoundNo;
SELECT ISNULL(MAX(readBibleAllCount), 0) FROM dbo.UserBibleProgressCompleted WHERE UserName = @u;
SELECT v.RoundNo, v.BookId, v.Chapter, v.Verse, v.ReadAt, K.N AS Total
FROM dbo.DM2_ReadingVerse v JOIN (SELECT BookId, Chapter, COUNT(*) AS N FROM dbo.DM2_VerseKey GROUP BY BookId, Chapter) K ON K.BookId = v.BookId AND K.Chapter = v.Chapter
WHERE v.UserName = @u ORDER BY v.RoundNo, v.BookId, v.Chapter, v.ReadAt, v.Verse;
SELECT RoundNo, BookId, Chapter, LastViewedVerse, UpdatedAt FROM dbo.DM2_ReadingChapterProgress WHERE UserName = @u;";

        private static async Task<List<Round>> RoundsAsync(SqlConnection conn, string userName)
        {
            var rounds = new Dictionary<int, Round>();
            using var cmd = new SqlCommand(PersonSql, conn) { CommandTimeout = 120 };
            cmd.Parameters.Add("@u", System.Data.SqlDbType.NVarChar, 256).Value = userName;
            using var r = await cmd.ExecuteReaderAsync();
            while (await r.ReadAsync())
                rounds[r.GetInt32(0)] = new Round { No = r.GetInt32(0), StartedAt = Utc(r[1]), CompletedAt = UtcOrNull(r[2]), ClosedAt = UtcOrNull(r[3]) };

            await r.NextResultAsync();
            await r.ReadAsync();
            // 완독 횟수만 있고 회차 줄이 없는 것: 날짜를 모르므로 그다음 회차가 시작한 날(없으면 고정한 날)로 적는다
            int count = Convert.ToInt32(r[0]);
            for (int n = count; n >= 1; n--)
                if (!rounds.ContainsKey(n))
                {
                    var next = rounds.Values.Where(x => x.No > n).OrderBy(x => x.No).FirstOrDefault()?.StartedAt ?? UnknownDate;
                    rounds[n] = new Round { No = n, StartedAt = next, CompletedAt = next };
                }

            await r.NextResultAsync();
            (int No, int Book, int Chapter, DateTime At) key = default;
            var run = new List<int>();
            int inChapter = 0;
            void Flush() { if (run.Count > 0) rounds[key.No].Verses.Add(new { b = key.Book, c = key.Chapter, v = Ranges(run), at = Utc(key.At) }); run = new List<int>(); }
            while (await r.ReadAsync())
            {
                var k = (No: r.GetInt32(0), Book: Convert.ToInt32(r[1]), Chapter: Convert.ToInt32(r[2]), At: r.GetDateTime(4));
                if (k != key) { Flush(); if ((k.No, k.Book, k.Chapter) != (key.No, key.Book, key.Chapter)) inChapter = 0; key = k; }
                run.Add(Convert.ToInt32(r[3]));
                var round = rounds[k.No];
                round.VerseCount++;
                if (++inChapter == Convert.ToInt32(r[5])) round.Chapters++;
            }
            Flush();

            await r.NextResultAsync();
            while (await r.ReadAsync())
                rounds[r.GetInt32(0)].Positions.Add(new { b = Convert.ToInt32(r[1]), c = Convert.ToInt32(r[2]), v = Convert.ToInt32(r[3]), at = Utc(r[4]) });
            return rounds.Values.OrderBy(x => x.No).ToList();
        }

        /// <summary>고른 사람들의 지금 통독 기록을 읽어 보내고, 챌린지가 돌려준 값과 견준다.</summary>
        public async Task<ReadingSendResult> SendAsync(IReadOnlyList<string> userNames)
        {
            var result = new ReadingSendResult();
            var sent = new Dictionary<string, (int Completed, int Chapters, int Verses)>(StringComparer.OrdinalIgnoreCase);
            var people = new List<object>();
            using (var conn = new SqlConnection(_connStr))
            {
                await conn.OpenAsync();
                foreach (var u in userNames.Where(u => !string.IsNullOrWhiteSpace(u)).Distinct(StringComparer.OrdinalIgnoreCase))
                {
                    var rounds = await RoundsAsync(conn, u);
                    if (rounds.Count == 0) { result.Rows.Add(new ReadingSendRow { UserName = u, Text = "통독 기록이 없어요" }); continue; }
                    var open = rounds.FirstOrDefault(x => x.CompletedAt == null && x.ClosedAt == null);
                    // 1,189장을 다 읽었지만 「완독 처리」를 아직 안 누른 회차 — 챌린지는 완독으로 닫고 다음 회차를 연다
                    bool full = open != null && open.Chapters >= TotalChapters;
                    sent[u] = (rounds.Count(x => x.CompletedAt != null) + (full ? 1 : 0), full ? 0 : open?.Chapters ?? 0, rounds.Sum(x => x.VerseCount));
                    people.Add(new
                    {
                        userName = u,
                        rounds = rounds.Select(x => new { no = x.No, startedAt = x.StartedAt, completedAt = x.CompletedAt, closedAt = x.ClosedAt, verses = x.Verses, positions = x.Positions }).ToList()
                    });
                }
            }
            if (people.Count == 0) { result.Ok = true; return result; }

            var (ok, _, text) = await _platform.PushReadingAsync(new { people });
            if (!ok) { result.Message = text; return result; }
            try
            {
                using var doc = JsonDocument.Parse(text);
                foreach (var x in doc.RootElement.GetProperty("done").EnumerateArray())
                {
                    var u = x.GetProperty("userName").GetString() ?? "";
                    var got = (x.GetProperty("completed").GetInt32(), x.GetProperty("chapters").GetInt32(), x.GetProperty("verses").GetInt32());
                    // 합친 값이라 보낸 것보다 많을 수 있다. 지금 회차는 챌린지 쪽 완독 · 새 회차 시작에 따라 다를 수 있어 장 수는 견주지 않는다
                    bool all = sent.TryGetValue(u, out var s) && got.Item1 >= s.Completed && got.Item3 >= s.Verses;
                    result.Rows.Add(new ReadingSendRow { UserName = u, Ok = all, Text = $"{(all ? "합쳐짐" : "다름")}: {got.Item1}독 · {got.Item2}장" });
                }
                foreach (var x in doc.RootElement.GetProperty("skipped").EnumerateArray())
                    result.Rows.Add(new ReadingSendRow { UserName = x.GetProperty("userName").GetString() ?? "", Text = x.GetProperty("reason").GetString() ?? "" });
                result.Ok = true;
            }
            catch (Exception e) when (e is JsonException or KeyNotFoundException or InvalidOperationException) { result.Message = "받은 결과를 읽지 못했어요."; }
            return result;
        }
    }
}
