using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Threading.Tasks;

public class Branches
{
    struct T
    {
        public int win, ends, open, three, two, one;
        public int basic => win > 0 ? 1000000 : ends >= 2 ? 100000 : ends * 3200 + three * 90 + two * 10 + one;
        public int tier => win > 0 ? 6 : ends >= 2 ? 5 : ends > 0 && open > 0 ? 4 : open >= 2 ? 3 : ends > 0 ? 2 : open > 0 ? 1 : 0;
    }

    // Evaluate lines using a center stone and 8 two-bit neighbors.
    // Only 0 (empty), 1 (own), and 2 (other or edge) are reachable.
    static T[] tab = new T[65536];
    static int[][] adj = new int[225][];
    static int[][] offs = new int[225][];
    static Branches()
    {
        for (int i = 0; i < 225; i++)
        {
            var a = new List<int>();
            var o = new List<int>();
            foreach (var d in new[]
            {
                1,
                15,
                16,
                14
            }

            )
                for (int j = -4; j <= 4; j++)
                {
                    int p = i + j * d;
                    if (j == 0)
                        continue;
                    if (p < 0 || p >= 225 || Math.Abs(p % 15 - i % 15) > 4)
                        o.Add(-1);
                    else
                    {
                        o.Add(p);
                        a.Add(p);
                    }
                }

            adj[i] = a.ToArray();
            offs[i] = o.ToArray();
        }

        for (int m = 0; m < 65536; m++)
        {
            int[] row = new int[9];
            row[4] = 1;
            int z = m;
            for (int j = 0; j < 9; j++)
                if (j != 4)
                {
                    row[j] = z & 3;
                    z >>= 2;
                }

            var t = new T();
            int mask = 0;
            var pairs = new HashSet<int>();
            int[] next = new int[9];
            for (int j = 0; j < 5; j++)
            {
                int cnt = 0, e = 0;
                bool ok = true;
                for (int k = j; k < j + 5; k++)
                {
                    if (row[k] > 1)
                        ok = false;
                    if (row[k] == 1)
                        cnt++;
                    else
                        e |= 1 << k;
                }

                if (!ok)
                    continue;
                if (cnt == 5)
                    t.win++;
                if (cnt == 4)
                    mask |= e;
                if (cnt == 3)
                {
                    t.three++;
                    if (pairs.Add(e))
                        for (int k = 0; k < 9; k++)
                            if ((e & (1 << k)) != 0 && ++next[k] == 2)
                                t.open = 1;
                }

                if (cnt == 2)
                    t.two++;
                if (cnt == 1)
                    t.one++;
            }

            for (; mask > 0; mask &= mask - 1)
                t.ends++;
            tab[m] = t;
        }
    }

    int[] b = new int[225];
    T[, ] val = new T[2, 225];
    static double[][] weights;
    T Calc(int p, int s)
    {
        T t = new T();
        int[] off = offs[p];
        for (int d = 0; d < 32; d += 8)
        {
            int m = 0;
            for (int k = d + 7; k >= d; k--)
            {
                int q = off[k];
                int x = q < 0 ? 3 : b[q];
                m = m * 4 + (x == s ? 1 : x == 0 ? 0 : 2);
            }

            var a = tab[m];
            t.win += a.win;
            t.ends += a.ends;
            t.open += a.open;
            t.three += a.three;
            t.two += a.two;
            t.one += a.one;
        }

        return t;
    }

    void Update(int p)
    {
        if (b[p] == 0)
        {
            val[0, p] = Calc(p, 1);
            val[1, p] = Calc(p, 2);
        }
    }

    public Branches()
    {
        for (int i = 0; i < 225; i++)
            Update(i);
    }

    void Put(int p, int s)
    {
        if (s != 0)
            nodes++;
        b[p] = s;
        Update(p);
        foreach (int i in adj[p])
            Update(i);
    }

    double[] Feat(int s)
    {
        double[] v = new double[19];
        v[0] = 1;
        for (int j = 0; j < 2; j++)
        {
            int a = j == 0 ? s : 1 - s;
            int off = 1 + j * 9;
            for (int i = 0; i < 225; i++)
                if (b[i] == 0)
                {
                    T t = val[a, i];
                    int r = t.tier;
                    if (r > 0)
                        v[off + r - 1]++;
                    v[off + 6] += t.three;
                    v[off + 7] += t.two;
                    v[off + 8] += t.one;
                }

            for (int i = off; i < off + 9; i++)
                v[i] = Math.Log(1 + v[i]);
        }

        return v;
    }

