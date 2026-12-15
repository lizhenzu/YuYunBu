using BulletinBoard.Helpers;
using BulletinBoard.Models;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Configuration;
using System;
using System.Collections.Generic;
using System.Data;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading.Tasks;

namespace BulletinBoard.Services
{
    public interface IKidPhotoRequestService
    {
        Task<(bool ok, string msg, int id)> CreateAsync(string childName, string email, IFormFile photo, string userName, string ip);
        Task<List<KidPhotoRequest>> ListAsync(int year);
        Task<KidPhotoRequest> GetAsync(int id);
        Task SetStatusAsync(int id, string status);
        string PhysicalPhotoPath(KidPhotoRequest r);
    }

    /// <summary>
    /// 2026년 아이 사진 다운로드 신청 — 접수만 한다 (사진 찾기 · ZIP · 메일 보내기는 나중에)
    /// · 정면 사진은 아이 얼굴이라 wwwroot 밖(ContentRoot/App_Data/KidPhotoRequests)에 둔다 → 주소로 바로 열 수 없다
    /// </summary>
    public class KidPhotoRequestService : IKidPhotoRequestService
    {
        public const int Year = 2026;
        public const long MaxBytes = 10 * 1024 * 1024;
        private static readonly string[] AllowedExt = { ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif" };
        private static readonly Regex EmailRx = new(@"^[^@\s]+@[^@\s]+\.[^@\s]+$", RegexOptions.Compiled);

        private readonly string _cs;
        private readonly string _dir;

        public KidPhotoRequestService(IConfiguration config, IWebHostEnvironment env)
        {
            _cs = config.GetConnectionString("DefaultConnection");
            _dir = Path.Combine(env.ContentRootPath, "App_Data", "KidPhotoRequests");
        }

        public async Task<(bool ok, string msg, int id)> CreateAsync(string childName, string email, IFormFile photo, string userName, string ip)
        {
            childName = (childName ?? "").Trim();
            email = (email ?? "").Trim();
            if (childName.Length == 0) return (false, "아이 이름을 넣어 주세요.", 0);
            if (childName.Length > 50) return (false, "아이 이름은 50자 안으로 넣어 주세요.", 0);
            if (email.Length == 0 || email.Length > 200 || !EmailRx.IsMatch(email)) return (false, "이메일 주소를 다시 확인해 주세요.", 0);
            if (photo == null || photo.Length == 0) return (false, "아이 정면 사진을 골라 주세요.", 0);
            if (photo.Length > MaxBytes) return (false, "사진이 너무 커요. 10MB 이하로 올려 주세요.", 0);

            var ext = Path.GetExtension(photo.FileName ?? "").ToLowerInvariant();
            if (ext == "") ext = photo.ContentType switch { "image/png" => ".png", "image/webp" => ".webp", "image/heic" => ".heic", _ => ".jpg" };
            if (!AllowedExt.Contains(ext)) return (false, "사진 파일(jpg · png · heic)만 올릴 수 있어요.", 0);
            if (!await LooksLikeImageAsync(photo)) return (false, "사진 파일이 아닌 것 같아요. 다른 사진을 골라 주세요.", 0);

            Directory.CreateDirectory(_dir);
            var fileName = $"{Year}_{Guid.NewGuid():N}{ext}";
            var full = Path.Combine(_dir, fileName);
            await using (var fs = new FileStream(full, FileMode.CreateNew, FileAccess.Write))
                await photo.CopyToAsync(fs);

            try
            {
                const string sql = @"
INSERT INTO dbo.KidPhotoRequest (ChildName, Email, FacePhotoPath, OriginalName, FileSizeBytes, Status, RequestYear, UserName, IpAddress, CreatedAt)
VALUES (@ChildName, @Email, @Path, @Orig, @Size, N'RECEIVED', @Year, @User, @Ip, @Now);
SELECT CAST(SCOPE_IDENTITY() AS INT);";
                await using var conn = new SqlConnection(_cs);
                await conn.OpenAsync();
                using var cmd = new SqlCommand(sql, conn);
                cmd.Parameters.Add("@ChildName", SqlDbType.NVarChar, 50).Value = childName;
                cmd.Parameters.Add("@Email", SqlDbType.NVarChar, 200).Value = email;
                cmd.Parameters.Add("@Path", SqlDbType.NVarChar, 200).Value = fileName;
                cmd.Parameters.Add("@Orig", SqlDbType.NVarChar, 260).Value = (object)Trunc(photo.FileName, 260) ?? DBNull.Value;
                cmd.Parameters.Add("@Size", SqlDbType.BigInt).Value = photo.Length;
                cmd.Parameters.Add("@Year", SqlDbType.Int).Value = Year;
                cmd.Parameters.Add("@User", SqlDbType.NVarChar, 256).Value = (object)Trunc(userName, 256) ?? DBNull.Value;
                cmd.Parameters.Add("@Ip", SqlDbType.NVarChar, 64).Value = (object)Trunc(ip, 64) ?? DBNull.Value;
                cmd.Parameters.Add("@Now", SqlDbType.DateTime).Value = DateHelper.GetKoreaNow();
                var id = Convert.ToInt32(await cmd.ExecuteScalarAsync());
                return (true, "신청이 접수되었어요.", id);
            }
            catch (Exception ex)
            {
                try { File.Delete(full); } catch { }
                await DbLogger.LogErrorAsync($"KidPhotoRequest insert fail: {ex}");
                return (false, "저장하지 못했어요. 잠시 뒤에 다시 해 주세요.", 0);
            }
        }

        public async Task<List<KidPhotoRequest>> ListAsync(int year)
        {
            var list = new List<KidPhotoRequest>();
            await using var conn = new SqlConnection(_cs);
            await conn.OpenAsync();
            using var cmd = new SqlCommand("SELECT * FROM dbo.KidPhotoRequest WHERE RequestYear=@y ORDER BY RequestId DESC", conn);
            cmd.Parameters.Add("@y", SqlDbType.Int).Value = year;
            using var r = await cmd.ExecuteReaderAsync();
            while (await r.ReadAsync()) list.Add(Read(r));
            return list;
        }

        public async Task<KidPhotoRequest> GetAsync(int id)
        {
            await using var conn = new SqlConnection(_cs);
            await conn.OpenAsync();
            using var cmd = new SqlCommand("SELECT * FROM dbo.KidPhotoRequest WHERE RequestId=@id", conn);
            cmd.Parameters.Add("@id", SqlDbType.Int).Value = id;
            using var r = await cmd.ExecuteReaderAsync();
            return await r.ReadAsync() ? Read(r) : null;
        }

        public async Task SetStatusAsync(int id, string status)
        {
            if (status != "RECEIVED" && status != "DONE" && status != "CANCELED") return;
            await using var conn = new SqlConnection(_cs);
            await conn.OpenAsync();
            using var cmd = new SqlCommand(
                "UPDATE dbo.KidPhotoRequest SET Status=@s, ProcessedAt=CASE WHEN @s=N'RECEIVED' THEN NULL ELSE @now END WHERE RequestId=@id", conn);
            cmd.Parameters.Add("@s", SqlDbType.NVarChar, 20).Value = status;
            cmd.Parameters.Add("@now", SqlDbType.DateTime).Value = DateHelper.GetKoreaNow();
            cmd.Parameters.Add("@id", SqlDbType.Int).Value = id;
            await cmd.ExecuteNonQueryAsync();
        }

        public string PhysicalPhotoPath(KidPhotoRequest r)
        {
            if (r == null || string.IsNullOrEmpty(r.FacePhotoPath)) return null;
            var name = Path.GetFileName(r.FacePhotoPath);   // 경로 조작 방지
            return Path.Combine(_dir, name);
        }

        // 파일 앞부분으로 사진인지 확인 (jpg · png · webp · heic)
        private static async Task<bool> LooksLikeImageAsync(IFormFile f)
        {
            var b = new byte[12];
            await using var s = f.OpenReadStream();
            int n = await s.ReadAsync(b, 0, b.Length);
            if (n < 12) return false;
            if (b[0] == 0xFF && b[1] == 0xD8 && b[2] == 0xFF) return true;                              // jpg
            if (b[0] == 0x89 && b[1] == 0x50 && b[2] == 0x4E && b[3] == 0x47) return true;              // png
            if (b[0] == 'R' && b[1] == 'I' && b[2] == 'F' && b[3] == 'F' && b[8] == 'W' && b[9] == 'E') return true; // webp
            if (b[4] == 'f' && b[5] == 't' && b[6] == 'y' && b[7] == 'p') return true;                  // heic/heif
            return false;
        }

        private static string Trunc(string s, int max) => s == null ? null : (s.Length > max ? s.Substring(0, max) : s);

        private static KidPhotoRequest Read(SqlDataReader r) => new()
        {
            RequestId = r.GetInt32(r.GetOrdinal("RequestId")),
            ChildName = r.GetString(r.GetOrdinal("ChildName")),
            Email = r.GetString(r.GetOrdinal("Email")),
            FacePhotoPath = r.GetString(r.GetOrdinal("FacePhotoPath")),
            OriginalName = r["OriginalName"] as string,
            FileSizeBytes = r.GetInt64(r.GetOrdinal("FileSizeBytes")),
            Status = r.GetString(r.GetOrdinal("Status")),
            RequestYear = r.GetInt32(r.GetOrdinal("RequestYear")),
            UserName = r["UserName"] as string,
            IpAddress = r["IpAddress"] as string,
            CreatedAt = r.GetDateTime(r.GetOrdinal("CreatedAt")),
            ProcessedAt = r["ProcessedAt"] as DateTime?,
            AdminMemo = r["AdminMemo"] as string
        };
    }
}
