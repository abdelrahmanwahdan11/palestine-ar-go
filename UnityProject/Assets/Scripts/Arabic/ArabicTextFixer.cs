using System;
using System.Collections.Generic;
using System.Text;

namespace PalestineARGo.Arabic
{
    /// <summary>
    /// Self-contained Arabic contextual shaper and visual RTL reorderer for Unity TextMeshProUGUI.
    /// Converts logical UTF-16 Arabic strings into Unicode Presentation Forms-B glyphs
    /// (Isolated, Initial, Medial, Final + Lam-Alef ligatures) and reverses RTL runs while
    /// preserving embedded Latin words, brand names, and digits in LTR order.
    /// </summary>
    public static class ArabicTextFixer
    {
        private struct ArabicGlyphForms
        {
            public readonly char Isolated;
            public readonly char Final;
            public readonly char Initial;
            public readonly char Medial;
            public readonly bool CanJoinNext;

            public ArabicGlyphForms(char isolated, char final, char initial, char medial, bool canJoinNext)
            {
                Isolated = isolated;
                Final = final;
                Initial = initial;
                Medial = medial;
                CanJoinNext = canJoinNext;
            }
        }

        // Complete standard Arabic letter mapping to Unicode Presentation Forms-B (U+FE80..U+FEFC)
        private static readonly Dictionary<char, ArabicGlyphForms> ShapingTable = new Dictionary<char, ArabicGlyphForms>
        {
            { '\u0621', new ArabicGlyphForms('\uFE80', '\uFE80', '\uFE80', '\uFE80', false) }, // HAMZA ء
            { '\u0622', new ArabicGlyphForms('\uFE81', '\uFE82', '\uFE81', '\uFE82', false) }, // ALEF MADDA آ
            { '\u0623', new ArabicGlyphForms('\uFE83', '\uFE84', '\uFE83', '\uFE84', false) }, // ALEF HAMZA ABOVE أ
            { '\u0624', new ArabicGlyphForms('\uFE85', '\uFE86', '\uFE85', '\uFE86', false) }, // WAW HAMZA ؤ
            { '\u0625', new ArabicGlyphForms('\uFE87', '\uFE88', '\uFE87', '\uFE88', false) }, // ALEF HAMZA BELOW إ
            { '\u0626', new ArabicGlyphForms('\uFE89', '\uFE8A', '\uFE8B', '\uFE8C', true)  }, // YEH HAMZA ئ
            { '\u0627', new ArabicGlyphForms('\uFE8D', '\uFE8E', '\uFE8D', '\uFE8E', false) }, // ALEF ا
            { '\u0628', new ArabicGlyphForms('\uFE8F', '\uFE90', '\uFE91', '\uFE92', true)  }, // BEH ب
            { '\u0629', new ArabicGlyphForms('\uFE93', '\uFE94', '\uFE93', '\uFE94', false) }, // TEH MARBUTA ة
            { '\u062A', new ArabicGlyphForms('\uFE95', '\uFE96', '\uFE97', '\uFE98', true)  }, // TEH ت
            { '\u062B', new ArabicGlyphForms('\uFE99', '\uFE9A', '\uFE9B', '\uFE9C', true)  }, // THEH ث
            { '\u062C', new ArabicGlyphForms('\uFE9D', '\uFE9E', '\uFE9F', '\uFEA0', true)  }, // JEEM ج
            { '\u062D', new ArabicGlyphForms('\uFEA1', '\uFEA2', '\uFEA3', '\uFEA4', true)  }, // HAH ح
            { '\u062E', new ArabicGlyphForms('\uFEA5', '\uFEA6', '\uFEA7', '\uFEA8', true)  }, // KHAH خ
            { '\u062F', new ArabicGlyphForms('\uFEA9', '\uFEAA', '\uFEA9', '\uFEAA', false) }, // DAL د
            { '\u0630', new ArabicGlyphForms('\uFEAB', '\uFEAC', '\uFEAB', '\uFEAC', false) }, // THAL ذ
            { '\u0631', new ArabicGlyphForms('\uFEAD', '\uFEAE', '\uFEAD', '\uFEAE', false) }, // REH ر
            { '\u0632', new ArabicGlyphForms('\uFEAF', '\uFEB0', '\uFEAF', '\uFEB0', false) }, // ZAIN ز
            { '\u0633', new ArabicGlyphForms('\uFEB1', '\uFEB2', '\uFEB3', '\uFEB4', true)  }, // SEEN س
            { '\u0634', new ArabicGlyphForms('\uFEB5', '\uFEB6', '\uFEB7', '\uFEB8', true)  }, // SHEEN ش
            { '\u0635', new ArabicGlyphForms('\uFEB9', '\uFEBA', '\uFEBB', '\uFEBC', true)  }, // SAD ص
            { '\u0636', new ArabicGlyphForms('\uFEBD', '\uFEBE', '\uFEBF', '\uFEC0', true)  }, // DAD ض
            { '\u0637', new ArabicGlyphForms('\uFEC1', '\uFEC2', '\uFEC3', '\uFEC4', true)  }, // TAH ط
            { '\u0638', new ArabicGlyphForms('\uFEC5', '\uFEC6', '\uFEC7', '\uFEC8', true)  }, // ZAH ظ
            { '\u0639', new ArabicGlyphForms('\uFEC9', '\uFECA', '\uFECB', '\uFECC', true)  }, // AIN ع
            { '\u063A', new ArabicGlyphForms('\uFECD', '\uFECE', '\uFECF', '\uFED0', true)  }, // GHAIN غ
            { '\u0640', new ArabicGlyphForms('\u0640', '\u0640', '\u0640', '\u0640', true)  }, // TATWEEL ـ
            { '\u0641', new ArabicGlyphForms('\uFED1', '\uFED2', '\uFED3', '\uFED4', true)  }, // FEH ف
            { '\u0642', new ArabicGlyphForms('\uFED5', '\uFED6', '\uFED7', '\uFED8', true)  }, // QAF ق
            { '\u0643', new ArabicGlyphForms('\uFED9', '\uFEDA', '\uFEDB', '\uFEDC', true)  }, // KAF ك
            { '\u0644', new ArabicGlyphForms('\uFEDD', '\uFEDE', '\uFEDF', '\uFEE0', true)  }, // LAM ل
            { '\u0645', new ArabicGlyphForms('\uFEE1', '\uFEE2', '\uFEE3', '\uFEE4', true)  }, // MEEM م
            { '\u0646', new ArabicGlyphForms('\uFEE5', '\uFEE6', '\uFEE7', '\uFEE8', true)  }, // NOON ن
            { '\u0647', new ArabicGlyphForms('\uFEE9', '\uFEEA', '\uFEEB', '\uFEEC', true)  }, // HEH ه
            { '\u0648', new ArabicGlyphForms('\uFEED', '\uFEEE', '\uFEED', '\uFEEE', false) }, // WAW و
            { '\u0649', new ArabicGlyphForms('\uFEEF', '\uFEF0', '\uFEEF', '\uFEF0', false) }, // ALEF MAKSURA ى
            { '\u064A', new ArabicGlyphForms('\uFEF1', '\uFEF2', '\uFEF3', '\uFEF4', true)  }, // YEH ي
        };