    static double dot(double[] w, double[] v)
    {
        double a = 0;
        for (int i = 0; i < v.Length; i++)
            a += v[i] * w[i];
        return a;
    }

    double Rank(int i, int s)
    {
        return val[s, i].basic + 0.94 * val[1 - s, i].basic - 0.01 * ((i / 15 - 7) * (i / 15 - 7) + (i % 15 - 7) * (i % 15 - 7));
    }

    int[] Top(int s, int n)
    {
        int[] ids = new int[n];
        double[] scores = new double[n];
        int count = 0;
        for (int i = 0; i < 225; i++)
            if (b[i] == 0)
            {
                double x = Rank(i, s);
                if (count == n && x <= scores[n - 1])
                    continue;
                int k = Math.Min(n - 1, count);
                while (k > 0 && scores[k - 1] < x)
                {
                    scores[k] = scores[k - 1];
                    ids[k] = ids[k - 1];
                    k--;
                }

                ids[k] = i;
                scores[k] = x;
                if (count < n)
                    count++;
            }

        if (count < n)
            Array.Resize(ref ids, count);
        return ids;
    }

    double Search(int s, int depth, double alpha, double beta)
    {
        if (depth == 0)
        {
            double v = 0;
            for (int i = 0; i < 225; i++)
                if (b[i] == 0)
                    v += val[s, i].basic * 1.15 - val[1 - s, i].basic;
            return v;
        }

        var moves = Top(s, 5);
        if (moves.Length == 0)
            return 0;
        foreach (int p in moves)
        {
            if (val[s, p].win > 0)
                return 1e8 + depth;
            Put(p, s + 1);
            double v = -Search(1 - s, depth - 1, -beta, -alpha);
            Put(p, 0);
            alpha = Math.Max(alpha, v);
            if (alpha >= beta)
                break;
        }

        return alpha;
    }

    int nodes, deep, opts, changes;
    bool second, take, flag, probe;
    int fast, slow, extraNodes;
    Random rng;
    static double[] penalty = new double[6];
    static int lessons;
    // Called just after placing p. Its cached value describes p before placement.
    int Danger(int s, int p)
    {
        if (val[s, p].ends > 0)
            return 0;
        int m = 0;
        for (int i = 0; i < 225; i++)
            if (b[i] == 0)
                m = Math.Max(m, val[1 - s, i].tier);
        return m;
    }

    // Learn the same three risk penalties used by D on the earlier ABC logs.
    static void Review()
    {
        int[] bad = new int[6], seen = new int[6];
        foreach (var line in File.ReadLines(Path.Combine(archive, "abc.txt")))
        {
            var l = line.Split(' ');
            if (l[2] == "-" || l[1].Contains("D"))
                continue;
            int lose = 1 - l[1].IndexOf(l[2]);
            var g = new Branches();
            for (int j = 5; j < l.Length; j++)
            {
                int p = int.Parse(l[j]), s = (j - 5) % 2;
                if (j >= 9 && s == lose)
                {
                    var ids = g.Top(s, 8);
                    if (!ids.Any(i => g.val[s, i].win > 0 || g.val[1 - s, i].win > 0 || g.val[s, i].ends >= 2))
                    {
                        g.Put(p, s + 1);
                        int risk = g.Danger(s, p);
                        g.Put(p, 0);
                        seen[risk]++;
                        if (risk >= 3 && j + 1 < l.Length)
                        {
                            g.Put(p, s + 1);
                            int reply = int.Parse(l[j + 1]);
                            bool hit = g.val[1 - s, reply].tier >= 3;
                            g.Put(p, 0);
                            if (hit && ids.Any(i =>
                            {
                                g.Put(i, s + 1);
                                int a = g.Danger(s, i);
                                g.Put(i, 0);
                                return a < 3;
                            }))
                            {
                                bad[risk]++;
                                lessons++;
                                break;
                            }
                        }
                    }
                }

                g.Put(p, s + 1);
            }
        }

        for (int k = 0; k < 6; k++)
            penalty[k] = 2.0 * bad[k] / (seen[k] + 5);
        Console.WriteLine(lessons + " " + string.Join(" ", penalty));
    }

