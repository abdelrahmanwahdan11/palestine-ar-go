using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace PalestineARGo.Progression
{
    [Serializable]
    public class PlayerSaveData
    {
        public int xp;
        public int goldMedals;
        public int beaconClaims;
        public string lastCityId = "jerusalem";
        public List<string> discoveredIds = new List<string>();
        public List<string> quizMasteredIds = new List<string>();
    }

    /// <summary>
    /// Persistent local JSON progression store (Application.persistentDataPath).
    /// Tracks XP, discovered Palestinian heritage figures, medals, and player rank titles.
    /// </summary>
    public class PlayerProgressionManager : MonoBehaviour
    {
        public static PlayerProgressionManager Instance { get; private set; }
        public PlayerSaveData Data { get; private set; } = new PlayerSaveData();
        public event Action OnProgressionChanged;

        private string SavePath => Path.Combine(Application.persistentDataPath, "palestine_ar_go_save.json");

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
            DontDestroyOnLoad(gameObject);
            Load();
        }

        public void Load()
        {
            try
            {
                if (File.Exists(SavePath))
                {
                    string json = File.ReadAllText(SavePath);
                    var loaded = JsonUtility.FromJson<PlayerSaveData>(json);
                    if (loaded != null)
                    {
                        if (loaded.discoveredIds == null) loaded.discoveredIds = new List<string>();
                        if (loaded.quizMasteredIds == null) loaded.quizMasteredIds = new List<string>();
                        Data = loaded;
                    }
                }
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[Progression] Failed to load save: " + ex.Message);
                Data = new PlayerSaveData();
            }
        }

        public void Save()
        {
            try
            {
                string json = JsonUtility.ToJson(Data, true);
                File.WriteAllText(SavePath, json);
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[Progression] Failed to write save: " + ex.Message);
            }
        }

        public bool IsDiscovered(string id) => Data.discoveredIds.Contains(id);
        public bool IsQuizMastered(string id) => Data.quizMasteredIds.Contains(id);

        public bool RecordDiscovery(string id, int xpReward)
        {
            bool isNew = !Data.discoveredIds.Contains(id);
            if (isNew)
            {
                Data.discoveredIds.Add(id);
                Data.xp += xpReward;
            }
            else
            {
                Data.xp += Mathf.Max(15, xpReward / 4);
            }
            Save();
            OnProgressionChanged?.Invoke();
            return isNew;
        }

        public bool RecordQuizBonus(string id, int bonusXp = 100)
        {
            if (Data.quizMasteredIds.Contains(id))
            {
                return false;
            }
            Data.quizMasteredIds.Add(id);
            Data.goldMedals += 1;
            Data.xp += bonusXp;
            Save();
            OnProgressionChanged?.Invoke();
            return true;
        }

        public void ClaimBeacon(string id, int xp = 50)
        {
            Data.beaconClaims += 1;
            if (!Data.discoveredIds.Contains(id)) Data.discoveredIds.Add(id);
            Data.xp += xp;
            Save();
            OnProgressionChanged?.Invoke();
        }

        public void SetLastCity(string cityId)
        {
            Data.lastCityId = cityId;
            Save();
        }

        public string GetRankTitleAr()
        {
            if (Data.xp >= 700) return "حارس الهوية والذاكرة";
            if (Data.xp >= 400) return "راوي التراث";
            if (Data.xp >= 150) return "رحالة فلسطيني";
            return "مستكشف مبتدئ";
        }
    }
}
