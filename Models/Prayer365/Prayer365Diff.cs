using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;

namespace BulletinBoard.Models.Prayer365
{
    /// <summary>As-Is → To-Be 표 한 줄</summary>
    public class Prayer365DiffRow
    {
        public string  Part { get; set; } = "";   // 제목 · 말씀 · 본문
        public string? AsIs { get; set; }          // null = 없던 문장이 새로 생김
        public string? ToBe { get; set; }          // null = 문장이 없어짐
    }

    public class Prayer365DiffResult
    {
        public List<Prayer365DiffRow> Rows { get; } = new();
        /// <summary>본문 글자 수 (공백 뺀 것) — 기존 / 변경</summary>
        public int AsIsLen { get; set; }
        public int ToBeLen { get; set; }
    }

    /// <summary>
    /// 백업(기존)과 현재(변경) 기도문을 문장 단위로 짝지어 바뀐 곳만 돌려준다 — 관리자 비교 화면용.
    /// 소제목(호칭 줄)은 바꾸지 않는 약속이라 비교하지 않는다.
    /// </summary>
    public static class Prayer365Diff
    {
        private const double Threshold = 0.25;   // 이보다 닮지 않으면 짝이 아니다
        private static readonly Regex SentenceRx = new(@".+?(?:[.?!](?=\s|$)|$)", RegexOptions.Compiled);

        public static Prayer365DiffResult Compare(Prayer365Item asIs, Prayer365Item toBe)
        {
            var res = new Prayer365DiffResult();

            AddIfChanged(res, "제목", asIs.Title, toBe.Title);
            AddIfChanged(res, "말씀", asIs.VerseText, toBe.VerseText);

            var a = Sentences(asIs.Body);
            var b = Sentences(toBe.Body);
            res.AsIsLen = a.Sum(Len);
            res.ToBeLen = b.Sum(Len);
            foreach (var (x, y) in Align(a, b))
                if (x != y) res.Rows.Add(new Prayer365DiffRow { Part = "본문", AsIs = x, ToBe = y });
            return res;
        }

        private static void AddIfChanged(Prayer365DiffResult res, string part, string? a, string? b)
        {
            a = (a ?? "").Trim(); b = (b ?? "").Trim();
            if (a != b) res.Rows.Add(new Prayer365DiffRow { Part = part, AsIs = a.Length == 0 ? null : a, ToBe = b.Length == 0 ? null : b });
        }

        private static int Len(string s) => s.Count(c => !char.IsWhiteSpace(c));

        private static List<string> Sentences(string? body)
        {
            var list = new List<string>();
            foreach (var raw in (body ?? "").Replace("\r", "").Split('\n'))
            {
                var line = raw.Trim();
                if (line.Length == 0) continue;
                if (line.EndsWith(",") && line.Length <= 30) continue;   // 호칭(진한 소제목)
                foreach (Match m in SentenceRx.Matches(line))
                {
                    var t = m.Value.Trim();
                    if (t.Length > 0) list.Add(t);
                }
            }
            return list;
        }

        private static HashSet<string> Bigrams(string s)
        {
            var t = new string(s.Where(c => !char.IsWhiteSpace(c)).ToArray());
            var set = new HashSet<string>();
            for (int i = 0; i + 1 < t.Length; i++) set.Add(t.Substring(i, 2));
            return set;
        }

        private static double Sim(HashSet<string> x, HashSet<string> y)
        {
            if (x.Count == 0 || y.Count == 0) return 0;
            int common = x.Count(g => y.Contains(g));
            return 2.0 * common / (x.Count + y.Count);
        }

        /// <summary>닮은 정도가 가장 크게 되도록 두 문장 목록을 순서대로 짝짓는다 (짝 없는 문장은 한쪽이 null)</summary>
        private static List<(string? a, string? b)> Align(List<string> A, List<string> B)
        {
            int n = A.Count, m = B.Count;
            var ga = A.Select(Bigrams).ToList();
            var gb = B.Select(Bigrams).ToList();
            var S = new double[n, m];
            for (int i = 0; i < n; i++) for (int j = 0; j < m; j++) S[i, j] = Sim(ga[i], gb[j]);

            var D = new double[n + 1, m + 1];
            var ch = new int[n + 1, m + 1];   // 0 = A[i] 만 있음 · 1 = B[j] 만 있음 · 2 = 짝
            for (int i = n - 1; i >= 0; i--)
                for (int j = m - 1; j >= 0; j--)
                {
                    double best = D[i + 1, j]; int c = 0;
                    if (D[i, j + 1] > best) { best = D[i, j + 1]; c = 1; }
                    if (S[i, j] >= Threshold && D[i + 1, j + 1] + S[i, j] > best) { best = D[i + 1, j + 1] + S[i, j]; c = 2; }
                    D[i, j] = best; ch[i, j] = c;
                }

            var rows = new List<(string?, string?)>();
            int p = 0, q = 0;
            while (p < n || q < m)
            {
                if (p == n) { rows.Add((null, B[q++])); continue; }
                if (q == m) { rows.Add((A[p++], null)); continue; }
                switch (ch[p, q])
                {
                    case 2: rows.Add((A[p], B[q])); p++; q++; break;
                    case 1: rows.Add((null, B[q])); q++; break;
                    default: rows.Add((A[p], null)); p++; break;
                }
            }
            return rows;
        }
    }
}
