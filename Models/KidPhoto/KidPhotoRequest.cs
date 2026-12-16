using System;

namespace BulletinBoard.Models
{
    /// <summary>2026년 아이 사진 다운로드 신청 1건 (아이 1명)</summary>
    public class KidPhotoRequest
    {
        public int RequestId { get; set; }
        public string ChildName { get; set; }
        public string Email { get; set; }
        public string FacePhotoPath { get; set; }
        public string OriginalName { get; set; }
        public long FileSizeBytes { get; set; }
        public string Status { get; set; }
        public int RequestYear { get; set; }
        public string UserName { get; set; }
        public string IpAddress { get; set; }
        public DateTime CreatedAt { get; set; }
        public DateTime? ProcessedAt { get; set; }
        public string AdminMemo { get; set; }

        public string StatusText => Status switch
        {
            "DONE" => "보냄",
            "CANCELED" => "취소",
            _ => "접수"
        };
    }
}
