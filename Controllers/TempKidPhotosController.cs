using BulletinBoard.Models;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Configuration;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;

namespace BulletinBoard.Controllers
{
    /// <summary>
    /// TEMP — 유년부 학생 · 교사 · 전도사님 프로필 사진 모아 보기 (로그인 없이 누구나, 주소로만 접근).
    /// 메뉴 · 홈 카드 없음. 확인 후 이 컨트롤러 + Views/TempKidPhotos 폴더를 지우면 끝.
    /// 사진 위치: wwwroot/images/Profile/{UserId}.(png|jpg|jpeg|webp)
    /// </summary>
    [LogActionFilter]
    public class TempKidPhotosController : Controller
    {
        private readonly IConfiguration _config;
        private readonly IWebHostEnvironment _env;
        public TempKidPhotosController(IConfiguration config, IWebHostEnvironment env) { _config = config; _env = env; }

        public class PersonPhoto
        {
            public string UserId = "";
            public string Name = "";
            public string Group = "";       // 전도사님 / 교사 / 학생
            public int? ClassYear;
            public int? ClassBan;
            public string? PhotoUrl;        // null = 사진 없음
        }

        // 전도사님 계정 (PopMessageController 의 기도 편지 수신자와 같은 계정)
        private const string PastorUserName = "onlylove224";

        [HttpGet("/TempKidPhotos")]
        public async Task<IActionResult> Index()
        {
            try { return await BuildAsync(); }
            catch (Exception ex)
            {
                // 임시 페이지 — 원인 파악용으로 오류를 화면에 그대로 보여준다
                return Content("TempKidPhotos 오류\n\n" + ex, "text/plain; charset=utf-8");
            }
        }

        private async Task<IActionResult> BuildAsync()
        {
            var map = new Dictionary<string, PersonPhoto>();

            const string sql = @"
SELECT v.UserId, ISNULL(v.fullName,'') AS FullName, v.UserName, a.RoleCode, ci.ClassYear, ci.ClassBan
FROM dbo.view_PersonMaster_2026 v
LEFT JOIN dbo.DeptRoleUserAssoc a ON a.UserId = v.UserId AND a.DeptCode = 'D1001'
LEFT JOIN dbo.ClassInfo_2026 ci ON ci.PersonID = v.PersonId
WHERE a.UserId IS NOT NULL OR v.UserName = @Pastor";

            await using (var conn = new SqlConnection(_config.GetConnectionString("DefaultConnection")))
            {
                await conn.OpenAsync();
                await using var cmd = new SqlCommand(sql, conn);
                cmd.Parameters.AddWithValue("@Pastor", PastorUserName);
                await using var rd = await cmd.ExecuteReaderAsync();
                while (await rd.ReadAsync())
                {
                    var uid = Convert.ToString(rd["UserId"])?.Trim() ?? "";
                    if (uid.Length == 0) continue;

                    var userName = rd["UserName"] as string ?? "";
                    var role = rd["RoleCode"] as string ?? "";
                    string group = userName.Equals(PastorUserName, StringComparison.OrdinalIgnoreCase) ? "전도사님"
                                 : role == "T1001" ? "학생"
                                 : "교사";

                    if (!map.TryGetValue(uid, out var p))
                    {
                        p = new PersonPhoto
                        {
                            UserId = uid,
                            Name = Convert.ToString(rd["FullName"]) ?? "",
                            Group = group,
                            ClassYear = rd["ClassYear"] == DBNull.Value ? null : Convert.ToInt32(rd["ClassYear"]),
                            ClassBan = rd["ClassBan"] == DBNull.Value ? null : Convert.ToInt32(rd["ClassBan"]),
                        };
                        map[uid] = p;
                    }
                    else if (group != "학생" && p.Group == "학생")
                    {
                        p.Group = group; // 학생 + 교사 겹치면 교사로
                    }
                }
            }

            var webRoot = string.IsNullOrWhiteSpace(_env.WebRootPath)
                ? Path.Combine(Directory.GetCurrentDirectory(), "wwwroot") : _env.WebRootPath;
            var folders = new[] { "Profile", "profile" };
            var exts = new[] { ".png", ".jpg", ".jpeg", ".webp" };

            foreach (var p in map.Values)
            {
                foreach (var f in folders)
                {
                    foreach (var e in exts)
                    {
                        var physical = Path.Combine(webRoot, "images", f, p.UserId + e);
                        if (System.IO.File.Exists(physical))
                        {
                            // 사진을 바꾸면 바로 보이도록 수정시각을 붙인다
                            var v = System.IO.File.GetLastWriteTimeUtc(physical).Ticks;
                            p.PhotoUrl = $"/images/{f}/{p.UserId}{e}?v={v}";
                            goto FOUND;
                        }
                    }
                }
            FOUND:;
            }

            var all = map.Values
                .OrderBy(p => p.Group == "전도사님" ? 0 : p.Group == "교사" ? 1 : 2)
                .ThenBy(p => p.ClassYear ?? 99).ThenBy(p => p.ClassBan ?? 99)
                .ThenBy(p => p.Name, StringComparer.Ordinal)
                .ToList();

            return View("~/Views/TempKidPhotos/Index.cshtml", all);
        }
    }
}
