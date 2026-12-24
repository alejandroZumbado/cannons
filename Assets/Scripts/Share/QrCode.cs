using System;
using System.Collections.Generic;
using System.Text;

namespace Cannons.Share
{
    /// <summary>
    /// Minimal QR Code encoder (ISO/IEC 18004): byte mode, error correction level M, versions 1-10
    /// (up to 213 bytes, plenty for a share link). Written here instead of shipping ZXing.Net:
    /// no third-party DLL to download/license, and it runs the same in the editor, Android and WebGL.
    /// Follows the structure of Project Nayuki's reference generator (MIT). Verified by decoding the
    /// output with OpenCV (DJF QrCodeTests; copied from Deja Fight ecd1403); if you touch the tables, re-run that check.
    /// </summary>
    public sealed class QrCode
    {
        public const int MaxVersion = 10;

        /// Side length in modules (21 for version 1, +4 per version). No quiet zone included:
        /// whoever draws it must leave >= 4 light modules around it or phone cameras miss it.
        public int Size { get; }
        public int Version { get; }
        private readonly bool[,] _modules;     // [y, x], true = dark
        private readonly bool[,] _isFunction;

        /// True when the module at column x, row y is dark.
        public bool this[int x, int y] => _modules[y, x];

        // Level M only. Index = version (0 unused). From the standard's capacity table.
        private static readonly int[] EccCodewordsPerBlock = { -1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26 };
        private static readonly int[] NumEccBlocks = { -1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5 };
        private const int FormatBitsLevelM = 0;   // 2-bit level code: L=1, M=0, Q=3, H=2

        /// <summary>Encodes UTF-8 text at the smallest version that fits.</summary>
        /// <exception cref="ArgumentException">Text longer than version 10 can hold.</exception>
        public static QrCode Encode(string text)
        {
            if (text == null) throw new ArgumentNullException(nameof(text));
            byte[] data = Encoding.UTF8.GetBytes(text);
            for (int ver = 1; ver <= MaxVersion; ver++)
            {
                int countBits = ver <= 9 ? 8 : 16;
                if (4 + countBits + data.Length * 8 <= NumDataCodewords(ver) * 8)
                    return new QrCode(ver, BuildCodewords(data, ver, countBits));
            }
            throw new ArgumentException($"text too long for a version {MaxVersion} QR code ({data.Length} bytes)");
        }

        private QrCode(int version, byte[] dataCodewords)
        {
            Version = version;
            Size = version * 4 + 17;
            _modules = new bool[Size, Size];
            _isFunction = new bool[Size, Size];
            DrawFunctionPatterns();
            DrawCodewords(AddEccAndInterleave(dataCodewords));
            ApplyBestMask();
        }

        // ---- data codewords ----

        // Mode 0100 (byte) + count + bytes + terminator + byte padding + 0xEC/0x11 filler
        private static byte[] BuildCodewords(byte[] data, int ver, int countBits)
        {
            int capacityBits = NumDataCodewords(ver) * 8;
            var bits = new List<bool>(capacityBits);
            AppendBits(bits, 0x4, 4);
            AppendBits(bits, data.Length, countBits);
            foreach (byte b in data) AppendBits(bits, b, 8);
            AppendBits(bits, 0, Math.Min(4, capacityBits - bits.Count));
            AppendBits(bits, 0, (8 - bits.Count % 8) % 8);
            for (int pad = 0xEC; bits.Count < capacityBits; pad ^= 0xEC ^ 0x11) AppendBits(bits, pad, 8);

            var result = new byte[bits.Count / 8];
            for (int i = 0; i < bits.Count; i++)
                if (bits[i]) result[i >> 3] |= (byte)(1 << (7 - (i & 7)));
            return result;
        }

        private static void AppendBits(List<bool> bits, int value, int length)
        {
            for (int i = length - 1; i >= 0; i--) bits.Add(((value >> i) & 1) != 0);
        }

        // Modules left for data+ECC after the function patterns
        private static int NumRawDataModules(int ver)
        {
            int result = (16 * ver + 128) * ver + 64;
            if (ver >= 2)
            {
                int numAlign = ver / 7 + 2;
                result -= (25 * numAlign - 10) * numAlign - 55;
                if (ver >= 7) result -= 36;
            }
            return result;
        }

        private static int NumDataCodewords(int ver) =>
            NumRawDataModules(ver) / 8 - EccCodewordsPerBlock[ver] * NumEccBlocks[ver];