        /// <summary>
        /// Shapes and reverses Arabic text for proper RTL visual rendering inside TextMeshProUGUI.
        /// Supports multi-line text, Lam-Alef ligatures, mirrored parentheses, and embedded LTR runs.
        /// </summary>
        public static string Fix(string input, bool stripTashkeel = true)
        {
            if (string.IsNullOrEmpty(input))
                return string.Empty;

            if (!ContainsArabic(input))
                return input;

            string[] lines = input.Split('\n');
            var output = new StringBuilder(input.Length + 16);
            for (int i = 0; i < lines.Length; i++)
            {
                if (i > 0) output.Append('\n');
                string line = lines[i].TrimEnd('\r');
                output.Append(ContainsArabic(line) ? FixSingleLine(line, stripTashkeel) : line);
            }
            return output.ToString();
        }

        public static bool ContainsArabic(string text)
        {
            if (string.IsNullOrEmpty(text)) return false;
            for (int i = 0; i < text.Length; i++)
            {
                char c = text[i];
                if ((c >= '\u0600' && c <= '\u06FF') ||
                    (c >= '\u0750' && c <= '\u077F') ||
                    (c >= '\uFE70' && c <= '\uFEFC'))
                {
                    return true;
                }
            }
            return false;
        }

        private static bool IsTashkeel(char c)
        {
            return (c >= '\u064B' && c <= '\u065F') || c == '\u0670';
        }

