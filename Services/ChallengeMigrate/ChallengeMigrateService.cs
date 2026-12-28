// Services/ChallengeMigrate/ChallengeMigrateService.cs
// 챌린지 방(도전!!! 성경말씀)으로 계정 이관 (2026-12-18 사용자, 챌린지 ADR 0156 · R-394)
using System.Text.Json;
using BulletinBoard.Common;
using BulletinBoard.Services.ContentPlatform;
using Microsoft.Data.SqlClient;

namespace BulletinBoard.Services.ChallengeMigrate
{
    /// <summary>이관할 사람 한 명 (예전 계정 + 나눈 결과)</summary>
    public class MigratePerson
    {
        public string Id { get; set; } = "";
        public string UserName { get; set; } = "";
        public string? Email { get; set; }
        public bool EmailConfirmed { get; set; }
        public string? PasswordHash { get; set; }
        public string? FirstName { get; set; }
        public string? LastName { get; set; }
        public string? Phone { get; set; }
        public int? BirthMonth { get; set; }
        public int? BirthDay { get; set; }
        public DateTime? InsertDT { get; set; }
        public string RoleCode { get; set; } = "";     // 예전 역할 코드 (DeptRoleUserAssoc)
        public bool IsAdmin { get; set; }              // 예전 Identity Admin
        public bool IsSuperAdmin { get; set; }
        public bool IsHomeroom { get; set; }           // 담임 · 부담임 (ClassTeacherMap_2026)
        public int? ClassYear { get; set; }            // 학생 반 배정의 학년 (ClassInfo_2026)

        // 나눈 결과
        public string? Dept { get; set; }              // kids · elementary · lobby · null(가져오지 않음)
        public string? SendRole { get; set; }          // 챌린지로 보낼 역할 코드 (유년부만)
        public string Group { get; set; } = "";        // 화면에 보일 묶음 이름
        public string Name => ((LastName ?? "") + (FirstName ?? "")).Trim();
    }

    public class MigrateBatchResult
    {
        public bool Ok { get; set; }
        public bool Fatal { get; set; }
        public string Message { get; set; } = "";
        public int Sent { get; set; }
        public int Created { get; set; }
        public int Updated { get; set; }    // 이미 있는 계정의 빈 전화번호를 채운 수(2026-12-28)
        public int Existing { get; set; }   // 이미 있어서 그대로 둔 수
        public List<string[]> Skipped { get; set; } = new();   // [아이디, 까닭]
    }

    public interface IChallengeMigrateService
    {
        Task<List<MigratePerson>> LoadAsync();
        Task<MigrateBatchResult> SendBatchAsync(int offset, int size);
    }

    /// <summary>
    /// 나누기 (2026-12-18 사용자 확정):
    ///  · SuperAdmin → 가져오지 않음
    ///  · 예전 Admin → 유년부 + 부서 관리자
    ///  · 교사(T1002 · T1003) 또는 담임 · 부담임 → 유년부(교사)
    ///  · 임원 · 봉사(그 밖의 역할 코드) → 유년부(그 역할)
    ///  · 학생(T1001) · 새친구(T1020) 또는 반 배정이 있는 아이 → 유년부(학생), 반 배정이 3학년이면 초등부(학생)
    ///  · 학부모(역할 코드 없음) · 기타(T1099) → 부서 미정
    /// 계정 + 소속 · 역할 + 전화 · 생일만 옮긴다(반 배정 · 기록은 옮기지 않는다). 몇 번 보내도 결과는 같다.
    /// </summary>
    public class ChallengeMigrateService : IChallengeMigrateService
    {
        public const string Kids = "kids", Elementary = "elementary", Lobby = "lobby";
        private const string NewcomerCode = "T1020";
        /// <summary>챌린지 방에 있는 역할 코드 19개 — 유년부로 보낼 사람의 역할이 여기 없으면 챌린지가 건너뛴다(미리 보기에 표시)</summary>
        public static readonly HashSet<string> ChallengeCodes = new()
        { "T1001", "T1002", "T1003", "T1004", "T1005", "T1006", "T1008", "T1009", "T1010", "T1013", "T1015", "T1016", "T1017", "T1018", "T1019", "T1020", "T1030", "T1040", "T1099" };
        private readonly string _connStr;
        private readonly IContentPlatformClient _platform;

        public ChallengeMigrateService(IConfiguration config, IContentPlatformClient platform)
        {
            _connStr = config.GetConnectionString("DefaultConnection") ?? throw new InvalidOperationException("DefaultConnection is missing.");
            _platform = platform;
        }

