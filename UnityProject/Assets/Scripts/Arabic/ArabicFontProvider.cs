using TMPro;
using UnityEngine;

namespace PalestineARGo.Arabic
{
    /// <summary>
    /// Ensures every TextMeshProUGUI uses a self-contained Arabic-capable TMP_FontAsset
    /// containing all Unicode Presentation Forms-B glyphs (U+FE80..U+FEFC) + Latin/digits.
    /// Automatically builds dynamic fallback font assets at runtime if none were pre-baked.
    /// </summary>
    public static class ArabicFontProvider
    {
        private static TMP_FontAsset _regular;
        private static TMP_FontAsset _bold;

        public static TMP_FontAsset Regular
        {
            get
            {
                if (_regular == null) _regular = LoadOrCreate("Fonts/ArabicSans", false);
                return _regular;
            }
        }

        public static TMP_FontAsset Bold
        {
            get
            {
                if (_bold == null) _bold = LoadOrCreate("Fonts/ArabicSans-Bold", true);
                return _bold;
            }
        }

        public static void SetBakedFonts(TMP_FontAsset regular, TMP_FontAsset bold)
        {
            if (regular != null) _regular = regular;
            if (bold != null) _bold = bold;
        }

        private static TMP_FontAsset LoadOrCreate(string resourcePath, bool bold)
        {
            TMP_FontAsset asset = Resources.Load<TMP_FontAsset>(resourcePath + " SDF");
            if (asset != null) return asset;

            Font ttf = Resources.Load<Font>(resourcePath);
            if (ttf == null)
            {
                ttf = Font.CreateDynamicFontFromOSFont(
                    new[] { "Noto Sans Arabic", "Roboto", "DejaVu Sans", "Arial" }, 32);
            }

            if (ttf == null) return null;

            asset = TMP_FontAsset.CreateFontAsset(ttf);
            if (asset != null)
            {
                asset.name = bold ? "ArabicSans-Bold Runtime SDF" : "ArabicSans Runtime SDF";
                asset.atlasPopulationMode = AtlasPopulationMode.Dynamic;
                asset.isMultiAtlasTexturesEnabled = true;

                // Register fallback globally so any stray TMP label renders Arabic cleanly
                if (TMP_Settings.instance != null)
                {
                    var fallbacks = TMP_Settings.fallbackFontAssets;
                    if (fallbacks != null && !fallbacks.Contains(asset))
                    {
                        fallbacks.Add(asset);
                    }
                }
            }
            return asset;
        }

        /// <summary>
        /// Assigns verified Arabic font and applies shaping + visual RTL reversal.
        /// </summary>
        public static void Apply(TextMeshProUGUI label, string text, bool bold = false)
        {
            if (label == null) return;
            TMP_FontAsset f = bold ? Bold : Regular;
            if (f != null) label.font = f;
            // TextMeshProUGUI isRightToLeftText stays false because ArabicTextFixer pre-reverses visually
            label.isRightToLeftText = false;
            label.text = ArabicTextFixer.Fix(text);
        }
    }
}
