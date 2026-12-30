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

namespace PalestineARGo.Geo
{
    /// <summary>
    /// Controls the 3D Heritage Map & Live GeoRadar in MainMapScene.
    /// Renders pulsing markers within 20m-180m, handles player avatar movement & compass,
    /// Indoor Joystick toggle, 9-City Quick-Travel selector, Codex modal, and AR transition.
    /// </summary>
    public class HeritageMapController : MonoBehaviour
    {
        [Header("Scene References (Wired by SceneBuilder)")]
        public Transform playerMarker;
        public Transform playerCompassArrow;
        public Transform followCamera;
        public Renderer groundRenderer;
        public VirtualJoystick joystick;
        public GameObject joystickContainer;
        public TMP_Dropdown cityDropdown;
        public CodexViewerController codexViewer;

        [Header("HUD Labels")]
        public TextMeshProUGUI cityTitleText;
        public TextMeshProUGUI cityTaglineText;
        public TextMeshProUGUI statusText;
        public TextMeshProUGUI xpRankText;
        public TextMeshProUGUI indoorBtnLabel;
        public Button encounterPromptButton;
        public TextMeshProUGUI encounterPromptText;

        [Header("Model Prefabs (Wired by SceneBuilder)")]
        public GameObject[] modelPrefabs;

        private class SpawnedEntry
        {
            public HeritageCharacterData data;
            public GameObject root;
            public Transform pulseRing;
            public TextMeshPro label3D;
            public Vector2 worldOffset;
        }

        private readonly List<SpawnedEntry> _spawned = new List<SpawnedEntry>();
        private HeritageCharacterData _nearestReady;
        private Camera _mainCam;

        private void Start()
        {
            _mainCam = Camera.main;
            PopulateCityDropdown();
            ApplyCityTheme(HeritageDatabase.GetCity(HeritageDatabase.ActiveCityId));
            SpawnAllHeritageMarkers();
            RefreshHud();

            if (LocationServiceManager.Instance != null)
            {
                LocationServiceManager.Instance.OnCityChanged += HandleCityChanged;
            }
            if (PlayerProgressionManager.Instance != null)
            {
                PlayerProgressionManager.Instance.OnProgressionChanged += RefreshHud;
            }

            UpdateIndoorVisuals();
        }

        private void OnDestroy()
        {
            if (LocationServiceManager.Instance != null)
            {
                LocationServiceManager.Instance.OnCityChanged -= HandleCityChanged;
            }
            if (PlayerProgressionManager.Instance != null)
            {
                PlayerProgressionManager.Instance.OnProgressionChanged -= RefreshHud;
            }
        }

        private void PopulateCityDropdown()
        {
            if (cityDropdown == null) return;
            cityDropdown.onValueChanged.RemoveAllListeners();
            cityDropdown.ClearOptions();
            var options = new List<string>();
            int activeIdx = 0;
            for (int i = 0; i < HeritageDatabase.Cities.Count; i++)
            {
                var c = HeritageDatabase.Cities[i];
                options.Add(ArabicTextFixer.Fix(c.nameAr));
                if (c.id == HeritageDatabase.ActiveCityId) activeIdx = i;
            }
            cityDropdown.AddOptions(options);
            cityDropdown.SetValueWithoutNotify(activeIdx);
            cityDropdown.onValueChanged.AddListener(OnCitySelected);
        }

        public void OnCitySelected(int index)
        {
            if (index < 0 || index >= HeritageDatabase.Cities.Count) return;
            HeritageAudioManager.Instance?.PlayTap();
            LocationServiceManager.Instance?.TeleportToCity(HeritageDatabase.Cities[index].id);
        }

        private void HandleCityChanged(PalestineCityData city)
        {
            ApplyCityTheme(city);
            SpawnAllHeritageMarkers();
            RefreshHud();
        }

        private void ApplyCityTheme(PalestineCityData city)
        {
            if (groundRenderer != null)
            {
                groundRenderer.material.color = city.groundColor;
            }
            RenderSettings.fog = true;
            RenderSettings.fogColor = city.skyColor;
            RenderSettings.fogDensity = 0.0085f;
            if (_mainCam != null) _mainCam.backgroundColor = city.skyColor;

            ArabicFontProvider.Apply(cityTitleText, "فلسطين جو • " + city.nameAr, true);
            ArabicFontProvider.Apply(cityTaglineText, city.taglineAr, false);
        }