    // The flag belongs to this position. The actual choice also depends on the previous turn.
    int Hybrid(int s, int[] ids, char role)
    {
        int n = ids.Length;
        double[] a = new double[n], c = new double[n], v = new double[n];
        for (int j = 0; j < n; j++)
        {
            int p = ids[j];
            double r = Rank(p, s);
            Put(p, s + 1);
            var f = Feat(s);
            int risk = Danger(s, p);
            a[j] = dot(weights[0], f) - penalty[risk];
            c[j] = Math.Log(1 + r) - 2 / (1 + Math.Exp(-dot(weights[1], f))) - (risk >= 5 ? 100 : 0) - penalty[risk];
            Put(p, 0);
        }

        int first = Array.IndexOf(a, a.Max());
        bool hard = n > 1 && (a.OrderByDescending(x => x).Take(2).Aggregate((x, y) => x - y) < 0.25 || c[first] < c.Max() - 1);
        if (!second)
            take = role == 'R' ? rng.Next(2) == 0 : hard;
        else
            take = !take;
        second = !second;
        opts++;
        flag = hard;
        fast = ids[first];
        if (!take && !probe)
            return ids[first];
        deep++;
        int beforeSearch = nodes;
        for (int j = 0; j < n; j++)
        {
            int p = ids[j];
            Put(p, s + 1);
            v[j] = -Search(1 - s, 2, -1e99, 1e99);
            Put(p, 0);
        }

        extraNodes = nodes - beforeSearch;
        int best = Array.IndexOf(v, v.Max());
        pure = ids[best];
        if (best != first)
        {
            for (int j = 0; j < n; j++)
                v[j] += Math.Clamp(c[j] - c.Max(), -100, 0) * 50;
            best = Array.IndexOf(v, v.Max());
        }

        if (first != best)
            changes++;
        slow = ids[best];
        return take ? slow : fast;
    }

    int Move(int s, char role)
    {
        int[] ids = Top(s, role == 'A' ? 225 : 8);
        foreach (int p in ids)
            if (val[s, p].win > 0)
                return p;
        foreach (int p in ids)
            if (val[1 - s, p].win > 0)
                return p;
        foreach (int p in ids)
            if (val[s, p].ends >= 2)
                return p;
        if (role == 'D' || role == 'R')
            return Hybrid(s, ids, role);
        if (role == 'E')
            return ids[0];
        int best = ids[0];
        double high = -1e99;
        foreach (int p in ids)
        {
            double r = Rank(p, s);
            Put(p, s + 1);
            double x;
            if (role == 'J')
                x = -Search(1 - s, 1, -1e99, 1e99);
            else if (role == 'B')
            {
                x = 0;
                for (int d = 0; d <= 2; d++)
                    x = -Search(1 - s, d, -1e99, 1e99) + 0.01 * x;
            }
            else if (role == 'A')
                x = dot(weights[0], Feat(s)) + r * 1e-9;
            else
            {
                bool fork = false;
                int cnt = 0;
                for (int i = 0; i < 225; i++)
                    if (b[i] == 0)
                    {
                        if (val[1 - s, i].ends >= 2 && val[s, p].ends == 0)
                            fork = true;
                        if (val[1 - s, i].tier >= 3)
                            cnt++;
                    }

                x = Math.Log(1 + r) - (fork ? 100 : 0) - cnt * 0.28;
                if (role == 'C')
                    x -= 2 / (1 + Math.Exp(-dot(weights[1], Feat(s))));
            }

            Put(p, 0);
            if (x > high)
            {
                best = p;
                high = x;
            }
        }

        return best;
    }