        private const string Sql = @"
SELECT u.[Id], u.[UserName], u.[Email], u.[EmailConfirmed], u.[PasswordHash], u.[FirstName], u.[LastName], u.[PhoneNumber], u.[insertDT],
       ISNULL((SELECT TOP 1 LTRIM(RTRIM(dr.[RoleCode])) FROM [dbo].[DeptRoleUserAssoc] dr WHERE dr.[UserId] = u.[Id] AND ISNULL(dr.[RoleCode], N'') <> N'' ORDER BY dr.[updateDT] DESC, dr.[RoleCode]), N'') AS RoleCode,
       CASE WHEN EXISTS (SELECT 1 FROM [Identity].[UserRoles] ur JOIN [Identity].[Role] r ON r.[Id] = ur.[RoleId] WHERE ur.[UserId] = u.[Id] AND r.[NormalizedName] = N'SUPERADMIN') THEN 1 ELSE 0 END AS IsSuper,
       CASE WHEN EXISTS (SELECT 1 FROM [Identity].[UserRoles] ur JOIN [Identity].[Role] r ON r.[Id] = ur.[RoleId] WHERE ur.[UserId] = u.[Id] AND r.[NormalizedName] = N'ADMIN') THEN 1 ELSE 0 END AS IsAdmin,
       pm.[bMonth], pm.[bDay], pm.[PhoneNumber] AS PmPhone,
       (SELECT TOP 1 c.[ClassYear] FROM [dbo].[ClassInfo_2026] c WHERE c.[PersonID] = pm.[PersonId] AND c.[ClassYear] IS NOT NULL AND c.[ClassBan] IS NOT NULL ORDER BY c.[ClassYear] DESC) AS ClassYear,
       CASE WHEN pm.[PersonId] IS NOT NULL AND EXISTS (SELECT 1 FROM [dbo].[ClassTeacherMap_2026] t WHERE t.[IsActive] = 1 AND (t.[TeacherPersonId] = pm.[PersonId] OR t.[SubTeacherPersonId] = pm.[PersonId])) THEN 1 ELSE 0 END AS IsHomeroom
FROM [Identity].[User] u
OUTER APPLY (SELECT TOP 1 p.[PersonId], p.[bMonth], p.[bDay], p.[PhoneNumber] FROM [dbo].[PersonMaster_2026] p WHERE p.[UserName] = u.[UserName] ORDER BY p.[PersonId]) pm
WHERE NULLIF(LTRIM(RTRIM(u.[UserName])), N'') IS NOT NULL
ORDER BY u.[UserName];";

        private static int? Int(object v)
        {
            if (v == null || v == DBNull.Value) return null;
            return int.TryParse(Convert.ToString(v)?.Trim(), out var n) ? n : null;
        }

        private static string? Str(object v)
        {
            if (v == null || v == DBNull.Value) return null;
            var s = Convert.ToString(v)?.Trim();
            return string.IsNullOrEmpty(s) ? null : s;
        }

        public async Task<List<MigratePerson>> LoadAsync()
        {
            var list = new List<MigratePerson>();
            using var conn = new SqlConnection(_connStr);
            await conn.OpenAsync();
            using var cmd = new SqlCommand(Sql, conn) { CommandTimeout = 120 };
            using var r = await cmd.ExecuteReaderAsync();
            while (await r.ReadAsync())
            {
                var p = new MigratePerson
                {
                    Id = Str(r["Id"]) ?? "",
                    UserName = Str(r["UserName"]) ?? "",
                    Email = Str(r["Email"]),
                    EmailConfirmed = r["EmailConfirmed"] != DBNull.Value && Convert.ToBoolean(r["EmailConfirmed"]),
                    PasswordHash = Str(r["PasswordHash"]),
                    FirstName = Str(r["FirstName"]),
                    LastName = Str(r["LastName"]),
                    Phone = Str(r["PmPhone"]) ?? Str(r["PhoneNumber"]),
                    BirthMonth = Int(r["bMonth"]),
                    BirthDay = Int(r["bDay"]),
                    InsertDT = r["insertDT"] == DBNull.Value ? null : Convert.ToDateTime(r["insertDT"]),
                    RoleCode = Str(r["RoleCode"]) ?? "",
                    IsSuperAdmin = Convert.ToInt32(r["IsSuper"]) == 1,
                    IsAdmin = Convert.ToInt32(r["IsAdmin"]) == 1,
                    ClassYear = Int(r["ClassYear"]),
                    IsHomeroom = Convert.ToInt32(r["IsHomeroom"]) == 1,
                };
                Classify(p);
                list.Add(p);
            }
            return list;
        }

