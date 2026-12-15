using BulletinBoard.Models;
using BulletinBoard.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using System.IO;
using System.Threading.Tasks;

namespace BulletinBoard.Controllers
{
    /// <summary>
    /// 2026년 아이 사진 다운로드 신청 (홈 맨 아래 카드 → /KidPhotoRequest)
    /// · 누구나 신청: 아이 이름 + 정면 사진 1장 + 결과 받을 이메일 (신청 1건 = 아이 1명)
    /// · 접수만 한다. 앨범에서 아이 사진 찾기 · ZIP · 메일 보내기는 나중에 붙인다.
    /// · 접수 목록 · 정면 사진 보기는 SuperAdmin 만
    /// </summary>
    [LogActionFilter]
    public class KidPhotoRequestController : Controller
    {
        private readonly IKidPhotoRequestService _svc;
        public KidPhotoRequestController(IKidPhotoRequestService svc) { _svc = svc; }

        [HttpGet]
        public IActionResult Index() => View();

        [HttpPost]
        [ValidateAntiForgeryToken]
        [RequestSizeLimit(12 * 1024 * 1024)]
        [RequestFormLimits(MultipartBodyLengthLimit = 12 * 1024 * 1024)]
        public async Task<IActionResult> Index(string childName, string email, IFormFile photo, bool agree)
        {
            if (!agree)
            {
                ViewBag.Error = "개인정보(아이 사진) 사용에 동의해 주세요.";
            }
            else
            {
                var (ok, msg, id) = await _svc.CreateAsync(childName, email, photo,
                    User?.Identity?.IsAuthenticated == true ? User.Identity.Name : null,
                    HttpContext.Connection.RemoteIpAddress?.ToString());
                if (ok)
                {
                    TempData["KprName"] = childName?.Trim();
                    TempData["KprEmail"] = email?.Trim();
                    return RedirectToAction(nameof(Done));
                }
                ViewBag.Error = msg;
            }
            ViewBag.ChildName = childName;
            ViewBag.Email = email;
            return View();
        }

        [HttpGet]
        public IActionResult Done()
        {
            ViewBag.ChildName = TempData["KprName"] as string;
            ViewBag.Email = TempData["KprEmail"] as string;
            if (string.IsNullOrEmpty(ViewBag.ChildName as string)) return RedirectToAction(nameof(Index));
            return View();
        }

        // ── 관리자: 접수 목록 ──
        [HttpGet]
        [Authorize(Roles = "SuperAdmin")]
        public async Task<IActionResult> Admin()
        {
            var list = await _svc.ListAsync(KidPhotoRequestService.Year);
            return View(list);
        }

        [HttpGet]
        [Authorize(Roles = "SuperAdmin")]
        public async Task<IActionResult> Photo(int id)
        {
            var r = await _svc.GetAsync(id);
            var path = _svc.PhysicalPhotoPath(r);
            if (path == null || !System.IO.File.Exists(path)) return NotFound();
            var ext = Path.GetExtension(path).ToLowerInvariant();
            var type = ext switch { ".png" => "image/png", ".webp" => "image/webp", ".heic" or ".heif" => "image/heic", _ => "image/jpeg" };
            Response.Headers["Cache-Control"] = "private, no-store";
            return PhysicalFile(path, type);
        }

        [HttpPost]
        [ValidateAntiForgeryToken]
        [Authorize(Roles = "SuperAdmin")]
        public async Task<IActionResult> SetStatus(int id, string status)
        {
            await _svc.SetStatusAsync(id, status);
            return RedirectToAction(nameof(Admin));
        }
    }
}
