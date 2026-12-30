#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.XR.Management;
using UnityEditor.XR.Management.Metadata;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.XR.Management;

namespace PalestineARGo.Editor
{
    /// <summary>
    /// Fully automated headless Android APK/AAB builder for Palestine AR Go.
    /// Invoked via:
    ///   unity-editor -batchmode -nographics -quit -projectPath UnityProject \
    ///     -executeMethod PalestineARGo.Editor.AutomatedAndroidBuilder.BuildApk
    /// </summary>
    public static class AutomatedAndroidBuilder
    {
        private const string CompanyName = "Mazaj Studio";
        private const string ProductName = "Palestine AR Go";
        private const string PackageId = "com.mazaj.palestineargo";
        private const string OutputApkRelative = "../releases/PalestineARGo.apk";
        private const string OutputAabRelative = "../releases/PalestineARGo.aab";

        [MenuItem("Palestine AR Go/Build Android APK")]
        public static void BuildApk()
        {
            BuildAndroid(false, OutputApkRelative);
        }

        [MenuItem("Palestine AR Go/Build Android AAB (Google Play)")]
        public static void BuildAab()
        {
            BuildAndroid(true, OutputAabRelative);
        }

        /// <summary>
        /// Zero-GUI compile check entry point used by the Self-Healing Compile Loop.
        /// </summary>
        public static void VerifyCompileOnly()
        {
            Debug.Log("[CompileCheck] C# compilation succeeded with zero errors.");
        }

        private static void BuildAndroid(bool buildAppBundle, string outputRelativePath)
        {
            SceneBuilder.BuildAll();
            ConfigurePlayerSettings(buildAppBundle);
            EnableArCoreForAndroid();
            AssignAppIcon();
            EnsureAndroidManifest();

            string outPath = Path.GetFullPath(Path.Combine(Application.dataPath, "..", outputRelativePath));
            string outDir = Path.GetDirectoryName(outPath);
            if (!string.IsNullOrEmpty(outDir) && !Directory.Exists(outDir))
            {
                Directory.CreateDirectory(outDir);
            }

            string[] scenes = EditorBuildSettings.scenes
                .Where(s => s.enabled)
                .Select(s => s.path)
                .ToArray();

            var options = new BuildPlayerOptions
            {
                scenes = scenes,
                locationPathName = outPath,
                target = BuildTarget.Android,
                options = BuildOptions.None
            };

            BuildReport report = BuildPipeline.BuildPlayer(options);
            BuildSummary summary = report.summary;
            if (summary.result != BuildResult.Succeeded)
            {
                Debug.LogError($"[AutomatedAndroidBuilder] Build FAILED: {summary.result} ({summary.totalErrors} errors)");
                if (Application.isBatchMode) EditorApplication.Exit(1);
                return;
            }

            long bytes = File.Exists(outPath) ? new FileInfo(outPath).Length : 0;
            double mb = bytes / (1024.0 * 1024.0);
            Debug.Log($"[AutomatedAndroidBuilder] Build SUCCEEDED: {outPath} ({mb:F2} MB)");
        }

        private static void ConfigurePlayerSettings(bool buildAppBundle)
        {
            PlayerSettings.companyName = CompanyName;
            PlayerSettings.productName = ProductName;
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, PackageId);
            PlayerSettings.bundleVersion = "1.0.0";
            PlayerSettings.Android.bundleVersionCode = 1;

            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
            PlayerSettings.Android.targetSdkVersion = AndroidSdkVersions.AndroidApiLevelAuto;

            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.stripEngineCode = true;
            PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.Android, ManagedStrippingLevel.Low);

