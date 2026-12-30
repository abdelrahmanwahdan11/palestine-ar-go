using System.Collections;
using System.Collections.Generic;
using PalestineARGo.Arabic;
using PalestineARGo.Audio;
using PalestineARGo.Core;
using PalestineARGo.Progression;
using PalestineARGo.UI;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using UnityEngine.XR.ARFoundation;
using UnityEngine.XR.ARSubsystems;

namespace PalestineARGo.AR
{
    /// <summary>
    /// Manages the AR Encounter experience (AREncounterScene):
    /// - Smart horizontal plane detection via ARRaycastManager
    /// - Automatic 2.5s Instant Fallback ("Place in Front") placing character 2.2m ahead with gyro stability
    /// - Swipe-to-Throw Olive Branch token mechanic
    /// - Smooth cinematic scale-up, Greeting celebration, golden particles, Handheld.Vibrate
    /// - Luxurious RTL Heritage Card + AndroidArabicTTS voice narration + 3-choice Heritage Quiz (+100 XP)
    /// </summary>
    public class AREncounterController : MonoBehaviour
    {
        [Header("AR Foundation References")]
        public ARSession arSession;
        public ARPlaneManager arPlaneManager;
        public ARRaycastManager arRaycastManager;
        public Camera arCamera;

        [Header("Gameplay Objects")]
        public OliveBranchProjectile oliveToken;
        public Transform characterContainer;
        public GameObject targetGlowRing;
        public ParticleSystem goldenBurst;
        public GameObject[] modelPrefabs;

        [Header("UI Panels & Controls")]
        public TextMeshProUGUI instructionText;
        public Button placeInFrontButton;
        public Button quickThrowButton;
        public Button backToMapButton;
        public GameObject heritageCardPanel;
        public TextMeshProUGUI cardTitleText;
        public TextMeshProUGUI cardMetaText;
        public TextMeshProUGUI cardStoryText;
        public Button speakReplayButton;
        public Button stopSpeechButton;
        public Button openQuizButton;

        [Header("Quiz Panel")]
        public GameObject quizPanel;
        public TextMeshProUGUI quizQuestionText;
        public Button[] quizOptionButtons;
        public TextMeshProUGUI[] quizOptionTexts;
        public TextMeshProUGUI quizFeedbackText;
        public Button finishEncounterButton;

        private HeritageCharacterData _data;
        private GameObject _spawnedCharacter;
        private Animator _characterAnimator;
        private readonly List<ARRaycastHit> _hits = new List<ARRaycastHit>();

        private bool _placed;
        private bool _caught;
        private float _searchTimer;
        private bool _useGyroFallback;
        private Quaternion _gyroBase = Quaternion.identity;

        private void Start()
        {
            _data = HeritageDatabase.ActiveEncounter ?? HeritageDatabase.Characters[0];
            if (arCamera == null) arCamera = Camera.main;

            if (heritageCardPanel != null) heritageCardPanel.SetActive(false);
            if (quizPanel != null) quizPanel.SetActive(false);
            if (placeInFrontButton != null) placeInFrontButton.gameObject.SetActive(false);
            if (quickThrowButton != null) quickThrowButton.gameObject.SetActive(false);
            if (targetGlowRing != null) targetGlowRing.SetActive(false);

            if (oliveToken != null)
            {
                oliveToken.arCamera = arCamera;
                oliveToken.OnTargetHit += HandleOliveTokenHit;
                oliveToken.gameObject.SetActive(false);
            }

            ArabicFontProvider.Apply(instructionText,
                "حرّك الكاميرا ببطء لاكتشاف السطح أمامك لظهور " + _data.nameAr, true);

            // Enable gyroscope fallback if AR tracking is unavailable on device
            if (SystemInfo.supportsGyroscope)
            {
                Input.gyro.enabled = true;
            }
        }

