using PalestineARGo.Arabic;
using TMPro;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UI;

namespace PalestineARGo.UI
{
    /// <summary>
    /// Procedural, 100% self-contained UI sprite & element factory for Palestine AR Go.
    /// Generates rounded dark-glass panels with golden heritage borders, circular radar discs,
    /// and Arabic RTL-ready TextMeshProUGUI controls with zero external image dependencies.
    /// </summary>
    public static class HeritageUIBuilder
    {
        public static readonly Color DarkGlass = new Color(0.06f, 0.11f, 0.09f, 0.90f);
        public static readonly Color OliveButton = new Color(0.18f, 0.34f, 0.22f, 0.96f);
        public static readonly Color CrimsonAccent = new Color(0.68f, 0.15f, 0.18f, 0.96f);
        public static readonly Color Gold = new Color(0.94f, 0.75f, 0.24f, 1.0f);
        public static readonly Color Ivory = new Color(0.96f, 0.93f, 0.85f, 1.0f);
        public static readonly Color MutedIvory = new Color(0.80f, 0.79f, 0.72f, 1.0f);

        private static Sprite _roundedPanelSprite;
        private static Sprite _circleSprite;
        private static Sprite _ringSprite;

        public static Sprite RoundedPanelSprite
        {
            get
            {
                if (_roundedPanelSprite == null)
                {
                    _roundedPanelSprite = Resources.Load<Sprite>("UI/RoundedPanel");
                    if (_roundedPanelSprite == null) _roundedPanelSprite = CreateRoundedRectSprite(64, 14, 2);
                }
                return _roundedPanelSprite;
            }
        }

        public static Sprite CircleSprite
        {
            get
            {
                if (_circleSprite == null)
                {
                    _circleSprite = Resources.Load<Sprite>("UI/Circle");
                    if (_circleSprite == null) _circleSprite = CreateCircleSprite(96, false);
                }
                return _circleSprite;
            }
        }

        public static Sprite RingSprite
        {
            get
            {
                if (_ringSprite == null)
                {
                    _ringSprite = Resources.Load<Sprite>("UI/Ring");
                    if (_ringSprite == null) _ringSprite = CreateCircleSprite(96, true);
                }
                return _ringSprite;
            }
        }

        private static Sprite CreateRoundedRectSprite(int size, int radius, int border)
        {
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.wrapMode = TextureWrapMode.Clamp;
            var cols = new Color32[size * size];
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float dx = Mathf.Max(0, Mathf.Max(radius - x, x - (size - 1 - radius)));
                    float dy = Mathf.Max(0, Mathf.Max(radius - y, y - (size - 1 - radius)));
                    float dist = Mathf.Sqrt(dx * dx + dy * dy);
                    if (dist <= radius + 0.5f)
                    {
                        float alpha = Mathf.Clamp01(radius + 0.5f - dist);
                        cols[y * size + x] = new Color(1f, 1f, 1f, alpha);
                    }
                    else
                    {
                        cols[y * size + x] = new Color32(0, 0, 0, 0);
                    }
                }
            }
            tex.SetPixels32(cols);
            tex.Apply();
            return Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f), 100f, 0,
                SpriteMeshType.FullRect, new Vector4(radius + 2, radius + 2, radius + 2, radius + 2));
        }

        private static Sprite CreateCircleSprite(int size, bool hollow)
        {
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            tex.wrapMode = TextureWrapMode.Clamp;
            float c = (size - 1) * 0.5f;
            float rOuter = c - 1.5f;
            float rInner = hollow ? rOuter - size * 0.10f : 0f;
            var cols = new Color32[size * size];
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float d = Vector2.Distance(new Vector2(x, y), new Vector2(c, c));
                    float a = 0f;
                    if (hollow)
                    {
                        float outerA = Mathf.Clamp01(rOuter + 0.8f - d);
                        float innerA = Mathf.Clamp01(d - rInner + 0.8f);
                        a = outerA * innerA;
                    }
                    else
                    {
                        a = Mathf.Clamp01(rOuter + 0.8f - d);
                    }
                    cols[y * size + x] = new Color(1f, 1f, 1f, a);
                }
            }
            tex.SetPixels32(cols);
            tex.Apply();
            return Sprite.Create(tex, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f));
        }

        public static RectTransform CreatePanel(Transform parent, string name, Color bgColor, bool addGoldBorder = true)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Image));
            go.transform.SetParent(parent, false);
            var img = go.GetComponent<Image>();
            img.sprite = RoundedPanelSprite;
            img.type = Image.Type.Sliced;
            img.color = bgColor;
            if (addGoldBorder)
            {
                var outline = go.AddComponent<Outline>();
                outline.effectColor = new Color(Gold.r, Gold.g, Gold.b, 0.72f);
                outline.effectDistance = new Vector2(2f, -2f);
            }
            return go.GetComponent<RectTransform>();
        }

        public static TextMeshProUGUI CreateRtlText(Transform parent, string name, string textAr, float fontSize,
            Color color, TextAlignmentOptions align = TextAlignmentOptions.Center, bool bold = false)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(TextMeshProUGUI));
            go.transform.SetParent(parent, false);
            var tmp = go.GetComponent<TextMeshProUGUI>();
            tmp.fontSize = fontSize;
            tmp.color = color;
            tmp.alignment = align;
            tmp.textWrappingMode = TextWrappingModes.Normal;
            tmp.overflowMode = TextOverflowModes.Overflow;
            tmp.raycastTarget = false;
            ArabicFontProvider.Apply(tmp, textAr, bold);
            return tmp;
        }

        public static Button CreateButton(Transform parent, string name, string labelAr, Color bgColor,
            float fontSize, UnityAction onClick, Color? textColor = null)
        {
            var rt = CreatePanel(parent, name, bgColor, true);
            var btn = rt.gameObject.AddComponent<Button>();
            var colors = btn.colors;
            colors.normalColor = Color.white;
            colors.highlightedColor = new Color(1.08f, 1.08f, 1.08f, 1f);
            colors.pressedColor = new Color(0.84f, 0.84f, 0.84f, 1f);
            btn.colors = colors;
            if (onClick != null) btn.onClick.AddListener(onClick);

            var txt = CreateRtlText(rt, "Label", labelAr, fontSize, textColor ?? Ivory, TextAlignmentOptions.Center, true);
            var trt = txt.rectTransform;
            trt.anchorMin = Vector2.zero;
            trt.anchorMax = Vector2.one;
            trt.offsetMin = new Vector2(10, 4);
            trt.offsetMax = new Vector2(-10, -4);
            return btn;
        }

        public static void Stretch(RectTransform rt, Vector2 anchorMin, Vector2 anchorMax, Vector2 offsetMin, Vector2 offsetMax)
        {
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.offsetMin = offsetMin;
            rt.offsetMax = offsetMax;
        }
    }
}
