using PalestineARGo.Arabic;
using PalestineARGo.Audio;
using PalestineARGo.Core;
using PalestineARGo.Progression;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace PalestineARGo.UI
{
    /// <summary>
    /// Interactive 360-degree 3D Heritage Codex viewer allowing players to inspect discovered
    /// Palestinian figures and landmarks via touch/mouse drag and replay their Arabic voice stories.
    /// </summary>
    public class CodexViewerController : MonoBehaviour, IDragHandler
    {
        [Header("Stage References")]
        public Camera previewCamera;
        public Transform modelPivot;
        public RawImage previewImage;
        public GameObject codexRoot;

        [Header("Info Labels")]
        public TextMeshProUGUI nameLabel;
        public TextMeshProUGUI metaLabel;
        public TextMeshProUGUI storyLabel;
        public TextMeshProUGUI statusBadge;

        [Header("Prefabs (Wired by SceneBuilder)")]
        public GameObject[] modelPrefabs;

        private RenderTexture _rt;
        private GameObject _currentModel;
        private int _currentIndex;

        private void Awake()
        {
            EnsureRenderTexture();
            if (codexRoot != null) codexRoot.SetActive(false);
        }

        private void EnsureRenderTexture()
        {
            if (_rt == null)
            {
                _rt = new RenderTexture(512, 512, 16);
                _rt.Create();
            }
            if (previewCamera != null) previewCamera.targetTexture = _rt;
            if (previewImage != null) previewImage.texture = _rt;
        }

        public void Open()
        {
            HeritageAudioManager.Instance?.PlayTap();
            EnsureRenderTexture();
            if (codexRoot != null) codexRoot.SetActive(true);
            ShowCharacter(_currentIndex);
        }

        public void Close()
        {
            HeritageAudioManager.Instance?.PlayTap();
            AndroidArabicTTS.Instance?.Stop();
            if (codexRoot != null) codexRoot.SetActive(false);
        }

        public void Next()
        {
            HeritageAudioManager.Instance?.PlayTap();
            _currentIndex = (_currentIndex + 1) % HeritageDatabase.Characters.Count;
            ShowCharacter(_currentIndex);
        }

        public void Previous()
        {
            HeritageAudioManager.Instance?.PlayTap();
            _currentIndex = (_currentIndex - 1 + HeritageDatabase.Characters.Count) % HeritageDatabase.Characters.Count;
            ShowCharacter(_currentIndex);
        }

        public void ReplayStory()
        {
            var data = HeritageDatabase.Characters[_currentIndex];
            AndroidArabicTTS.Instance?.Speak(data.nameAr + ". " + data.storyAr);
        }

        public void OnDrag(PointerEventData eventData)
        {
            if (modelPivot != null)
            {
                modelPivot.Rotate(Vector3.up, -eventData.delta.x * 0.65f, Space.World);
            }
        }

        private void Update()
        {
            if (codexRoot != null && codexRoot.activeSelf && modelPivot != null)
            {
                modelPivot.Rotate(Vector3.up, Time.deltaTime * 12f, Space.World);
            }
        }

        private void ShowCharacter(int idx)
        {
            HeritageCharacterData data = HeritageDatabase.Characters[idx];
            bool discovered = PlayerProgressionManager.Instance != null && PlayerProgressionManager.Instance.IsDiscovered(data.id);

            if (_currentModel != null) Destroy(_currentModel);
            GameObject prefab = FindPrefab(data.modelResourceName);
            if (prefab != null && modelPivot != null)
            {
                modelPivot.rotation = Quaternion.Euler(0, 180f, 0);
                _currentModel = Instantiate(prefab, modelPivot);
                _currentModel.transform.localPosition = Vector3.zero;
                float scale = data.isLandmark ? 0.65f : 0.95f;
                _currentModel.transform.localScale = Vector3.one * scale;
            }

            ArabicFontProvider.Apply(nameLabel, data.nameAr, true);
            ArabicFontProvider.Apply(metaLabel, data.cityNameAr + " • " + data.eraAr, false);
            ArabicFontProvider.Apply(storyLabel, discovered ? data.storyAr : "اكتشف هذه الشخصية في طور الواقع المعزز لفتح قصتها الكاملة.", false);
            ArabicFontProvider.Apply(statusBadge, discovered ? "تم الاكتشاف ✓" : "غير مكتشف بعد", true);
            if (statusBadge != null)
            {
                statusBadge.color = discovered ? new Color(0.55f, 0.92f, 0.45f) : HeritageUIBuilder.Gold;
            }
        }

        private GameObject FindPrefab(string modelName)
        {
            if (modelPrefabs != null)
            {
                for (int i = 0; i < modelPrefabs.Length; i++)
                {
                    if (modelPrefabs[i] != null && modelPrefabs[i].name == modelName)
                        return modelPrefabs[i];
                }
            }
            return Resources.Load<GameObject>("Prefabs/" + modelName);
        }

        private void OnDestroy()
        {
            if (_rt != null)
            {
                _rt.Release();
                Destroy(_rt);
            }
        }
    }
}