        // Splits data into blocks (short ones first), appends Reed-Solomon ECC to each, interleaves
        private byte[] AddEccAndInterleave(byte[] data)
        {
            int numBlocks = NumEccBlocks[Version];
            int blockEccLen = EccCodewordsPerBlock[Version];
            int rawCodewords = NumRawDataModules(Version) / 8;
            int numShortBlocks = numBlocks - rawCodewords % numBlocks;
            int shortBlockLen = rawCodewords / numBlocks;

            byte[] divisor = ReedSolomonDivisor(blockEccLen);
            var blocks = new byte[numBlocks][];
            for (int i = 0, k = 0; i < numBlocks; i++)
            {
                int datLen = shortBlockLen - blockEccLen + (i < numShortBlocks ? 0 : 1);
                byte[] ecc = ReedSolomonRemainder(data, k, datLen, divisor);
                // Short blocks get a placeholder byte so every block has the same length when interleaving
                var block = new byte[shortBlockLen + 1];
                Array.Copy(data, k, block, 0, datLen);
                Array.Copy(ecc, 0, block, block.Length - blockEccLen, blockEccLen);
                blocks[i] = block;
                k += datLen;
            }

            var result = new List<byte>(rawCodewords);
            for (int i = 0; i < shortBlockLen + 1; i++)
                for (int j = 0; j < numBlocks; j++)
                    if (i != shortBlockLen - blockEccLen || j >= numShortBlocks)   // skip the placeholder
                        result.Add(blocks[j][i]);
            return result.ToArray();
        }

        private static byte[] ReedSolomonDivisor(int degree)
        {
            var result = new byte[degree];
            result[degree - 1] = 1;
            int root = 1;
            for (int i = 0; i < degree; i++)
            {
                for (int j = 0; j < degree; j++)
                {
                    result[j] = GfMultiply(result[j], root);
                    if (j + 1 < degree) result[j] ^= result[j + 1];
                }
                root = GfMultiply(root, 0x02);
            }
            return result;
        }

        private static byte[] ReedSolomonRemainder(byte[] data, int offset, int length, byte[] divisor)
        {
            var result = new byte[divisor.Length];
            for (int n = 0; n < length; n++)
            {
                int factor = data[offset + n] ^ result[0];
                Array.Copy(result, 1, result, 0, result.Length - 1);
                result[result.Length - 1] = 0;
                for (int i = 0; i < result.Length; i++) result[i] ^= GfMultiply(divisor[i], factor);
            }
            return result;
        }

        // GF(2^8) with the QR polynomial x^8 + x^4 + x^3 + x^2 + 1
        private static byte GfMultiply(int x, int y)
        {
            int z = 0;
            for (int i = 7; i >= 0; i--)
            {
                z = (z << 1) ^ ((z >> 7) * 0x11D);
                z ^= ((y >> i) & 1) * x;
            }
            return (byte)z;
        }

        // ---- function patterns ----

        private void DrawFunctionPatterns()
        {
            for (int i = 0; i < Size; i++)
            {
                SetFunction(6, i, i % 2 == 0);
                SetFunction(i, 6, i % 2 == 0);
            }
            DrawFinder(3, 3);
            DrawFinder(Size - 4, 3);
            DrawFinder(3, Size - 4);

            int[] align = AlignmentPositions();
            int last = align.Length - 1;
            for (int i = 0; i < align.Length; i++)
                for (int j = 0; j < align.Length; j++)
                    if (!(i == 0 && j == 0 || i == 0 && j == last || i == last && j == 0))   // finder corners
                        DrawAlignment(align[i], align[j]);

            DrawFormatBits(0);   // reserves the area; redrawn with the chosen mask
            DrawVersion();
        }

        private void DrawFinder(int cx, int cy)
        {
            for (int dy = -4; dy <= 4; dy++)
                for (int dx = -4; dx <= 4; dx++)
                {
                    int dist = Math.Max(Math.Abs(dx), Math.Abs(dy));
                    int x = cx + dx, y = cy + dy;
                    if (x >= 0 && x < Size && y >= 0 && y < Size) SetFunction(x, y, dist != 2 && dist != 4);
                }
        }

        private void DrawAlignment(int cx, int cy)
        {
            for (int dy = -2; dy <= 2; dy++)
                for (int dx = -2; dx <= 2; dx++)
                    SetFunction(cx + dx, cy + dy, Math.Max(Math.Abs(dx), Math.Abs(dy)) != 1);
        }

        private int[] AlignmentPositions()
        {
            if (Version == 1) return new int[0];
            int numAlign = Version / 7 + 2;
            int step = (Version * 8 + numAlign * 3 + 5) / (numAlign * 4 - 4) * 2;
            var result = new int[numAlign];
            result[0] = 6;
            for (int i = 0; i < numAlign - 1; i++) result[numAlign - 1 - i] = Size - 7 - i * step;
            return result;
        }

        private void DrawFormatBits(int mask)
        {
            int data = FormatBitsLevelM << 3 | mask;
            int rem = data;
            for (int i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >> 9) * 0x537);
            int bits = (data << 10 | rem) ^ 0x5412;

            for (int i = 0; i <= 5; i++) SetFunction(8, i, Bit(bits, i));
            SetFunction(8, 7, Bit(bits, 6));
            SetFunction(8, 8, Bit(bits, 7));
            SetFunction(7, 8, Bit(bits, 8));
            for (int i = 9; i < 15; i++) SetFunction(14 - i, 8, Bit(bits, i));

            for (int i = 0; i < 8; i++) SetFunction(Size - 1 - i, 8, Bit(bits, i));
            for (int i = 8; i < 15; i++) SetFunction(8, Size - 15 + i, Bit(bits, i));
            SetFunction(8, Size - 8, true);   // the always-dark module
        }