        private void Update()
        {
            if (!_placed)
            {
                _searchTimer += Time.deltaTime;
                TryAutoPlaceOnPlane();
                if (_searchTimer >= 2.5f && placeInFrontButton != null && !placeInFrontButton.gameObject.activeSelf)
                {
                    placeInFrontButton.gameObject.SetActive(true);
                    ArabicFontProvider.Apply(instructionText,
                        "اضغط «وضع أمامي مباشرة» لتثبيت " + _data.nameAr + " أمامك فوراً", true);
                }
            }
            else if (_useGyroFallback && arCamera != null && SystemInfo.supportsGyroscope && arSession != null &&
                     ARSession.state != ARSessionState.SessionTracking)
            {
                // Gentle gyroscopic stabilization when ARCore isn't tracking
                Quaternion g = Input.gyro.attitude;
                Quaternion rotFix = new Quaternion(g.x, g.y, -g.z, -g.w);
                arCamera.transform.localRotation = Quaternion.Slerp(
                    arCamera.transform.localRotation, _gyroBase * rotFix, Time.deltaTime * 6f);
            }

            if (_placed && _spawnedCharacter != null && arCamera != null)
            {
                Vector3 look = arCamera.transform.position - characterContainer.position;
                look.y = 0f;
                if (look.sqrMagnitude > 0.01f)
                {
                    characterContainer.rotation = Quaternion.Slerp(
                        characterContainer.rotation, Quaternion.LookRotation(look), Time.deltaTime * 2.5f);
                }
            }
        }

        private void TryAutoPlaceOnPlane()
        {
            if (arRaycastManager == null || ARSession.state != ARSessionState.SessionTracking) return;
            Vector2 center = new Vector2(Screen.width * 0.5f, Screen.height * 0.48f);
            if (arRaycastManager.Raycast(center, _hits, TrackableType.PlaneWithinPolygon))
            {
                Pose pose = _hits[0].pose;
                PlaceCharacterAt(pose.position, false);
            }
        }

        public void OnPlaceInFrontClicked()
        {
            HeritageAudioManager.Instance?.PlayTap();
            if (arCamera == null) return;
            Vector3 pos = arCamera.transform.position + arCamera.transform.forward * 2.2f;
            pos.y = arCamera.transform.position.y - 0.85f;
            _useGyroFallback = true;
            _gyroBase = arCamera.transform.localRotation;
            PlaceCharacterAt(pos, true);
        }

        private void PlaceCharacterAt(Vector3 worldPos, bool fallbackMode)
        {
            if (_placed) return;
            _placed = true;
            if (placeInFrontButton != null) placeInFrontButton.gameObject.SetActive(false);

            characterContainer.position = worldPos;
            if (_spawnedCharacter != null) Destroy(_spawnedCharacter);

            GameObject prefab = FindPrefab(_data.modelResourceName);
            if (prefab != null)
            {
                _spawnedCharacter = Instantiate(prefab, characterContainer);
                _spawnedCharacter.transform.localPosition = Vector3.zero;
                _spawnedCharacter.transform.localScale = Vector3.one * (_data.isLandmark ? 0.55f : 0.85f);
                _characterAnimator = _spawnedCharacter.GetComponentInChildren<Animator>();
            }

            if (targetGlowRing != null)
            {
                targetGlowRing.SetActive(true);
                targetGlowRing.transform.position = worldPos + Vector3.up * 0.9f;
            }

            if (oliveToken != null)
            {
                oliveToken.targetTransform = characterContainer;
                oliveToken.CanThrow = true;
                oliveToken.ResetToHand();
            }

            if (quickThrowButton != null) quickThrowButton.gameObject.SetActive(true);

            ArabicFontProvider.Apply(instructionText,
                "اسحب غصن الزيتون الذهبي للأعلى نحو الحلقة المضيئة لاكتشاف " + _data.nameAr, true);
        }

        public void OnQuickThrowClicked()
        {
            oliveToken?.ThrowQuickTowardsTarget();
        }

        private void HandleOliveTokenHit()
        {
            if (_caught) return;
            _caught = true;
            if (quickThrowButton != null) quickThrowButton.gameObject.SetActive(false);
            if (targetGlowRing != null) targetGlowRing.SetActive(false);
            StartCoroutine(PlayDiscoveryCelebration());
        }

        private IEnumerator PlayDiscoveryCelebration()
        {
            HeritageAudioManager.Instance?.PlayVictory();
#if UNITY_ANDROID || UNITY_IOS
            try { Handheld.Vibrate(); } catch { }
#endif
            if (goldenBurst != null)
            {
                goldenBurst.transform.position = characterContainer.position + Vector3.up * 1.0f;
                goldenBurst.Play();
            }

            if (_characterAnimator != null)
            {
                _characterAnimator.SetTrigger("Celebrate");
            }

            // Smooth cinematic scale-up burst
            if (_spawnedCharacter != null)
            {
                Vector3 baseScale = _spawnedCharacter.transform.localScale;
                Vector3 peakScale = baseScale * 1.24f;
                float t = 0f;
                while (t < 0.7f)
                {
                    t += Time.deltaTime;
                    float k = Mathf.SmoothStep(0f, 1f, t / 0.7f);
                    _spawnedCharacter.transform.localScale = Vector3.Lerp(baseScale, peakScale, k);
                    yield return null;
                }
            }

            PlayerProgressionManager.Instance?.RecordDiscovery(_data.id, _data.xpReward);
            ShowHeritageCard();
        }