    static void OldReplay()
    {
        var lines = File.ReadAllLines(Path.Combine(archive, "dcup.txt")).Where(l => l.Split(' ')[1].Contains("D")).ToArray();
        string[] result = new string[lines.Length];
        Parallel.For(0, lines.Length, new ParallelOptions { MaxDegreeOfParallelism = 8 }, i =>
        {
            var l = lines[i].Split(' ');
            string pair = l[1];
            int me = pair.IndexOf('D');
            int[] h = l.Skip(12).Select(int.Parse).ToArray();
            int n = int.Parse(l[8]);
            if (n == 0)
            {
                result[i] = "skip";
                return;
            }

            int target = 1 + new Random(81773 + i * 4093).Next(n);
            var g = new Branches();
            g.rng = new Random(0);
            bool past = false;
            string meta = "";
            char win = '-';
            var moves = new List<int>();
            for (int j = 0; j < 225; j++)
            {
                int s = j % 2;
                int p;
                if (!past)
                {
                    p = h[j];
                    if (j >= 4 && s == me)
                    {
                        g.probe = true;
                        int pick = g.Move(s, 'D');
                        g.probe = false;
                        if (pick != p)
                            throw new Exception("mismatch");
                        if (g.opts == target)
                        {
                            past = true;
                            meta = string.Join(" ", l[0], pair, l[2], j, g.flag ? 1 : 0, g.take ? 1 : 0, g.fast, g.slow);
                            p = g.take ? g.fast : g.slow;
                        }
                    }
                }
                else
                    p = g.Move(s, pair[s]);
                if (g.b[p] != 0)
                    throw new Exception();
                moves.Add(p);
                if (g.val[s, p].win > 0)
                {
                    win = pair[s];
                    break;
                }

                g.Put(p, s + 1);
            }

            result[i] = meta + " " + win + " " + string.Join(" ", moves);
        });
        if (!result.SequenceEqual(File.ReadAllLines(Path.Combine(archive, "audit.txt"))))
            throw new InvalidDataException("Mismatch in archive replay");
        Console.WriteLine("Historical replay matches all rows.");
    }

    // V follows exactly the same top-five rule and terminal checks as T.
    // Call with two remaining plies, giving an odd total number of moves.
    int pure;
    static string archive;
    double RegressionSearch(int side, int depth, double alpha, double beta)
    {
        if (depth == 0)
            return b.Contains(0) ? -dot(weights[0], Feat(1 - side)) : 0;
        var moves = Top(side, 5);
        if (moves.Length == 0)
            return 0;
        foreach (int p in moves)
        {
            if (val[side, p].win > 0)
                return 1e8 + depth;
            Put(p, side + 1);
            double v = -RegressionSearch(1 - side, depth - 1, -beta, -alpha);
            Put(p, 0);
            alpha = Math.Max(alpha, v);
            if (alpha >= beta)
                break;
        }

        return alpha;
    }

    int ExtraChoice(int s, bool regression)
    {
        double high = double.NegativeInfinity;
        int best = -1;
        foreach (int p in Top(s, 8))
        {
            Put(p, s + 1);
            double score = regression ? -RegressionSearch(1 - s, 2, -1e99, 1e99) - penalty[Danger(s, p)] : -Search(1 - s, 0, -1e99, 1e99);
            Put(p, 0);
            if (score > high)
            {
                high = score;
                best = p;
            }
        }

        return best;
    }

    // Continue from a clean reconstruction, carrying only the scheduling state.
    // No evaluation cache or RNG state crosses arms. The tested players are deterministic.
    string ContinueFrom(List<int> prefix, string pair, int choice)
    {
        var g = new Branches();
        g.rng = new Random(0);
        g.second = second;
        g.take = take;
        var line = new List<int>(prefix);
        for (int j = 0; j < prefix.Count; j++)
            g.Put(prefix[j], j % 2 + 1);
        char winner = '-';
        for (int j = prefix.Count; j < 225; j++)
        {
            int s = j % 2;
            int p = j == prefix.Count ? choice : g.Move(s, pair[s]);
            if (p < 0 || g.b[p] != 0)
                throw new InvalidDataException("Illegal move");
            line.Add(p);
            if (g.val[s, p].win > 0)
            {
                winner = pair[s];
                break;
            }

            g.Put(p, s + 1);
        }

        return winner + " " + string.Join(" ", line);
    }

    // A certificate is a single legal reply after which the opponent has
    // two distinct winning cells and we have none. Only used on quiet roots.
    bool Refutes(int s, int p, int q)
    {
        if (q < 0 || p == q || b[q] != 0)
            return false;
        Put(p, s + 1);
        bool fork = val[1 - s, q].ends >= 2;
        if (fork)
        {
            Put(q, 2 - s);
            for (int k = 0; k < 225; k++)
                if (b[k] == 0 && val[s, k].win > 0)
                {
                    fork = false;
                    break;
                }
            Put(q, 0);
        }
        Put(p, 0);
        return fork;
    }

