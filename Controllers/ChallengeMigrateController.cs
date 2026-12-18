using BulletinBoard.Enums;
using BulletinBoard.Services.ChallengeMigrate;
using BulletinBoard.Services.ContentPlatform;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace BulletinBoard.Controllers;

/// <summary>
///  챌린지 방(도전!!! 성경말씀)으로 계정 이관 (2026-12-18 사용자) — SuperAdmin 전용.
///  · /ChallengeMigrate        — 미리 보기(묶음별 수 · 명단) + [챌린지 방으로 이관]
///  · POST /ChallengeMigrate/Send?offset=&amp;size= — 화면이 묶음씩 차례로 부른다(서버 시간 제한 때문)
///  챌린지 쪽에서 완전 초기화로 지우고 다시 이관하는 것을 반복해도 된다(챌린지 ADR 0156).
/// </summary>
[Authorize(Roles = nameof(Roles.SuperAdmin))]
public class ChallengeMigrateController : Controller
{
    public const int BatchSize = 25;
    private readonly IChallengeMigrateService _svc;
    private readonly IContentPlatformClient _platform;
    public ChallengeMigrateController(IChallengeMigrateService svc, IContentPlatformClient platform) { _svc = svc; _platform = platform; }

    [HttpGet]
    public async Task<IActionResult> Index()
    {
        ViewBag.Blocked = _platform.IsConfigured ? null : "서버에 플랫폼 주소(QuizPlatform:BaseUrl)나 API 키(CONTENT_API_KEY)가 설정되지 않았어요.";
        ViewBag.BatchSize = BatchSize;
        return View(await _svc.LoadAsync());
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Send(int offset, int size = BatchSize) => Json(await _svc.SendBatchAsync(offset, size));
}
