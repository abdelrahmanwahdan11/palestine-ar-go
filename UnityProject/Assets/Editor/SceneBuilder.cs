#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using PalestineARGo.AR;
using PalestineARGo.Arabic;
using PalestineARGo.Audio;
using PalestineARGo.Core;
using PalestineARGo.Geo;
using PalestineARGo.Progression;
using PalestineARGo.UI;
using TMPro;
using Unity.XR.CoreUtils;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.XR;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using UnityEngine.XR.ARFoundation;
using UnityEngine.XR.ARSubsystems;

namespace PalestineARGo.Editor
{
    /// <summary>
    /// Fully automated Unity 6 Editor builder for Palestine AR Go.
    /// - Configures ASTC 6x6 Android texture compression & FBX import settings
    /// - Generates AnimatorControllers (Idle_Breathing + Greeting_Celebration + Celebrate trigger)
    /// - Generates self-contained Prefabs into Assets/Resources/Prefabs/
    /// - Builds MainMapScene.unity and AREncounterScene.unity with all UI, cameras, AR Foundation
    ///   components, and persistent UnityEvent listeners wired cleanly.
    /// </summary>
    public static class SceneBuilder
    {
        private const string ModelsDir = "Assets/Art/Models";
        private const string TexturesDir = "Assets/Art/Textures";
        private const string AudioDir = "Assets/Audio";
        private const string PrefabsDir = "Assets/Resources/Prefabs";
        private const string AnimDir = "Assets/Art/Animators";
        private const string ScenesDir = "Assets/Scenes";

        private static readonly string[] AllModelNames =
        {
            "Hakawati", "Farmer_Olive", "Poet_Adib", "Artist_Tatreez",
            "Historian_Quds", "Landmark_AqsaDome", "OliveToken"
        };

        [MenuItem("Palestine AR Go/Build All Scenes & Assets")]
        public static void BuildAll()
        {
            EnsureDir(PrefabsDir);
            EnsureDir(AnimDir);
            EnsureDir(ScenesDir);
            EnsureDir("Assets/Resources/Audio");

            ConfigureTexturesAstc();
            ConfigureModels();
            var prefabs = BuildModelPrefabs();
            CopyAudioToResources();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            var arPlanePrefab = BuildArPlanePrefab();
            BuildMainMapScene(prefabs);
            BuildArEncounterScene(prefabs, arPlanePrefab);

            EditorBuildSettings.scenes = new[]
            {
                new EditorBuildSettingsScene(ScenesDir + "/MainMapScene.unity", true),
                new EditorBuildSettingsScene(ScenesDir + "/AREncounterScene.unity", true)
            };

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[SceneBuilder] Built all prefabs, animators, MainMapScene, and AREncounterScene cleanly!");
        }

        private static void EnsureDir(string path)
        {
            if (!Directory.Exists(path)) Directory.CreateDirectory(path);
        }

        private static void ConfigureTexturesAstc()
        {
            string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { TexturesDir });
            foreach (string guid in guids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                var imp = AssetImporter.GetAtPath(path) as TextureImporter;
                if (imp == null) continue;
                imp.maxTextureSize = 512;
                imp.mipmapEnabled = true;
                var androidSettings = imp.GetPlatformTextureSettings("Android");
                androidSettings.overridden = true;
                androidSettings.maxTextureSize = 512;
                androidSettings.format = TextureImporterFormat.ASTC_6x6;
                androidSettings.compressionQuality = 50;
                imp.SetPlatformTextureSettings(androidSettings);
                imp.SaveAndReimport();
            }
        }

        private static void ConfigureModels()
        {
            foreach (string name in AllModelNames)
            {
                string path = $"{ModelsDir}/{name}.fbx";
                var imp = AssetImporter.GetAtPath(path) as ModelImporter;
                if (imp == null) continue;
                imp.importAnimation = true;
                imp.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                imp.meshCompression = ModelImporterMeshCompression.Medium;
                imp.SaveAndReimport();
            }
        }

        private static void CopyAudioToResources()
        {
            string[] wavs = Directory.GetFiles(AudioDir, "*.wav");
            foreach (string src in wavs)
            {
                string fileName = Path.GetFileName(src);
                string dst = "Assets/Resources/Audio/" + fileName;
                if (!File.Exists(dst))
                {
                    AssetDatabase.CopyAsset(src.Replace("\\", "/"), dst);
                }
            }
        }