        private void DrawVersion()
        {
            if (Version < 7) return;
            int rem = Version;
            for (int i = 0; i < 12; i++) rem = (rem << 1) ^ ((rem >> 11) * 0x1F25);
            int bits = Version << 12 | rem;
            for (int i = 0; i < 18; i++)
            {
                bool bit = Bit(bits, i);
                int a = Size - 11 + i % 3, b = i / 3;
                SetFunction(a, b, bit);
                SetFunction(b, a, bit);
            }
        }

        private void SetFunction(int x, int y, bool dark)
        {
            _modules[y, x] = dark;
            _isFunction[y, x] = true;
        }

        private static bool Bit(int value, int i) => ((value >> i) & 1) != 0;

        // ---- data placement and masking ----

        // Zigzag in 2-column strips from the bottom-right, skipping the vertical timing column
        private void DrawCodewords(byte[] data)
        {
            int i = 0;
            for (int right = Size - 1; right >= 1; right -= 2)
            {
                if (right == 6) right = 5;
                for (int vert = 0; vert < Size; vert++)
                    for (int j = 0; j < 2; j++)
                    {
                        int x = right - j;
                        bool upward = ((right + 1) & 2) == 0;
                        int y = upward ? Size - 1 - vert : vert;
                        if (!_isFunction[y, x] && i < data.Length * 8)
                        {
                            _modules[y, x] = Bit(data[i >> 3], 7 - (i & 7));
                            i++;
                        }
                    }
            }
        }

        private void ApplyBestMask()
        {
            int best = 0, bestPenalty = int.MaxValue;
            for (int mask = 0; mask < 8; mask++)
            {
                ApplyMask(mask);
                DrawFormatBits(mask);
                int penalty = Penalty();
                if (penalty < bestPenalty) { best = mask; bestPenalty = penalty; }
                ApplyMask(mask);   // XOR again = undo
            }
            ApplyMask(best);
            DrawFormatBits(best);
        }

        private void ApplyMask(int mask)
        {
            for (int y = 0; y < Size; y++)
                for (int x = 0; x < Size; x++)
                {
                    if (_isFunction[y, x]) continue;
                    bool invert;
                    switch (mask)
                    {
                        case 0: invert = (x + y) % 2 == 0; break;
                        case 1: invert = y % 2 == 0; break;
                        case 2: invert = x % 3 == 0; break;
                        case 3: invert = (x + y) % 3 == 0; break;
                        case 4: invert = (x / 3 + y / 2) % 2 == 0; break;
                        case 5: invert = x * y % 2 + x * y % 3 == 0; break;
                        case 6: invert = (x * y % 2 + x * y % 3) % 2 == 0; break;
                        default: invert = ((x + y) % 2 + x * y % 3) % 2 == 0; break;
                    }
                    if (invert) _modules[y, x] = !_modules[y, x];
                }
        }

        // Standard penalty rules (runs, 2x2 boxes, finder look-alikes, dark balance). Any mask gives a
        // valid code; the lowest penalty just scans more reliably.
        private int Penalty()
        {
            int result = 0;
            for (int a = 0; a < Size; a++)
            {
                result += RunPenalty(a, horizontal: true) + RunPenalty(a, horizontal: false);
                result += FinderLikePenalty(a, horizontal: true) + FinderLikePenalty(a, horizontal: false);
            }
            for (int y = 0; y < Size - 1; y++)
                for (int x = 0; x < Size - 1; x++)
                {
                    bool c = _modules[y, x];
                    if (c == _modules[y, x + 1] && c == _modules[y + 1, x] && c == _modules[y + 1, x + 1]) result += 3;
                }
            int dark = 0;
            foreach (bool m in _modules) if (m) dark++;
            int total = Size * Size;
            int k = (Math.Abs(dark * 20 - total * 10) + total - 1) / total - 1;
            return result + Math.Max(0, k) * 10;
        }

        private bool At(int line, int i, bool horizontal) => horizontal ? _modules[line, i] : _modules[i, line];

        private int RunPenalty(int line, bool horizontal)
        {
            int result = 0, run = 1;
            for (int i = 1; i < Size; i++)
            {
                if (At(line, i, horizontal) == At(line, i - 1, horizontal)) { run++; if (run == 5) result += 3; else if (run > 5) result++; }
                else run = 1;
            }
            return result;
        }

        // Dark-light-dark-dark-dark-light-dark with 4 light modules on one side (outside = light)
        private static readonly bool[] FinderLike = { true, false, true, true, true, false, true };

        private int FinderLikePenalty(int line, bool horizontal)
        {
            int result = 0;
            for (int start = 0; start + 7 <= Size; start++)
            {
                bool match = true;
                for (int k = 0; k < 7 && match; k++) match = At(line, start + k, horizontal) == FinderLike[k];
                if (!match) continue;
                if (LightRun(line, start - 4, start, horizontal) || LightRun(line, start + 7, start + 11, horizontal)) result += 40;
            }
            return result;
        }

        private bool LightRun(int line, int from, int to, bool horizontal)
        {
            for (int i = from; i < to; i++)
                if (i >= 0 && i < Size && At(line, i, horizontal)) return false;
            return true;
        }
    }
}
