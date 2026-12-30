using System;
using PalestineARGo.Audio;
using UnityEngine;

namespace PalestineARGo.Arabic
{
    /// <summary>
    /// Native Android Text-to-Speech bridge (android.speech.tts.TextToSpeech) configured with Locale("ar").
    /// Uses defensive try/catch so missing Arabic voice packs or non-Android platforms gracefully play
    /// a soft heritage oud chime without crashing.
    /// </summary>
    public class AndroidArabicTTS : MonoBehaviour
    {
        public static AndroidArabicTTS Instance { get; private set; }

        public bool IsReady { get; private set; }
        public string LastSpokenText { get; private set; } = string.Empty;

#if UNITY_ANDROID && !UNITY_EDITOR
        private AndroidJavaObject _tts;
        private bool _initAttempted;
#endif

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
            DontDestroyOnLoad(gameObject);
            InitializeTts();
        }

        private void InitializeTts()
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            if (_initAttempted) return;
            _initAttempted = true;
            try
            {
                using (var unityPlayer = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
                {
                    AndroidJavaObject activity = unityPlayer.GetStatic<AndroidJavaObject>("currentActivity");
                    if (activity == null) return;
                    var listener = new TtsInitListener(this);
                    _tts = new AndroidJavaObject("android.speech.tts.TextToSpeech", activity, listener);
                }
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[AndroidArabicTTS] Native TTS init unavailable: " + ex.Message);
                IsReady = false;
            }
#else
            IsReady = false;
#endif
        }

#if UNITY_ANDROID && !UNITY_EDITOR
        private class TtsInitListener : AndroidJavaProxy
        {
            private readonly AndroidArabicTTS _owner;
            public TtsInitListener(AndroidArabicTTS owner) : base("android.speech.tts.TextToSpeech$OnInitListener")
            {
                _owner = owner;
            }

            public void onInit(int status)
            {
                // TextToSpeech.SUCCESS == 0
                if (status == 0 && _owner != null && _owner._tts != null)
                {
                    try
                    {
                        using (var locale = new AndroidJavaObject("java.util.Locale", "ar"))
                        {
                            int langResult = _owner._tts.Call<int>("setLanguage", locale);
                            // LANG_MISSING_DATA = -1, LANG_NOT_SUPPORTED = -2
                            _owner.IsReady = langResult >= 0;
                            if (_owner.IsReady)
                            {
                                _owner._tts.Call<int>("setSpeechRate", 0.94f);
                            }
                        }
                    }
                    catch (Exception ex)
                    {
                        Debug.LogWarning("[AndroidArabicTTS] Locale('ar') failed: " + ex.Message);
                        _owner.IsReady = false;
                    }
                }
            }
        }
#endif

        public void Speak(string logicalArabicText)
        {
            if (string.IsNullOrEmpty(logicalArabicText)) return;
            LastSpokenText = logicalArabicText;

#if UNITY_ANDROID && !UNITY_EDITOR
            if (IsReady && _tts != null)
            {
                try
                {
                    HeritageAudioManager.Instance?.SetDucked(true);
                    // QUEUE_FLUSH == 0
                    _tts.Call<int>("speak", logicalArabicText, 0, null, "palestine_ar_story");
                    CancelInvoke(nameof(RestoreMusicVolume));
                    float estSeconds = Mathf.Clamp(logicalArabicText.Length * 0.085f, 3f, 28f);
                    Invoke(nameof(RestoreMusicVolume), estSeconds);
                    return;
                }
                catch (Exception ex)
                {
                    Debug.LogWarning("[AndroidArabicTTS] Speak error, using musical fallback: " + ex.Message);
                }
            }
#endif
            HeritageAudioManager.Instance?.SetDucked(true);
            HeritageAudioManager.Instance?.PlayTtsFallback();
            CancelInvoke(nameof(RestoreMusicVolume));
            Invoke(nameof(RestoreMusicVolume), 2.0f);
        }

        public void Replay()
        {
            if (!string.IsNullOrEmpty(LastSpokenText))
            {
                Speak(LastSpokenText);
            }
        }

        public void Stop()
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                if (_tts != null) _tts.Call<int>("stop");
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[AndroidArabicTTS] Stop error: " + ex.Message);
            }
#endif
            RestoreMusicVolume();
        }

        private void RestoreMusicVolume()
        {
            HeritageAudioManager.Instance?.SetDucked(false);
        }

        private void OnDestroy()
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                if (_tts != null)
                {
                    _tts.Call<int>("stop");
                    _tts.Call("shutdown");
                    _tts.Dispose();
                    _tts = null;
                }
            }
            catch { }
#endif
        }
    }
}