        private static GameObject[] BuildModelPrefabs()
        {
            var result = new List<GameObject>();
            foreach (string name in AllModelNames)
            {
                string fbxPath = $"{ModelsDir}/{name}.fbx";
                var source = AssetDatabase.LoadAssetAtPath<GameObject>(fbxPath);
                if (source == null)
                {
                    Debug.LogWarning("[SceneBuilder] Missing FBX: " + fbxPath);
                    continue;
                }

                // Build AnimatorController if animation clips exist inside FBX
                var clips = new List<AnimationClip>();
                foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(fbxPath))
                {
                    if (asset is AnimationClip clip && !clip.name.StartsWith("__preview__"))
                    {
                        clips.Add(clip);
                    }
                }

                AnimatorController controller = null;
                if (clips.Count > 0)
                {
                    string ctrlPath = $"{AnimDir}/{name}.controller";
                    controller = AnimatorController.CreateAnimatorControllerAtPath(ctrlPath);
                    controller.AddParameter("Celebrate", AnimatorControllerParameterType.Trigger);
                    var sm = controller.layers[0].stateMachine;

                    AnimationClip idleClip = clips.Find(c => c.name.Contains("Idle")) ?? clips[0];
                    AnimationClip greetClip = clips.Find(c => c.name.Contains("Greeting")) ?? clips.Find(c => c != idleClip);

                    var idleState = sm.AddState("Idle");
                    idleState.motion = idleClip;
                    sm.defaultState = idleState;

                    if (greetClip != null)
                    {
                        var greetState = sm.AddState("Celebrate");
                        greetState.motion = greetClip;
                        var toGreet = idleState.AddTransition(greetState);
                        toGreet.AddCondition(AnimatorConditionMode.If, 0, "Celebrate");
                        toGreet.hasExitTime = false;
                        toGreet.duration = 0.2f;

                        var back = greetState.AddTransition(idleState);
                        back.hasExitTime = true;
                        back.exitTime = 0.95f;
                        back.duration = 0.25f;
                    }
                }

                GameObject instance = UnityEngine.Object.Instantiate(source);
                instance.name = name;
                if (controller != null)
                {
                    var anim = instance.GetComponent<Animator>();
                    if (anim == null) anim = instance.AddComponent<Animator>();
                    anim.runtimeAnimatorController = controller;
                }

                string prefabPath = $"{PrefabsDir}/{name}.prefab";
                GameObject saved = PrefabUtility.SaveAsPrefabAsset(instance, prefabPath);
                UnityEngine.Object.DestroyImmediate(instance);
                result.Add(saved);
            }
            return result.ToArray();
        }

        private static GameObject BuildArPlanePrefab()
        {
            var go = new GameObject("ARHeritagePlane", typeof(ARPlane), typeof(ARPlaneMeshVisualizer),
                typeof(MeshRenderer), typeof(MeshFilter), typeof(MeshCollider));
            var mr = go.GetComponent<MeshRenderer>();
            var mat = new Material(Shader.Find("Standard"));
            mat.color = new Color(0.92f, 0.78f, 0.28f, 0.25f);
            mat.SetFloat("_Mode", 3);
            mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            mat.SetInt("_ZWrite", 0);
            mat.EnableKeyword("_ALPHABLEND_ON");
            mat.renderQueue = 3000;
            AssetDatabase.CreateAsset(mat, "Assets/Art/ARPlaneMat.mat");
            mr.sharedMaterial = mat;

            string path = PrefabsDir + "/ARHeritagePlane.prefab";
            var prefab = PrefabUtility.SaveAsPrefabAsset(go, path);
            UnityEngine.Object.DestroyImmediate(go);
            return prefab;
        }

        private static void EnsureEventSystem()
        {
            if (UnityEngine.Object.FindFirstObjectByType<EventSystem>() == null)
            {
                new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));
            }
        }

        private static Canvas CreateCanvas(string name)
        {
            var go = new GameObject(name, typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            var c = go.GetComponent<Canvas>();
            c.renderMode = RenderMode.ScreenSpaceOverlay;
            var cs = go.GetComponent<CanvasScaler>();
            cs.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            cs.referenceResolution = new Vector2(1080, 1920);
            cs.matchWidthOrHeight = 0.5f;
            return c;
        }

        private static void BuildMainMapScene(GameObject[] prefabs)
        {
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // Core persistent managers
            var mgr = new GameObject("GameManagers");
            var audioMgr = mgr.AddComponent<HeritageAudioManager>();
            audioMgr.ambientHijaz = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/heritage_ambient_hijaz.wav");
            audioMgr.sfxDiscover = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/sfx_discover.wav");
            audioMgr.sfxThrow = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/sfx_throw.wav");
            audioMgr.sfxVictory = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/sfx_victory.wav");
            audioMgr.sfxUiTap = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/sfx_ui_tap.wav");
            audioMgr.sfxTtsFallback = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/sfx_tts_fallback.wav");
            mgr.AddComponent<AndroidArabicTTS>();
            mgr.AddComponent<PlayerProgressionManager>();
            mgr.AddComponent<LocationServiceManager>();

            // Lighting & camera
            var sunGo = new GameObject("SunLight", typeof(Light));
            var sun = sunGo.GetComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1.0f, 0.94f, 0.80f);
            sun.intensity = 1.25f;
            sunGo.transform.rotation = Quaternion.Euler(48f, -32f, 0f);

            var camGo = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener));
            camGo.tag = "MainCamera";
            var cam = camGo.GetComponent<Camera>();
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.08f, 0.13f, 0.12f);
            camGo.transform.position = new Vector3(0f, 22f, -24f);
            camGo.transform.LookAt(Vector3.zero);

            // Glowing Heritage Map Ground Plane
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.name = "HeritageMapGround";
            ground.transform.localScale = new Vector3(45f, 1f, 45f);
            var gridTex = AssetDatabase.LoadAssetAtPath<Texture2D>(TexturesDir + "/tex_heritage_grid.png");
            var gMat = new Material(Shader.Find("Standard"));
            gMat.color = new Color(0.14f, 0.21f, 0.16f);
            if (gridTex != null)
            {
                gMat.mainTexture = gridTex;
                gMat.mainTextureScale = new Vector2(36f, 36f);
            }
            AssetDatabase.CreateAsset(gMat, "Assets/Art/MapGroundMat.mat");
            ground.GetComponent<Renderer>().sharedMaterial = gMat;

            // Stylized Player Marker + Compass Arrow
            var playerRoot = new GameObject("PlayerMarker");
            var pBody = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            pBody.transform.SetParent(playerRoot.transform, false);
            pBody.transform.localPosition = new Vector3(0f, 1.0f, 0f);
            pBody.transform.localScale = new Vector3(1.1f, 1.0f, 1.1f);
            var pMat = new Material(Shader.Find("Standard")) { color = HeritageUIBuilder.Gold };
            AssetDatabase.CreateAsset(pMat, "Assets/Art/PlayerMat.mat");
            pBody.GetComponent<Renderer>().sharedMaterial = pMat;

            var compass = new GameObject("CompassArrow");
            compass.transform.SetParent(playerRoot.transform, false);
            var arrow = GameObject.CreatePrimitive(PrimitiveType.Cube);
            arrow.transform.SetParent(compass.transform, false);
            arrow.transform.localPosition = new Vector3(0f, 0.2f, 2.2f);
            arrow.transform.localScale = new Vector3(0.45f, 0.15f, 1.4f);
            var aMat = new Material(Shader.Find("Standard")) { color = HeritageUIBuilder.CrimsonAccent };
            AssetDatabase.CreateAsset(aMat, "Assets/Art/ArrowMat.mat");
            arrow.GetComponent<Renderer>().sharedMaterial = aMat;

            // Isolated 360-degree Codex Preview Stage
            var codexStage = new GameObject("CodexStage");
            codexStage.transform.position = new Vector3(0f, -120f, 0f);
            var codexCamGo = new GameObject("CodexCamera", typeof(Camera));
            codexCamGo.transform.SetParent(codexStage.transform, false);
            codexCamGo.transform.localPosition = new Vector3(0f, 1.25f, 3.6f);
            codexCamGo.transform.LookAt(codexStage.transform.position + new Vector3(0f, 0.95f, 0f));
            var codexCam = codexCamGo.GetComponent<Camera>();
            codexCam.clearFlags = CameraClearFlags.SolidColor;
            codexCam.backgroundColor = new Color(0.06f, 0.11f, 0.09f, 1f);
            var codexLightGo = new GameObject("CodexLight", typeof(Light));
            codexLightGo.transform.SetParent(codexStage.transform, false);
            codexLightGo.transform.localPosition = new Vector3(2f, 3f, 2f);
            codexLightGo.GetComponent<Light>().intensity = 1.4f;
            var codexPivot = new GameObject("CodexModelPivot").transform;
            codexPivot.SetParent(codexStage.transform, false);

            // Canvas & HUD
            EnsureEventSystem();
            var canvas = CreateCanvas("MainHUD");
            var mapCtrl = mgr.AddComponent<HeritageMapController>();
            mapCtrl.playerMarker = playerRoot.transform;
            mapCtrl.playerCompassArrow = compass.transform;
            mapCtrl.followCamera = camGo.transform;
            mapCtrl.groundRenderer = ground.GetComponent<Renderer>();
            mapCtrl.modelPrefabs = prefabs;

            // Top Header Banner
            var header = HeritageUIBuilder.CreatePanel(canvas.transform, "HeaderPanel", HeritageUIBuilder.DarkGlass);
            HeritageUIBuilder.Stretch(header, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(28, -230), new Vector2(-28, -28));
            mapCtrl.cityTitleText = HeritageUIBuilder.CreateRtlText(header, "CityTitle", "فلسطين جو • القدس", 42, HeritageUIBuilder.Gold, TextAlignmentOptions.Center, true);
            HeritageUIBuilder.Stretch(mapCtrl.cityTitleText.rectTransform, new Vector2(0, 0.56f), new Vector2(1, 0.95f), new Vector2(20, 0), new Vector2(-20, 0));
            mapCtrl.cityTaglineText = HeritageUIBuilder.CreateRtlText(header, "CityTagline", "زهرة المدائن وقبة الصخرة المشرفة", 24, HeritageUIBuilder.Ivory, TextAlignmentOptions.Center);
            HeritageUIBuilder.Stretch(mapCtrl.cityTaglineText.rectTransform, new Vector2(0, 0.28f), new Vector2(1, 0.56f), new Vector2(20, 0), new Vector2(-20, 0));
            mapCtrl.xpRankText = HeritageUIBuilder.CreateRtlText(header, "XpRank", "مستكشف مبتدئ | 0 XP | 0/6", 24, new Color(0.75f, 0.92f, 0.65f), TextAlignmentOptions.Center, true);
            HeritageUIBuilder.Stretch(mapCtrl.xpRankText.rectTransform, new Vector2(0, 0.04f), new Vector2(1, 0.30f), new Vector2(20, 0), new Vector2(-20, 0));

            // Status strip
            var statusBar = HeritageUIBuilder.CreatePanel(canvas.transform, "StatusStrip", new Color(0.06f, 0.11f, 0.09f, 0.78f), false);
            HeritageUIBuilder.Stretch(statusBar, new Vector2(0.08f, 1f), new Vector2(0.92f, 1f), new Vector2(0, -296), new Vector2(0, -242));
            mapCtrl.statusText = HeritageUIBuilder.CreateRtlText(statusBar, "StatusText", "وضع التجول الحر مفعّل", 22, HeritageUIBuilder.MutedIvory);
            HeritageUIBuilder.Stretch(mapCtrl.statusText.rectTransform, Vector2.zero, Vector2.one, new Vector2(10, 0), new Vector2(-10, 0));

            // City Quick-Travel Dropdown (top-left under header)
            var dd = CreateStyledDropdown(canvas.transform, "CityDropdown");
            HeritageUIBuilder.Stretch(dd.GetComponent<RectTransform>(), new Vector2(0f, 1f), new Vector2(0.48f, 1f), new Vector2(28, -388), new Vector2(0, -310));
            mapCtrl.cityDropdown = dd;

            // Codex Button (top-right under header)
            var codexBtn = HeritageUIBuilder.CreateButton(canvas.transform, "CodexButton", "الموسوعة (Codex)", HeritageUIBuilder.OliveButton, 26, null);
            HeritageUIBuilder.Stretch(codexBtn.GetComponent<RectTransform>(), new Vector2(0.52f, 1f), new Vector2(1f, 1f), new Vector2(0, -388), new Vector2(-28, -310));

            // Encounter Prompt CTA Button (bottom center above controls)
            var encBtn = HeritageUIBuilder.CreateButton(canvas.transform, "EncounterButton", "استكشف بالواقع المعزز!", HeritageUIBuilder.CrimsonAccent, 30, null);
            HeritageUIBuilder.Stretch(encBtn.GetComponent<RectTransform>(), new Vector2(0.06f, 0f), new Vector2(0.94f, 0f), new Vector2(0, 265), new Vector2(0, 355));
            mapCtrl.encounterPromptButton = encBtn;
            mapCtrl.encounterPromptText = encBtn.GetComponentInChildren<TextMeshProUGUI>();
            UnityEventTools.AddPersistentListener(encBtn.onClick, mapCtrl.OnEncounterPromptClicked);

            // Indoor Joystick Toggle Button (bottom-right)
            var indoorBtn = HeritageUIBuilder.CreateButton(canvas.transform, "IndoorModeToggle", "وضع التجول الحر: مفعّل", HeritageUIBuilder.OliveButton, 24, null);
            HeritageUIBuilder.Stretch(indoorBtn.GetComponent<RectTransform>(), new Vector2(0.46f, 0f), new Vector2(1f, 0f), new Vector2(0, 60), new Vector2(-28, 150));
            mapCtrl.indoorBtnLabel = indoorBtn.GetComponentInChildren<TextMeshProUGUI>();
            UnityEventTools.AddPersistentListener(indoorBtn.onClick, mapCtrl.ToggleIndoorJoystickMode);

            // Analog Virtual Joystick (bottom-left)
            var joyRoot = new GameObject("JoystickContainer", typeof(RectTransform), typeof(Image), typeof(VirtualJoystick));
            joyRoot.transform.SetParent(canvas.transform, false);
            var joyRt = joyRoot.GetComponent<RectTransform>();
            joyRt.anchorMin = Vector2.zero;
            joyRt.anchorMax = Vector2.zero;
            joyRt.pivot = new Vector2(0.5f, 0.5f);
            joyRt.anchoredPosition = new Vector2(165, 145);
            joyRt.sizeDelta = new Vector2(210, 210);
            var joyBgImg = joyRoot.GetComponent<Image>();
            joyBgImg.sprite = HeritageUIBuilder.CircleSprite;
            joyBgImg.color = new Color(0.94f, 0.75f, 0.24f, 0.22f);

            var handleGo = new GameObject("Handle", typeof(RectTransform), typeof(Image));
            handleGo.transform.SetParent(joyRoot.transform, false);
            var handleRt = handleGo.GetComponent<RectTransform>();
            handleRt.sizeDelta = new Vector2(92, 92);
            var handleImg = handleGo.GetComponent<Image>();
            handleImg.sprite = HeritageUIBuilder.CircleSprite;
            handleImg.color = new Color(0.94f, 0.75f, 0.24f, 0.88f);

            var joy = joyRoot.GetComponent<VirtualJoystick>();
            joy.background = joyRt;
            joy.handle = handleRt;
            mapCtrl.joystick = joy;
            mapCtrl.joystickContainer = joyRoot;

            // Heritage Codex 3D Modal Panel
            var codexRoot = HeritageUIBuilder.CreatePanel(canvas.transform, "CodexModal", new Color(0.04f, 0.08f, 0.07f, 0.96f));
            HeritageUIBuilder.Stretch(codexRoot, new Vector2(0.04f, 0.08f), new Vector2(0.96f, 0.92f), Vector2.zero, Vector2.zero);
            var codexViewer = codexRoot.gameObject.AddComponent<CodexViewerController>();
            codexViewer.previewCamera = codexCam;
            codexViewer.modelPivot = codexPivot;
            codexViewer.codexRoot = codexRoot.gameObject;
            codexViewer.modelPrefabs = prefabs;

            var previewGo = new GameObject("ModelPreview3D", typeof(RectTransform), typeof(RawImage));
            previewGo.transform.SetParent(codexRoot, false);
            var previewRt = previewGo.GetComponent<RectTransform>();
            HeritageUIBuilder.Stretch(previewRt, new Vector2(0.10f, 0.44f), new Vector2(0.90f, 0.92f), Vector2.zero, Vector2.zero);
            codexViewer.previewImage = previewGo.GetComponent<RawImage>();

            codexViewer.nameLabel = HeritageUIBuilder.CreateRtlText(codexRoot, "CodexName", "", 36, HeritageUIBuilder.Gold, TextAlignmentOptions.Center, true);
            HeritageUIBuilder.Stretch(codexViewer.nameLabel.rectTransform, new Vector2(0.05f, 0.36f), new Vector2(0.95f, 0.44f), Vector2.zero, Vector2.zero);
            codexViewer.metaLabel = HeritageUIBuilder.CreateRtlText(codexRoot, "CodexMeta", "", 22, HeritageUIBuilder.MutedIvory);
            HeritageUIBuilder.Stretch(codexViewer.metaLabel.rectTransform, new Vector2(0.05f, 0.31f), new Vector2(0.95f, 0.36f), Vector2.zero, Vector2.zero);
            codexViewer.statusBadge = HeritageUIBuilder.CreateRtlText(codexRoot, "CodexStatus", "", 24, HeritageUIBuilder.Gold, TextAlignmentOptions.Center, true);
            HeritageUIBuilder.Stretch(codexViewer.statusBadge.rectTransform, new Vector2(0.05f, 0.26f), new Vector2(0.95f, 0.31f), Vector2.zero, Vector2.zero);
            codexViewer.storyLabel = HeritageUIBuilder.CreateRtlText(codexRoot, "CodexStory", "", 23, HeritageUIBuilder.Ivory);
            HeritageUIBuilder.Stretch(codexViewer.storyLabel.rectTransform, new Vector2(0.06f, 0.12f), new Vector2(0.94f, 0.26f), Vector2.zero, Vector2.zero);

            var prevBtn = HeritageUIBuilder.CreateButton(codexRoot, "PrevBtn", "السابق", HeritageUIBuilder.OliveButton, 24, null);
            HeritageUIBuilder.Stretch(prevBtn.GetComponent<RectTransform>(), new Vector2(0.05f, 0.03f), new Vector2(0.30f, 0.10f), Vector2.zero, Vector2.zero);
            UnityEventTools.AddPersistentListener(prevBtn.onClick, codexViewer.Previous);

            var listenBtn = HeritageUIBuilder.CreateButton(codexRoot, "ListenBtn", "استمع", HeritageUIBuilder.Gold, 24, null, Color.black);
            HeritageUIBuilder.Stretch(listenBtn.GetComponent<RectTransform>(), new Vector2(0.33f, 0.03f), new Vector2(0.55f, 0.10f), Vector2.zero, Vector2.zero);
            UnityEventTools.AddPersistentListener(listenBtn.onClick, codexViewer.ReplayStory);

            var nextBtn = HeritageUIBuilder.CreateButton(codexRoot, "NextBtn", "التالي", HeritageUIBuilder.OliveButton, 24, null);
            HeritageUIBuilder.Stretch(nextBtn.GetComponent<RectTransform>(), new Vector2(0.58f, 0.03f), new Vector2(0.80f, 0.10f), Vector2.zero, Vector2.zero);
            UnityEventTools.AddPersistentListener(nextBtn.onClick, codexViewer.Next);

            var closeBtn = HeritageUIBuilder.CreateButton(codexRoot, "CloseBtn", "X", HeritageUIBuilder.CrimsonAccent, 26, null);
            HeritageUIBuilder.Stretch(closeBtn.GetComponent<RectTransform>(), new Vector2(0.83f, 0.03f), new Vector2(0.95f, 0.10f), Vector2.zero, Vector2.zero);
            UnityEventTools.AddPersistentListener(closeBtn.onClick, codexViewer.Close);

            codexRoot.gameObject.SetActive(false);
            mapCtrl.codexViewer = codexViewer;
            UnityEventTools.AddPersistentListener(codexBtn.onClick, mapCtrl.OpenCodex);

            EditorSceneManager.SaveScene(scene, ScenesDir + "/MainMapScene.unity");
        }

        private static void BuildArEncounterScene(GameObject[] prefabs, GameObject arPlanePrefab)
        {
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // AR Session
            var arSessionGo = new GameObject("AR Session", typeof(ARSession), typeof(ARInputManager));
            var arSession = arSessionGo.GetComponent<ARSession>();

            // XR Origin + AR Camera + Plane & Raycast Managers
            var xrOriginGo = new GameObject("XR Origin", typeof(XROrigin), typeof(ARPlaneManager), typeof(ARRaycastManager));
            var xrOrigin = xrOriginGo.GetComponent<XROrigin>();
            var offsetGo = new GameObject("Camera Offset");
            offsetGo.transform.SetParent(xrOriginGo.transform, false);
            xrOrigin.CameraFloorOffsetObject = offsetGo;

            var camGo = new GameObject("AR Camera", typeof(Camera), typeof(AudioListener),
                typeof(ARCameraManager), typeof(ARCameraBackground), typeof(TrackedPoseDriver));
            camGo.tag = "MainCamera";
            camGo.transform.SetParent(offsetGo.transform, false);
            var arCam = camGo.GetComponent<Camera>();
            arCam.clearFlags = CameraClearFlags.SolidColor;
            arCam.backgroundColor = new Color(0.06f, 0.10f, 0.09f);
            arCam.nearClipPlane = 0.05f;
            xrOrigin.Camera = arCam;

            var planeMgr = xrOriginGo.GetComponent<ARPlaneManager>();
            planeMgr.planePrefab = arPlanePrefab;
            planeMgr.requestedDetectionMode = PlaneDetectionMode.Horizontal;
            var raycastMgr = xrOriginGo.GetComponent<ARRaycastManager>();

            // Warm directional light for AR models
            var lightGo = new GameObject("ARKeyLight", typeof(Light));
            var l = lightGo.GetComponent<Light>();
            l.type = LightType.Directional;
            l.color = new Color(1.0f, 0.95f, 0.85f);
            l.intensity = 1.3f;
            lightGo.transform.rotation = Quaternion.Euler(42f, -28f, 0f);

            // Character Container + Target Glow Ring + Golden Burst Particles
            var container = new GameObject("CharacterContainer").transform;
            var ringGo = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            ringGo.name = "TargetGlowRing";
            ringGo.transform.localScale = new Vector3(1.1f, 0.02f, 1.1f);
            ringGo.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
            UnityEngine.Object.DestroyImmediate(ringGo.GetComponent<Collider>());
            var rMat = new Material(Shader.Find("Standard"));
            rMat.color = HeritageUIBuilder.Gold;
            rMat.EnableKeyword("_EMISSION");
            rMat.SetColor("_EmissionColor", HeritageUIBuilder.Gold * 1.4f);
            AssetDatabase.CreateAsset(rMat, "Assets/Art/TargetRingMat.mat");
            ringGo.GetComponent<Renderer>().sharedMaterial = rMat;

            var burstGo = new GameObject("GoldenBurstParticles", typeof(ParticleSystem));
            var ps = burstGo.GetComponent<ParticleSystem>();
            var main = ps.main;
            main.playOnAwake = false;
            main.loop = false;
            main.startColor = HeritageUIBuilder.Gold;
            main.startSpeed = 3.2f;
            main.startSize = 0.14f;
            main.startLifetime = 1.1f;
            var emission = ps.emission;
            emission.SetBursts(new[] { new ParticleSystem.Burst(0f, 45) });

            // Olive Branch Token projectile
            GameObject oliveGo = null;
            foreach (var p in prefabs)
            {
                if (p != null && p.name == "OliveToken")
                {
                    oliveGo = (GameObject)PrefabUtility.InstantiatePrefab(p);
                    break;
                }
            }
            if (oliveGo == null)
            {
                oliveGo = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                oliveGo.name = "OliveToken";
            }
            oliveGo.transform.localScale = Vector3.one * 0.42f;
            var projectile = oliveGo.AddComponent<OliveBranchProjectile>();
            projectile.arCamera = arCam;
            projectile.targetTransform = container;

            // Ensure core singletons exist if scene launched standalone during testing
            var ctrlGo = new GameObject("AREncounterController");
            if (UnityEngine.Object.FindFirstObjectByType<HeritageAudioManager>() == null) ctrlGo.AddComponent<HeritageAudioManager>();
            if (UnityEngine.Object.FindFirstObjectByType<AndroidArabicTTS>() == null) ctrlGo.AddComponent<AndroidArabicTTS>();
            if (UnityEngine.Object.FindFirstObjectByType<PlayerProgressionManager>() == null) ctrlGo.AddComponent<PlayerProgressionManager>();

            var ctrl = ctrlGo.AddComponent<AREncounterController>();
            ctrl.arSession = arSession;
            ctrl.arPlaneManager = planeMgr;
            ctrl.arRaycastManager = raycastMgr;
            ctrl.arCamera = arCam;
            ctrl.oliveToken = projectile;
            ctrl.characterContainer = container;
            ctrl.targetGlowRing = ringGo;
            ctrl.goldenBurst = ps;
            ctrl.modelPrefabs = prefabs;

            // Canvas UI
            EnsureEventSystem();
            var canvas = CreateCanvas("ARHUD");

            var backBtn = HeritageUIBuilder.CreateButton(canvas.transform, "BackBtn", "العودة للخريطة", HeritageUIBuilder.DarkGlass, 24, null);
            HeritageUIBuilder.Stretch(backBtn.GetComponent<RectTransform>(), new Vector2(0f, 1f), new Vector2(0.38f, 1f), new Vector2(28, -120), new Vector2(0, -40));
            ctrl.backToMapButton = backBtn;
            UnityEventTools.AddPersistentListener(backBtn.onClick, ctrl.OnReturnToMapClicked);

            var instPanel = HeritageUIBuilder.CreatePanel(canvas.transform, "InstructionPanel", HeritageUIBuilder.DarkGlass);
            HeritageUIBuilder.Stretch(instPanel, new Vector2(0.05f, 1f), new Vector2(0.95f, 1f), new Vector2(0, -245), new Vector2(0, -140));
            ctrl.instructionText = HeritageUIBuilder.CreateRtlText(instPanel, "InstructionText", "", 26, HeritageUIBuilder.Ivory, TextAlignmentOptions.Center, true);
            HeritageUIBuilder.Stretch(ctrl.instructionText.rectTransform, Vector2.zero, Vector2.one, new Vector2(18, 6), new Vector2(-18, -6));

            var placeBtn = HeritageUIBuilder.CreateButton(canvas.transform, "PlaceInFrontBtn", "وضع أمامي مباشرة (Place in Front)", HeritageUIBuilder.Gold, 28, null, Color.black);
            HeritageUIBuilder.Stretch(placeBtn.GetComponent<RectTransform>(), new Vector2(0.10f, 0f), new Vector2(0.90f, 0f), new Vector2(0, 120), new Vector2(0, 215));
            ctrl.placeInFrontButton = placeBtn;
            UnityEventTools.AddPersistentListener(placeBtn.onClick, ctrl.OnPlaceInFrontClicked);

            var throwBtn = HeritageUIBuilder.CreateButton(canvas.transform, "QuickThrowBtn", "إلقاء غصن الزيتون الذهبي", HeritageUIBuilder.OliveButton, 28, null);
            HeritageUIBuilder.Stretch(throwBtn.GetComponent<RectTransform>(), new Vector2(0.12f, 0f), new Vector2(0.88f, 0f), new Vector2(0, 95), new Vector2(0, 185));
            ctrl.quickThrowButton = throwBtn;
            UnityEventTools.AddPersistentListener(throwBtn.onClick, ctrl.OnQuickThrowClicked);

            // Luxurious RTL Heritage Card Panel
            var card = HeritageUIBuilder.CreatePanel(canvas.transform, "HeritageCardPanel", new Color(0.05f, 0.09f, 0.08f, 0.95f));
            HeritageUIBuilder.Stretch(card, new Vector2(0.05f, 0.14f), new Vector2(0.95f, 0.72f), Vector2.zero, Vector2.zero);
            ctrl.heritageCardPanel = card.gameObject;

            ctrl.cardTitleText = HeritageUIBuilder.CreateRtlText(card, "CardTitle", "", 36, HeritageUIBuilder.Gold, TextAlignmentOptions.Center, true);
            HeritageUIBuilder.Stretch(ctrl.cardTitleText.rectTransform, new Vector2(0.05f, 0.80f), new Vector2(0.95f, 0.95f), Vector2.zero, Vector2.zero);
            ctrl.cardMetaText = HeritageUIBuilder.CreateRtlText(card, "CardMeta", "", 22, HeritageUIBuilder.MutedIvory);
            HeritageUIBuilder.Stretch(ctrl.cardMetaText.rectTransform, new Vector2(0.05f, 0.68f), new Vector2(0.95f, 0.80f), Vector2.zero, Vector2.zero);
            ctrl.cardStoryText = HeritageUIBuilder.CreateRtlText(card, "CardStory", "", 26, HeritageUIBuilder.Ivory);
            HeritageUIBuilder.Stretch(ctrl.cardStoryText.rectTransform, new Vector2(0.06f, 0.25f), new Vector2(0.94f, 0.68f), Vector2.zero, Vector2.zero);

            var replayBtn = HeritageUIBuilder.CreateButton(card, "ReplayBtn", "إعادة الاستماع", HeritageUIBuilder.OliveButton, 24, null);
            HeritageUIBuilder.Stretch(replayBtn.GetComponent<RectTransform>(), new Vector2(0.52f, 0.13f), new Vector2(0.94f, 0.23f), Vector2.zero, Vector2.zero);
            ctrl.speakReplayButton = replayBtn;
            UnityEventTools.AddPersistentListener(replayBtn.onClick, ctrl.OnReplaySpeechClicked);

            var stopBtn = HeritageUIBuilder.CreateButton(card, "StopBtn", "إيقاف الصوت", HeritageUIBuilder.DarkGlass, 24, null);
            HeritageUIBuilder.Stretch(stopBtn.GetComponent<RectTransform>(), new Vector2(0.06f, 0.13f), new Vector2(0.48f, 0.23f), Vector2.zero, Vector2.zero);
            ctrl.stopSpeechButton = stopBtn;
            UnityEventTools.AddPersistentListener(stopBtn.onClick, ctrl.OnStopSpeechClicked);

            var quizBtn = HeritageUIBuilder.CreateButton(card, "OpenQuizBtn", "تحدي المعرفة (+100 XP)", HeritageUIBuilder.CrimsonAccent, 28, null);
            HeritageUIBuilder.Stretch(quizBtn.GetComponent<RectTransform>(), new Vector2(0.08f, 0.02f), new Vector2(0.92f, 0.11f), Vector2.zero, Vector2.zero);
            ctrl.openQuizButton = quizBtn;
            UnityEventTools.AddPersistentListener(quizBtn.onClick, ctrl.OnOpenQuizClicked);

            // Heritage Trivia Quiz Panel
            var quiz = HeritageUIBuilder.CreatePanel(canvas.transform, "QuizPanel", new Color(0.05f, 0.09f, 0.08f, 0.96f));
            HeritageUIBuilder.Stretch(quiz, new Vector2(0.05f, 0.15f), new Vector2(0.95f, 0.74f), Vector2.zero, Vector2.zero);
            ctrl.quizPanel = quiz.gameObject;

            ctrl.quizQuestionText = HeritageUIBuilder.CreateRtlText(quiz, "Question", "", 30, HeritageUIBuilder.Gold, TextAlignmentOptions.Center, true);
            HeritageUIBuilder.Stretch(ctrl.quizQuestionText.rectTransform, new Vector2(0.06f, 0.70f), new Vector2(0.94f, 0.94f), Vector2.zero, Vector2.zero);

            ctrl.quizOptionButtons = new Button[3];
            ctrl.quizOptionTexts = new TextMeshProUGUI[3];
            for (int i = 0; i < 3; i++)
            {
                float yMax = 0.66f - i * 0.16f;
                float yMin = yMax - 0.13f;
                var optBtn = HeritageUIBuilder.CreateButton(quiz, "Opt_" + i, "", HeritageUIBuilder.OliveButton, 25, null);
                HeritageUIBuilder.Stretch(optBtn.GetComponent<RectTransform>(), new Vector2(0.08f, yMin), new Vector2(0.92f, yMax), Vector2.zero, Vector2.zero);
                ctrl.quizOptionButtons[i] = optBtn;
                ctrl.quizOptionTexts[i] = optBtn.GetComponentInChildren<TextMeshProUGUI>();
            }

            ctrl.quizFeedbackText = HeritageUIBuilder.CreateRtlText(quiz, "QuizFeedback", "", 24, HeritageUIBuilder.Ivory, TextAlignmentOptions.Center, true);
            HeritageUIBuilder.Stretch(ctrl.quizFeedbackText.rectTransform, new Vector2(0.06f, 0.12f), new Vector2(0.94f, 0.22f), Vector2.zero, Vector2.zero);

            var finishBtn = HeritageUIBuilder.CreateButton(quiz, "FinishBtn", "العودة لاستكشاف المدن", HeritageUIBuilder.Gold, 28, null, Color.black);
            HeritageUIBuilder.Stretch(finishBtn.GetComponent<RectTransform>(), new Vector2(0.12f, 0.02f), new Vector2(0.88f, 0.11f), Vector2.zero, Vector2.zero);
            ctrl.finishEncounterButton = finishBtn;
            UnityEventTools.AddPersistentListener(finishBtn.onClick, ctrl.OnReturnToMapClicked);

            EditorSceneManager.SaveScene(scene, ScenesDir + "/AREncounterScene.unity");
        }

        private static TMP_Dropdown CreateStyledDropdown(Transform parent, string name)
        {
            var rootRt = HeritageUIBuilder.CreatePanel(parent, name, HeritageUIBuilder.DarkGlass);
            var dd = rootRt.gameObject.AddComponent<TMP_Dropdown>();

            var caption = HeritageUIBuilder.CreateRtlText(rootRt, "Label", "القدس", 26, HeritageUIBuilder.Gold, TextAlignmentOptions.Center, true);
            HeritageUIBuilder.Stretch(caption.rectTransform, Vector2.zero, Vector2.one, new Vector2(18, 4), new Vector2(-18, -4));
            dd.captionText = caption;

            // Template Scroll View
            var templateRt = HeritageUIBuilder.CreatePanel(rootRt, "Template", new Color(0.06f, 0.11f, 0.09f, 0.98f));
            templateRt.anchorMin = new Vector2(0f, 0f);
            templateRt.anchorMax = new Vector2(1f, 0f);
            templateRt.pivot = new Vector2(0.5f, 1f);
            templateRt.sizeDelta = new Vector2(0f, 440f);
            var scroll = templateRt.gameObject.AddComponent<ScrollRect>();

            var viewport = new GameObject("Viewport", typeof(RectTransform), typeof(Image), typeof(Mask)).GetComponent<RectTransform>();
            viewport.SetParent(templateRt, false);
            HeritageUIBuilder.Stretch(viewport, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            viewport.GetComponent<Mask>().showMaskGraphic = false;

            var content = new GameObject("Content", typeof(RectTransform)).GetComponent<RectTransform>();
            content.SetParent(viewport, false);
            content.anchorMin = new Vector2(0f, 1f);
            content.anchorMax = new Vector2(1f, 1f);
            content.pivot = new Vector2(0.5f, 1f);
            content.sizeDelta = new Vector2(0f, 56f);

            var itemRt = new GameObject("Item", typeof(RectTransform), typeof(Toggle)).GetComponent<RectTransform>();
            itemRt.SetParent(content, false);
            itemRt.anchorMin = new Vector2(0f, 0.5f);
            itemRt.anchorMax = new Vector2(1f, 0.5f);
            itemRt.sizeDelta = new Vector2(0f, 56f);

            var itemBg = new GameObject("Item Background", typeof(RectTransform), typeof(Image)).GetComponent<Image>();
            itemBg.transform.SetParent(itemRt, false);
            HeritageUIBuilder.Stretch(itemBg.rectTransform, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            itemBg.color = new Color(0.14f, 0.25f, 0.18f, 0.85f);

            var itemLabel = HeritageUIBuilder.CreateRtlText(itemRt, "Item Label", "مدينة", 24, HeritageUIBuilder.Ivory);
            HeritageUIBuilder.Stretch(itemLabel.rectTransform, Vector2.zero, Vector2.one, new Vector2(10, 0), new Vector2(-10, 0));

            var toggle = itemRt.GetComponent<Toggle>();
            toggle.targetGraphic = itemBg;

            scroll.viewport = viewport;
            scroll.content = content;
            dd.template = templateRt;
            dd.itemText = itemLabel;
            templateRt.gameObject.SetActive(false);

            return dd;
        }
    }
}
#endif