        private void SpawnAllHeritageMarkers()
        {
            for (int i = 0; i < _spawned.Count; i++)
            {
                if (_spawned[i].root != null) Destroy(_spawned[i].root);
            }
            _spawned.Clear();

            for (int i = 0; i < HeritageDatabase.Characters.Count; i++)
            {
                var ch = HeritageDatabase.Characters[i];
                float rad = ch.spawnBearingDeg * Mathf.Deg2Rad;
                // Spread slightly per city for lively exploration while keeping all markers 20m..120m away
                float cityShift = (Mathf.Abs(HeritageDatabase.ActiveCityId.GetHashCode()) % 360) * 0.35f * Mathf.Deg2Rad;
                Vector2 offset = new Vector2(
                    Mathf.Sin(rad + cityShift) * ch.spawnDistanceMeters,
                    Mathf.Cos(rad + cityShift) * ch.spawnDistanceMeters);

                GameObject root = new GameObject("Marker_" + ch.id);
                root.transform.position = new Vector3(offset.x, 0f, offset.y);

                GameObject prefab = FindPrefab(ch.modelResourceName);
                if (prefab != null)
                {
                    GameObject model = Instantiate(prefab, root.transform);
                    model.transform.localPosition = Vector3.zero;
                    model.transform.localScale = Vector3.one * (ch.isLandmark ? 1.55f : 1.75f);
                }

                // Glowing pulsing radar ring at ground level
                GameObject ringGo = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                ringGo.name = "PulseRing";
                ringGo.transform.SetParent(root.transform, false);
                ringGo.transform.localPosition = new Vector3(0f, 0.05f, 0f);
                ringGo.transform.localScale = new Vector3(4.2f, 0.04f, 4.2f);
                var col = ringGo.GetComponent<Collider>();
                if (col != null) Destroy(col);
                var rend = ringGo.GetComponent<Renderer>();
                rend.material = new Material(Shader.Find("Standard"));
                rend.material.color = ch.accentColor;
                rend.material.EnableKeyword("_EMISSION");
                rend.material.SetColor("_EmissionColor", ch.accentColor * 0.75f);

                // Collider on root so player can tap directly on marker (test mode / beacon claim)
                var hitCol = root.AddComponent<CapsuleCollider>();
                hitCol.center = new Vector3(0f, 1.8f, 0f);
                hitCol.radius = 2.6f;
                hitCol.height = 4.5f;

                _spawned.Add(new SpawnedEntry
                {
                    data = ch,
                    root = root,
                    pulseRing = ringGo.transform,
                    worldOffset = offset
                });
            }
        }