    int Witness(int s, int p)
    {
        // An added enemy stone cannot create a new winning line for our opponent.
        for (int q = 0; q < 225; q++)
            if (b[q] == 0 && val[1 - s, q].ends >= 2 && Refutes(s, p, q))
                return q;
        return -1;
    }

    int ApplyWitness(int s, int[] ids, int q)
    {
        for (int k = 0; k < 7; k++)
            if (!Refutes(s, ids[k], q))
                return ids[k];
        return ids[0];
    }

    string Diagnostic(int s, List<int> prefix, string pair, string id,
                      Dictionary<int,string> memo)
    {
        var ids = Top(s, 8);
        if (ids.Length != 8) throw new InvalidDataException("less than eight cells");
        int start = nodes;
        int qx = Witness(s, ids[7]);
        int x = ApplyWitness(s, ids, qx);
        int cx = nodes - start;
        start = nodes;
        int ql = Witness(s, ids[0]);
        int l = ApplyWitness(s, ids, ql);
        int cl = nodes - start;
        string tag = string.Join(" ", id, pair, extraNodes, qx, ql, cx, cl, string.Join(",", ids));
        var lines = new List<string>();
        int n = 0;
        foreach (int p in new[]{ids[0], x, l})
        {
            if (!memo.ContainsKey(p))
                memo[p] = ContinueFrom(prefix, pair, p);
            lines.Add(tag + " " + "GXL"[n++] + " " + memo[p]);
        }
        return string.Join("\n", lines);
    }

    static string RunLine(string assignment, string[] probes = null, int offset = -1)
    {
        var f = assignment.Split(' ');
        string pair = f[1];
        int target = int.Parse(f[2]);
        var h = f.Skip(3).Select(int.Parse).ToArray();
        var g = new Branches();
        g.rng = new Random(0);
        var prefix = new List<int>();
        for (int j = 0; j < 225; j++)
        {
            int s = j % 2;
            g.probe = pair[s] == 'D' && g.opts + 1 == target;
            int p = j < 4 ? h[j] : g.Move(s, pair[s]);
            if (g.opts == target)
            {
                var choices = new[]
                {
                    g.fast,
                    g.ExtraChoice(s, false),
                    g.pure,
                    g.ExtraChoice(s, true),
                    g.slow
                };
                var memo = new Dictionary<int, string>();
                var lines = new List<string>();
                for (int k = 0; k < 5; k++)
                {
                    int q = choices[k];
                    if (!memo.ContainsKey(q))
                        memo[q] = g.ContinueFrom(prefix, pair, q);
                    lines.Add(string.Join(" ", f[0], pair, target, j, g.flag ? 1 : 0, g.take ? 1 : 0, "FSTVD"[k], memo[q]));
                }

                if (probes != null)
                    probes[offset] = g.Diagnostic(s, prefix, pair, f[0], memo);
                return string.Join("\n", lines);
            }

            if (g.val[s, p].win > 0)
                break;
            prefix.Add(p);
            g.Put(p, s + 1);
        }

        if (probes != null)
            probes[offset] = f[0] + " " + pair + " skip";
        return f[0] + " " + pair + " skip";
    }

    static void LoadStudy(string root)
    {
        System.Globalization.CultureInfo.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
        archive = Path.Combine(root, "data", "archive");
        weights = File.ReadAllLines(Path.Combine(archive, "weights.txt")).Select(l => l.Split(' ').Select(double.Parse).ToArray()).ToArray();
        lessons = 0;
        Review();
    }

    public static void Holdout(string root, string output, string evidence)
    {
        LoadStudy(root);
        var design = File.ReadAllLines(Path.Combine(root, "data", "v03", "design.txt"));
        var results = new string[design.Length];
        var probes = new string[design.Length];
        Parallel.For(0, results.Length, new ParallelOptions { MaxDegreeOfParallelism = 8 },
            i => results[i] = RunLine(design[i], probes, i));
        File.WriteAllLines(output, results);
        File.WriteAllLines(evidence, probes);
    }

    public static void Run(string root, string output)
    {
        LoadStudy(root);
        OldReplay();
        var design = File.ReadAllLines(Path.Combine(root, "data", "design.txt"));
        var results = new string[design.Length];
        Parallel.For(0, results.Length, new ParallelOptions { MaxDegreeOfParallelism = 8 }, i => results[i] = RunLine(design[i]));
        File.WriteAllLines(output, results);
    }
}