        /// <summary>한 사람을 나눈다 (위 규칙). 화면 미리 보기와 보내기가 같은 결과를 쓴다.</summary>
        public static void Classify(MigratePerson p)
        {
            var code = (p.RoleCode ?? "").Trim();
            var kind = UserRole.KindOf(code);
            bool studentLike = kind == UserRoleKind.Student || code == NewcomerCode;
            if (p.IsSuperAdmin) { p.Dept = null; p.SendRole = null; p.Group = "가져오지 않음(SuperAdmin)"; return; }
            if (p.IsAdmin) { p.Dept = Kids; p.SendRole = code.Length == 0 ? null : code; p.Group = "유년부 관리자"; return; }
            if (kind == UserRoleKind.Teacher || (p.IsHomeroom && !studentLike))
            { p.Dept = Kids; p.SendRole = kind == UserRoleKind.Teacher ? code : UserRole.TeacherCode; p.Group = "유년부 교사"; return; }
            if (kind == UserRoleKind.Officer && !studentLike)
            {
                p.Dept = Kids; p.SendRole = code;
                p.Group = ChallengeCodes.Contains(code) ? "유년부 임원 · 봉사" : $"건너뜀(챌린지에 없는 역할 {code})";
                return;
            }
            if (studentLike || p.ClassYear != null)
            {
                if (p.ClassYear == 3) { p.Dept = Elementary; p.SendRole = UserRole.StudentCode; p.Group = "초등부 학생(3학년)"; return; }
                p.Dept = Kids; p.SendRole = studentLike ? code : UserRole.StudentCode; p.Group = "유년부 학생"; return;
            }
            p.Dept = Lobby; p.SendRole = null; p.Group = kind == UserRoleKind.Etc ? "부서 미정(기타)" : "부서 미정(학부모 등)";
        }

        /// <summary>보낼 사람(가져오지 않는 사람 빼고)을 아이디 순서로 offset 부터 size 명 보낸다. 화면이 끝날 때까지 차례로 부른다.</summary>
        public async Task<MigrateBatchResult> SendBatchAsync(int offset, int size)
        {
            var all = (await LoadAsync()).Where(p => p.Dept != null).ToList();
            var part = all.Skip(Math.Max(0, offset)).Take(Math.Clamp(size, 1, 100)).ToList();
            var result = new MigrateBatchResult { Sent = part.Count };
            if (part.Count == 0) { result.Ok = true; return result; }
            var body = new
            {
                accounts = part.Select(p => new
                {
                    id = p.Id, userName = p.UserName, email = p.Email, emailConfirmed = p.EmailConfirmed, passwordHash = p.PasswordHash,
                    firstName = p.FirstName, lastName = p.LastName, phone = p.Phone, birthMonth = p.BirthMonth, birthDay = p.BirthDay,
                    insertDT = p.InsertDT?.AddHours(-9),   // 예전 DB 는 한국 시각으로 적혀 있다 — 챌린지는 UTC 로 저장
                    dept = p.Dept, roleCode = p.SendRole, isAdmin = p.Dept == Kids && p.IsAdmin,
                }).ToList()
            };
            var (ok, fatal, text) = await _platform.PushAccountsAsync(body);
            result.Ok = ok; result.Fatal = fatal;
            if (!ok) { result.Message = text; return result; }
            try
            {
                using var doc = JsonDocument.Parse(text);
                var root = doc.RootElement;
                result.Created = root.TryGetProperty("created", out var c) ? c.GetInt32() : 0;
                result.Updated = root.TryGetProperty("updated", out var u) ? u.GetInt32() : 0;
                result.Existing = root.TryGetProperty("existing", out var ex) ? ex.GetInt32() : 0;
                if (root.TryGetProperty("skipped", out var s) && s.ValueKind == JsonValueKind.Array)
                    foreach (var x in s.EnumerateArray())
                        result.Skipped.Add(new[] { x.TryGetProperty("userName", out var n) ? n.GetString() ?? "" : "", x.TryGetProperty("reason", out var w) ? w.GetString() ?? "" : "" });
            }
            catch (JsonException) { result.Message = "받은 결과를 읽지 못했어요."; }
            return result;
        }
    }
}