        private void ShowHeritageCard()
        {
            if (instructionText != null) instructionText.gameObject.SetActive(false);
            if (heritageCardPanel != null) heritageCardPanel.SetActive(true);

            ArabicFontProvider.Apply(cardTitleText, _data.nameAr + "  •  +" + _data.xpReward + " XP", true);
            ArabicFontProvider.Apply(cardMetaText, _data.titleAr + "  |  " + _data.cityNameAr + "  |  " + _data.eraAr, false);
            ArabicFontProvider.Apply(cardStoryText, _data.storyAr, false);

            AndroidArabicTTS.Instance?.Speak(_data.nameAr + ". " + _data.storyAr);
        }

        public void OnReplaySpeechClicked()
        {
            HeritageAudioManager.Instance?.PlayTap();
            AndroidArabicTTS.Instance?.Speak(_data.nameAr + ". " + _data.storyAr);
        }

        public void OnStopSpeechClicked()
        {
            HeritageAudioManager.Instance?.PlayTap();
            AndroidArabicTTS.Instance?.Stop();
        }

        public void OnOpenQuizClicked()
        {
            HeritageAudioManager.Instance?.PlayTap();
            if (heritageCardPanel != null) heritageCardPanel.SetActive(false);
            if (quizPanel != null) quizPanel.SetActive(true);
            if (finishEncounterButton != null) finishEncounterButton.gameObject.SetActive(false);

            ArabicFontProvider.Apply(quizQuestionText, _data.quizQuestionAr, true);
            ArabicFontProvider.Apply(quizFeedbackText, "اختر الإجابة الصحيحة لمضاعفة الخبرة (+100 XP) ونيل الوسام الذهبي!", false);

            for (int i = 0; i < quizOptionButtons.Length && i < _data.quizOptionsAr.Length; i++)
            {
                int capturedIdx = i;
                quizOptionButtons[i].interactable = true;
                quizOptionButtons[i].onClick.RemoveAllListeners();
                quizOptionButtons[i].onClick.AddListener(() => OnQuizOptionSelected(capturedIdx));
                ArabicFontProvider.Apply(quizOptionTexts[i], _data.quizOptionsAr[i], true);
            }
        }

        private void OnQuizOptionSelected(int index)
        {
            for (int i = 0; i < quizOptionButtons.Length; i++)
            {
                quizOptionButtons[i].interactable = false;
            }

            if (index == _data.correctOptionIndex)
            {
                HeritageAudioManager.Instance?.PlayVictory();
                bool firstTime = PlayerProgressionManager.Instance != null &&
                                 PlayerProgressionManager.Instance.RecordQuizBonus(_data.id, 100);
                string msg = firstTime
                    ? "أحسنت! إجابة صحيحة — ربحت +100 XP ووساماً ذهبياً!"
                    : "إجابة صحيحة رائعة! واصل استكشاف تراث فلسطين.";
                ArabicFontProvider.Apply(quizFeedbackText, msg, true);
                if (quizFeedbackText != null) quizFeedbackText.color = new Color(0.55f, 0.94f, 0.45f);
            }
            else
            {
                HeritageAudioManager.Instance?.PlayTap();
                ArabicFontProvider.Apply(quizFeedbackText,
                    "إجابة قريبة! الصحيح هو: " + _data.quizOptionsAr[_data.correctOptionIndex], true);
                if (quizFeedbackText != null) quizFeedbackText.color = HeritageUIBuilder.Gold;
            }

            if (finishEncounterButton != null) finishEncounterButton.gameObject.SetActive(true);
        }

        public void OnReturnToMapClicked()
        {
            HeritageAudioManager.Instance?.PlayTap();
            AndroidArabicTTS.Instance?.Stop();
            SceneManager.LoadScene("MainMapScene");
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
    }
}
