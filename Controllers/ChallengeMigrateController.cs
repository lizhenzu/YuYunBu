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
    private readonly IChallengeReadingService _reading;
    public ChallengeMigrateController(IChallengeMigrateService svc, IChallengeReadingService reading, IContentPlatformClient platform) { _svc = svc; _reading = reading; _platform = platform; }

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

    /// <summary>통독 실적 반영 (2026-12-25 사용자, 챌린지 ADR 0169): 누르는 그때의 통독 기록(몇 독 · 어디까지)을 챌린지 기록과 합친다(2026-12-28).</summary>
    [HttpGet]
    public async Task<IActionResult> Reading()
    {
        ViewBag.Blocked = !_platform.IsConfigured ? "서버에 플랫폼 주소(QuizPlatform:BaseUrl)나 API 키(CONTENT_API_KEY)가 설정되지 않았어요." : await _reading.BlockedAsync();
        ViewBag.BatchSize = ReadingBatchSize;
        return View(ViewBag.Blocked == null ? await _reading.LoadAsync() : new List<ReadingPerson>());
    }

    /// <summary>한 사람의 읽은 절이 몇만 개일 수 있어 몇 명씩만 보낸다.</summary>
    public const int ReadingBatchSize = 3;

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> SendReading([FromForm] List<string> users) => Json(await _reading.SendAsync((users ?? new()).Take(ReadingBatchSize).ToList()));
}