        private void Update()
        {
            var loc = LocationServiceManager.Instance;
            if (loc == null) return;

            if (joystick != null && loc.indoorJoystickMode)
            {
                loc.ApplyJoystickStep(joystick.InputVector, Time.deltaTime);
            }

            Vector2 playerPos = loc.SmoothedLocalOffsetMeters;
            if (playerMarker != null)
            {
                playerMarker.position = new Vector3(playerPos.x, 0.25f, playerPos.y);
            }
            if (playerCompassArrow != null)
            {
                playerCompassArrow.rotation = Quaternion.Euler(0f, loc.PlayerHeadingDeg, 0f);
            }
            if (followCamera != null)
            {
                Vector3 desired = new Vector3(playerPos.x, 22f, playerPos.y - 24f);
                followCamera.position = Vector3.Lerp(followCamera.position, desired, Time.deltaTime * 5f);
                followCamera.LookAt(new Vector3(playerPos.x, 0.5f, playerPos.y + 4f));
            }

            // Animate pulsing rings & find nearest encounter within 35m
            float bestDist = float.MaxValue;
            HeritageCharacterData nearest = null;
            float t = Time.time;

            for (int i = 0; i < _spawned.Count; i++)
            {
                var entry = _spawned[i];
                if (entry.root == null) continue;
                float dist = Vector2.Distance(playerPos, entry.worldOffset);

                if (entry.pulseRing != null)
                {
                    float pulse = 3.8f + Mathf.Sin(t * 2.8f + i) * 0.9f;
                    entry.pulseRing.localScale = new Vector3(pulse, 0.04f, pulse);
                }
                entry.root.transform.Rotate(Vector3.up, (entry.data.isLandmark ? 18f : 12f) * Time.deltaTime, Space.World);

                if (dist < bestDist)
                {
                    bestDist = dist;
                    nearest = entry.data;
                }
            }

            _nearestReady = nearest;
            if (encounterPromptButton != null)
            {
                bool show = nearest != null;
                encounterPromptButton.gameObject.SetActive(show);
                if (show)
                {
                    bool inRange = bestDist <= 35f;
                    string distStr = Mathf.RoundToInt(bestDist).ToString();
                    string label = nearest.isLandmark
                        ? (inRange ? "زيارة المنارة والحصول على 50 XP" : nearest.nameAr + " • " + distStr + " m")
                        : (inRange ? "استكشف " + nearest.nameAr + " بالواقع المعزز!" : "اقترب من " + nearest.nameAr + " (" + distStr + " m) أو انقر للتجربة");
                    ArabicFontProvider.Apply(encounterPromptText, label, true);
                }
            }

            if (statusText != null)
            {
                ArabicFontProvider.Apply(statusText, loc.StatusTextAr, false);
            }

            HandleDirectMarkerTap();
        }

        private void HandleDirectMarkerTap()
        {
            if (codexViewer != null && codexViewer.codexRoot != null && codexViewer.codexRoot.activeSelf) return;

            if (Input.GetMouseButtonDown(0) && _mainCam != null)
            {
                if (UnityEngine.EventSystems.EventSystem.current != null &&
                    UnityEngine.EventSystems.EventSystem.current.IsPointerOverGameObject())
                {
                    return;
                }
                Ray ray = _mainCam.ScreenPointToRay(Input.mousePosition);
                if (Physics.Raycast(ray, out RaycastHit hit, 250f))
                {
                    for (int i = 0; i < _spawned.Count; i++)
                    {
                        if (_spawned[i].root == hit.collider.gameObject)
                        {
                            LaunchEncounter(_spawned[i].data);
                            return;
                        }
                    }
                }
            }
        }

        public void ToggleIndoorJoystickMode()
        {
            HeritageAudioManager.Instance?.PlayTap();
            if (LocationServiceManager.Instance != null)
            {
                bool next = !LocationServiceManager.Instance.indoorJoystickMode;
                LocationServiceManager.Instance.SetIndoorMode(next);
            }
            UpdateIndoorVisuals();
        }

        private void UpdateIndoorVisuals()
        {
            bool indoor = LocationServiceManager.Instance == null || LocationServiceManager.Instance.indoorJoystickMode;
            if (joystickContainer != null) joystickContainer.SetActive(indoor);
            if (cityDropdown != null) cityDropdown.gameObject.SetActive(indoor);
            ArabicFontProvider.Apply(indoorBtnLabel, indoor ? "وضع التجول الحر: مفعّل" : "وضع GPS الحقيقي: مفعّل", true);
        }

        public void OnEncounterPromptClicked()
        {
            if (_nearestReady != null)
            {
                LaunchEncounter(_nearestReady);
            }
        }

        public void OpenCodex()
        {
            codexViewer?.Open();
        }

        public void LaunchEncounter(HeritageCharacterData character)
        {
            if (character == null) return;
            HeritageAudioManager.Instance?.PlayDiscover();
            HeritageDatabase.ActiveEncounter = character;
            if (character.isLandmark)
            {
                PlayerProgressionManager.Instance?.ClaimBeacon(character.id, character.xpReward);
            }
            SceneManager.LoadScene("AREncounterScene");
        }

        private void RefreshHud()
        {
            var prog = PlayerProgressionManager.Instance;
            if (prog != null)
            {
                string summary = prog.GetRankTitleAr() + "  |  " + prog.Data.xp + " XP  |  " +
                                 prog.Data.discoveredIds.Count + "/" + HeritageDatabase.Characters.Count;
                ArabicFontProvider.Apply(xpRankText, summary, true);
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
    }
}