        private static bool TryGetLamAlefLigature(char alefVariant, bool joinedPrev, out char ligature)
        {
            switch (alefVariant)
            {
                case '\u0622': ligature = joinedPrev ? '\uFEF6' : '\uFEF5'; return true; // لآ
                case '\u0623': ligature = joinedPrev ? '\uFEF8' : '\uFEF7'; return true; // لأ
                case '\u0625': ligature = joinedPrev ? '\uFEFA' : '\uFEF9'; return true; // لإ
                case '\u0627': ligature = joinedPrev ? '\uFEFC' : '\uFEFB'; return true; // لا
                default: ligature = '\0'; return false;
            }
        }

        private static string FixSingleLine(string line, bool stripTashkeel)
        {
            // Step 1: Optionally strip diacritics so contextual neighbor inspection is exact
            var clean = new List<char>(line.Length);
            for (int i = 0; i < line.Length; i++)
            {
                char c = line[i];
                if (stripTashkeel && IsTashkeel(c)) continue;
                clean.Add(c);
            }

            // Step 2: Contextual shaping + Lam-Alef ligatures (in logical order)
            var shaped = new List<char>(clean.Count);
            bool prevJoinedOut = false;

            for (int i = 0; i < clean.Count; i++)
            {
                char cur = clean[i];
                if (!ShapingTable.TryGetValue(cur, out ArabicGlyphForms forms))
                {
                    shaped.Add(MirrorBracket(cur));
                    prevJoinedOut = false;
                    continue;
                }

                // Handle Lam-Alef ligatures (ل + آ/أ/إ/ا)
                if (cur == '\u0644' && i + 1 < clean.Count &&
                    TryGetLamAlefLigature(clean[i + 1], prevJoinedOut, out char ligature))
                {
                    shaped.Add(ligature);
                    prevJoinedOut = false; // Lam-Alef never joins to the next letter
                    i++;
                    continue;
                }

                bool nextJoins = i + 1 < clean.Count && ShapingTable.ContainsKey(clean[i + 1]);
                bool joinPrev = prevJoinedOut;
                bool joinNext = forms.CanJoinNext && nextJoins;

                char glyph;
                if (joinPrev && joinNext) glyph = forms.Medial;
                else if (joinPrev) glyph = forms.Final;
                else if (joinNext) glyph = forms.Initial;
                else glyph = forms.Isolated;

                shaped.Add(glyph);
                prevJoinedOut = forms.CanJoinNext;
            }

            // Step 3: Reverse full line visually into RTL order while keeping embedded LTR runs (Latin/digits) intact
            var visual = new StringBuilder(shaped.Count);
            int idx = shaped.Count - 1;
            while (idx >= 0)
            {
                char c = shaped[idx];
                if (IsLtrRunChar(c))
                {
                    int end = idx;
                    while (idx >= 0 && IsLtrRunContinuation(shaped[idx], idx > 0 ? shaped[idx - 1] : ' '))
                    {
                        idx--;
                    }
                    // Allow leading '+' or '-' directly preceding a digit/letter (e.g. "+100 XP")
                    if (idx >= 0 && (shaped[idx] == '+' || shaped[idx] == '-') &&
                        idx + 1 <= end && IsLtrRunChar(shaped[idx + 1]))
                    {
                        idx--;
                    }
                    // Trim trailing spaces/punctuation captured at left boundary
                    int start = idx + 1;
                    while (start < end && (shaped[start] == ' ' || shaped[start] == '.'))
                    {
                        start++;
                    }
                    for (int k = start; k <= end; k++)
                    {
                        visual.Append(shaped[k]);
                    }
                    idx = start - 1;
                }
                else
                {
                    visual.Append(c);
                    idx--;
                }
            }

            return visual.ToString();
        }

        private static bool IsLtrRunChar(char c)
        {
            return (c >= 'A' && c <= 'Z') ||
                   (c >= 'a' && c <= 'z') ||
                   (c >= '0' && c <= '9');
        }

        private static bool IsLtrRunContinuation(char c, char nextLeft)
        {
            if (IsLtrRunChar(c)) return true;
            if ((c == '.' || c == ':' || c == '-' || c == '/' || c == '_' || c == '+' || c == '%') &&
                IsLtrRunChar(nextLeft))
                return true;
            // Allow single internal space between two Latin words (e.g. "Palestine AR Go")
            if (c == ' ' && IsLtrRunChar(nextLeft))
                return true;
            return false;
        }

        private static char MirrorBracket(char c)
        {
            switch (c)
            {
                case '(': return ')';
                case ')': return '(';
                case '[': return ']';
                case ']': return '[';
                case '{': return '}';
                case '}': return '{';
                case '<': return '>';
                case '>': return '<';
                default: return c;
            }
        }
    }
}