            // Force OpenGLES3 for universal ARCore camera background reliability
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.OpenGLES3 });

            EditorUserBuildSettings.buildAppBundle = buildAppBundle;
            EditorUserBuildSettings.androidCreateSymbols = AndroidCreateSymbols.Disabled;

            // Signing: use optional env-provided release keystore, otherwise Unity default debug keystore
            string ksPath = Environment.GetEnvironmentVariable("ANDROID_KEYSTORE_PATH");
            string ksPass = Environment.GetEnvironmentVariable("ANDROID_KEYSTORE_PASS");
            string keyAlias = Environment.GetEnvironmentVariable("ANDROID_KEY_ALIAS");
            string keyPass = Environment.GetEnvironmentVariable("ANDROID_KEY_PASS");
            if (!string.IsNullOrEmpty(ksPath) && File.Exists(ksPath) && !string.IsNullOrEmpty(ksPass))
            {
                PlayerSettings.Android.useCustomKeystore = true;
                PlayerSettings.Android.keystoreName = ksPath;
                PlayerSettings.Android.keystorePass = ksPass;
                PlayerSettings.Android.keyaliasName = keyAlias;
                PlayerSettings.Android.keyaliasPass = keyPass;
            }
            else
            {
                PlayerSettings.Android.useCustomKeystore = false;
            }
        }

        private static void EnableArCoreForAndroid()
        {
            if (!EditorBuildSettings.TryGetConfigObject(XRGeneralSettings.k_SettingsKey, out XRGeneralSettingsPerBuildTarget perTarget) || perTarget == null)
            {
                const string assetPath = "Assets/XR/XRGeneralSettingsPerBuildTarget.asset";
                perTarget = AssetDatabase.LoadAssetAtPath<XRGeneralSettingsPerBuildTarget>(assetPath);
                if (perTarget == null)
                {
                    Directory.CreateDirectory("Assets/XR");
                    perTarget = ScriptableObject.CreateInstance<XRGeneralSettingsPerBuildTarget>();
                    AssetDatabase.CreateAsset(perTarget, assetPath);
                }
                EditorBuildSettings.AddConfigObject(XRGeneralSettings.k_SettingsKey, perTarget, true);
            }

            if (!perTarget.HasSettingsForBuildTarget(BuildTargetGroup.Android))
            {
                perTarget.CreateDefaultManagerSettingsForBuildTarget(BuildTargetGroup.Android);
            }

            XRGeneralSettings androidSettings = perTarget.SettingsForBuildTarget(BuildTargetGroup.Android);
            if (androidSettings != null)
            {
                androidSettings.InitManagerOnStart = true;
                XRPackageMetadataStore.AssignLoader(
                    androidSettings.Manager,
                    "UnityEngine.XR.ARCore.ARCoreLoader",
                    BuildTargetGroup.Android);
                EditorUtility.SetDirty(androidSettings);
            }
            EditorUtility.SetDirty(perTarget);
            AssetDatabase.SaveAssets();
        }

        private static void AssignAppIcon()
        {
            const string iconPath = "Assets/Resources/AppIcon.png";
            if (!File.Exists(iconPath))
            {
                GenerateProceduralIcon(iconPath);
                AssetDatabase.ImportAsset(iconPath, ImportAssetOptions.ForceUpdate);
            }
            var imp = AssetImporter.GetAtPath(iconPath) as TextureImporter;
            if (imp != null)
            {
                imp.textureType = TextureImporterType.Sprite;
                imp.isReadable = true;
                imp.maxTextureSize = 512;
                imp.SaveAndReimport();
            }
            var icon = AssetDatabase.LoadAssetAtPath<Texture2D>(iconPath);
            if (icon != null)
            {
                PlayerSettings.SetIcons(NamedBuildTarget.Android, new[] { icon }, IconKind.Any);
            }
        }

        private static void GenerateProceduralIcon(string path)
        {
            const int s = 512;
            var tex = new Texture2D(s, s, TextureFormat.RGBA32, false);
            var bgTop = new Color(0.06f, 0.14f, 0.10f);
            var bgBot = new Color(0.11f, 0.24f, 0.16f);
            var gold = new Color(0.96f, 0.76f, 0.20f);
            var turq = new Color(0.10f, 0.56f, 0.58f);
            var ivory = new Color(0.94f, 0.90f, 0.80f);

            for (int y = 0; y < s; y++)
            {
                for (int x = 0; x < s; x++)
                {
                    float nx = (x / (float)s) * 2f - 1f;
                    float ny = (y / (float)s) * 2f - 1f;
                    float r = Mathf.Sqrt(nx * nx + ny * ny);
                    Color c = Color.Lerp(bgBot, bgTop, y / (float)s);
                    // AR Compass Ring
                    if (Mathf.Abs(r - 0.82f) < 0.032f) c = gold;
                    if (Mathf.Abs(r - 0.68f) < 0.012f) c = new Color(gold.r, gold.g, gold.b, 0.45f);
                    // Stylized Dome of the Rock silhouette
                    if (ny > -0.35f && ny < -0.05f && Mathf.Abs(nx) < 0.40f) c = turq;
                    if (ny >= -0.05f && ny < 0.02f && Mathf.Abs(nx) < 0.44f) c = gold;
                    float dr = Mathf.Sqrt(nx * nx + (ny - 0.02f) * (ny - 0.02f));
                    if (ny >= 0.02f && dr < 0.30f) c = gold;
                    if (Mathf.Abs(nx) < 0.018f && ny >= 0.30f && ny < 0.48f) c = gold;
                    if (ny > -0.44f && ny <= -0.35f && Mathf.Abs(nx) < 0.48f) c = ivory;
                    tex.SetPixel(x, y, c);
                }
            }
            tex.Apply();
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
        }

        private static void EnsureAndroidManifest()
        {
            const string manifestPath = "Assets/Plugins/Android/AndroidManifest.xml";
            if (!File.Exists(manifestPath))
            {
                Directory.CreateDirectory(Path.GetDirectoryName(manifestPath));
                File.WriteAllText(manifestPath, @"<?xml version=""1.0"" encoding=""utf-8""?>
<manifest xmlns:android=""http://schemas.android.com/apk/res/android""
          xmlns:tools=""http://schemas.android.com/tools"">
  <uses-permission android:name=""android.permission.CAMERA"" />
  <uses-permission android:name=""android.permission.ACCESS_FINE_LOCATION"" />
  <uses-permission android:name=""android.permission.ACCESS_COARSE_LOCATION"" />
  <uses-permission android:name=""android.permission.VIBRATE"" />
  <uses-feature android:name=""android.hardware.camera"" android:required=""false"" />
  <uses-feature android:name=""android.hardware.camera.ar"" android:required=""false"" />
  <application>
    <meta-data android:name=""com.google.ar.core"" android:value=""optional"" tools:replace=""android:value"" />
  </application>
</manifest>
");
            }
        }
    }
}
#endif
