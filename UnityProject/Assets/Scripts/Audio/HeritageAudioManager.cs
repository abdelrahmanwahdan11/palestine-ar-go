using UnityEngine;

namespace PalestineARGo.Audio
{
    /// <summary>
    /// Singleton procedural heritage audio manager (Maqam Hijaz ambient oud loop + SFX).
    /// Supports music ducking while AndroidArabicTTS speaks stories.
    /// </summary>
    public class HeritageAudioManager : MonoBehaviour
    {
        public static HeritageAudioManager Instance { get; private set; }

        [Header("Audio Clips (Auto-loaded from Resources/Audio or wired by SceneBuilder)")]
        public AudioClip ambientHijaz;
        public AudioClip sfxDiscover;
        public AudioClip sfxThrow;
        public AudioClip sfxVictory;
        public AudioClip sfxUiTap;
        public AudioClip sfxTtsFallback;

        private AudioSource _musicSource;
        private AudioSource _sfxSource;
        private float _targetMusicVolume = 0.28f;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
            DontDestroyOnLoad(gameObject);

            _musicSource = gameObject.AddComponent<AudioSource>();
            _musicSource.loop = true;
            _musicSource.playOnAwake = false;
            _musicSource.volume = _targetMusicVolume;

            _sfxSource = gameObject.AddComponent<AudioSource>();
            _sfxSource.loop = false;
            _sfxSource.playOnAwake = false;
            _sfxSource.volume = 0.85f;

            LoadFallbackClips();
            StartAmbientMusic();
        }

        private void LoadFallbackClips()
        {
            if (ambientHijaz == null) ambientHijaz = Resources.Load<AudioClip>("Audio/heritage_ambient_hijaz");
            if (sfxDiscover == null) sfxDiscover = Resources.Load<AudioClip>("Audio/sfx_discover");
            if (sfxThrow == null) sfxThrow = Resources.Load<AudioClip>("Audio/sfx_throw");
            if (sfxVictory == null) sfxVictory = Resources.Load<AudioClip>("Audio/sfx_victory");
            if (sfxUiTap == null) sfxUiTap = Resources.Load<AudioClip>("Audio/sfx_ui_tap");
            if (sfxTtsFallback == null) sfxTtsFallback = Resources.Load<AudioClip>("Audio/sfx_tts_fallback");
        }

        private void Update()
        {
            if (_musicSource != null)
            {
                _musicSource.volume = Mathf.MoveTowards(_musicSource.volume, _targetMusicVolume, Time.deltaTime * 0.6f);
            }
        }

        public void StartAmbientMusic()
        {
            if (ambientHijaz != null && _musicSource != null && !_musicSource.isPlaying)
            {
                _musicSource.clip = ambientHijaz;
                _musicSource.Play();
            }
        }

        public void SetDucked(bool ducked)
        {
            _targetMusicVolume = ducked ? 0.08f : 0.28f;
        }

        public void PlayDiscover() => PlaySfx(sfxDiscover);
        public void PlayThrow() => PlaySfx(sfxThrow);
        public void PlayVictory() => PlaySfx(sfxVictory);
        public void PlayTap() => PlaySfx(sfxUiTap, 0.55f);
        public void PlayTtsFallback() => PlaySfx(sfxTtsFallback, 0.7f);

        private void PlaySfx(AudioClip clip, float volume = 0.85f)
        {
            if (clip != null && _sfxSource != null)
            {
                _sfxSource.PlayOneShot(clip, volume);
            }
        }
    }
}
