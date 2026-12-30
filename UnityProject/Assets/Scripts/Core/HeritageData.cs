using System;
using System.Collections.Generic;
using UnityEngine;

namespace PalestineARGo.Core
{
    [Serializable]
    public class PalestineCityData
    {
        public string id;
        public string nameAr;
        public string nameEn;
        public double latitude;
        public double longitude;
        public string taglineAr;
        public Color groundColor;
        public Color gridAccentColor;
        public Color skyColor;
    }

    [Serializable]
    public class HeritageCharacterData
    {
        public string id;
        public string modelResourceName;
        public string nameAr;
        public string titleAr;
        public string cityId;
        public string cityNameAr;
        public string eraAr;
        public string storyAr;
        public string quizQuestionAr;
        public string[] quizOptionsAr;
        public int correctOptionIndex;
        public int xpReward;
        public bool isLandmark;
        public float spawnBearingDeg;
        public float spawnDistanceMeters;
        public Color accentColor;
    }

    /// <summary>
    /// Static curated database of 9 real Palestinian cities and 6 animated 3D heritage icons
    /// (5 collectible characters + 1 Dome of the Rock beacon landmark).
    /// </summary>
    public static class HeritageDatabase
    {
        public static HeritageCharacterData ActiveEncounter { get; set; }
        public static string ActiveCityId { get; set; } = "jerusalem";
        public static bool UseIndoorJoystick { get; set; } = true;

        public static readonly List<PalestineCityData> Cities = new List<PalestineCityData>
        {
            new PalestineCityData {
                id = "jerusalem", nameAr = "القدس", nameEn = "Jerusalem",
                latitude = 31.7780, longitude = 35.2354,
                taglineAr = "زهرة المدائن وقبة الصخرة المشرفة",
                groundColor = new Color(0.14f, 0.21f, 0.16f),
                gridAccentColor = new Color(0.92f, 0.74f, 0.24f),
                skyColor = new Color(0.08f, 0.13f, 0.12f)
            },
            new PalestineCityData {
                id = "ramallah", nameAr = "رام الله", nameEn = "Ramallah",
                latitude = 31.9038, longitude = 35.2034,
                taglineAr = "تلال فلسطين النابضة بالثقافة والفن",
                groundColor = new Color(0.15f, 0.23f, 0.17f),
                gridAccentColor = new Color(0.86f, 0.70f, 0.28f),
                skyColor = new Color(0.10f, 0.16f, 0.14f)
            },
            new PalestineCityData {
                id = "nablus", nameAr = "نابلس", nameEn = "Nablus",
                latitude = 32.2211, longitude = 35.2544,
                taglineAr = "جبل النار وبلدتها القديمة العريقة",
                groundColor = new Color(0.17f, 0.22f, 0.15f),
                gridAccentColor = new Color(0.88f, 0.56f, 0.22f),
                skyColor = new Color(0.12f, 0.14f, 0.12f)
            },
            new PalestineCityData {
                id = "hebron", nameAr = "الخليل", nameEn = "Hebron",
                latitude = 31.5326, longitude = 35.0998,
                taglineAr = "مدينة الزجاج والخزف والحرم الإبراهيمي",
                groundColor = new Color(0.18f, 0.20f, 0.15f),
                gridAccentColor = new Color(0.84f, 0.66f, 0.30f),
                skyColor = new Color(0.11f, 0.12f, 0.11f)
            },
            new PalestineCityData {
                id = "jaffa", nameAr = "يافا", nameEn = "Jaffa",
                latitude = 32.0524, longitude = 34.7518,
                taglineAr = "عروس البحر وبيارات البرتقال الذهبي",
                groundColor = new Color(0.11f, 0.22f, 0.24f),
                gridAccentColor = new Color(0.95f, 0.64f, 0.20f),
                skyColor = new Color(0.07f, 0.15f, 0.20f)
            },
            new PalestineCityData {
                id = "haifa", nameAr = "حيفا", nameEn = "Haifa",
                latitude = 32.7940, longitude = 34.9896,
                taglineAr = "إطلالة الكرمل على أمواج المتوسط",
                groundColor = new Color(0.12f, 0.23f, 0.21f),
                gridAccentColor = new Color(0.76f, 0.80f, 0.42f),
                skyColor = new Color(0.08f, 0.16f, 0.17f)
            },
            new PalestineCityData {
                id = "gaza", nameAr = "غزة", nameEn = "Gaza",
                latitude = 31.5017, longitude = 34.4668,
                taglineAr = "بوابة الساحل وتاريخ العنقاء الخالد",
                groundColor = new Color(0.14f, 0.21f, 0.22f),
                gridAccentColor = new Color(0.90f, 0.68f, 0.26f),
                skyColor = new Color(0.09f, 0.14f, 0.16f)
            },
            new PalestineCityData {
                id = "bethlehem", nameAr = "بيت لحم", nameEn = "Bethlehem",
                latitude = 31.7054, longitude = 35.2024,
                taglineAr = "مهد السلام والتراث المعماري الأصيل",
                groundColor = new Color(0.18f, 0.22f, 0.17f),
                gridAccentColor = new Color(0.94f, 0.80f, 0.36f),
                skyColor = new Color(0.10f, 0.14f, 0.13f)
            },
            new PalestineCityData {
                id = "acre", nameAr = "عكا", nameEn = "Acre",
                latitude = 32.9278, longitude = 35.0818,
                taglineAr = "أسوار الصمود ومرفأ التاريخ البحري",
                groundColor = new Color(0.13f, 0.21f, 0.24f),
                gridAccentColor = new Color(0.88f, 0.72f, 0.34f),
                skyColor = new Color(0.08f, 0.14f, 0.19f)
            }
        };

        public static readonly List<HeritageCharacterData> Characters = new List<HeritageCharacterData>
        {
            new HeritageCharacterData {
                id = "hakawati",
                modelResourceName = "Hakawati",
                nameAr = "الحكواتي الفلسطيني",
                titleAr = "راوي الذاكرة والحكايات",
                cityId = "jerusalem",
                cityNameAr = "القدس",
                eraAr = "التراث الشعبي العثماني والحديث",
                storyAr = "كان الحكواتي يجوب مقاهي القدس ونابلس ويافا حاملاً كتاب الحكايات الذهبي وعصاه الخشبية، يجمع الكبار والصغار ليروي لهم قصص الشجاعة والكرم والتراث الشفوي الذي أدرجته اليونسكو ضمن التراث الإنساني.",
                quizQuestionAr = "ماذا يمثل فن الحكاية الشعبية الفلسطينية؟",
                quizOptionsAr = new[] { "التراث الشفوي والذاكرة الجماعية", "فن صناعة السفن فقط", "العمارة الحديثة" },
                correctOptionIndex = 0,
                xpReward = 100,
                isLandmark = false,
                spawnBearingDeg = 20f,
                spawnDistanceMeters = 28f,
                accentColor = new Color(0.85f, 0.22f, 0.22f)
            },
            new HeritageCharacterData {
                id = "farmer_olive",
                modelResourceName = "Farmer_Olive",
                nameAr = "حارس الأرض والمزارع",
                titleAr = "رفيق الزيتون المعمّر",
                cityId = "ramallah",
                cityNameAr = "رام الله",
                eraAr = "إرث زراعي منذ أكثر من 5000 عام",
                storyAr = "يرتدي الفلاح الفلسطيني الكوفية البيضاء والسوداء التي ترمز نقوشها إلى شباك الصيد وأوراق الزيتون والتلاحم. يعيش شجر الزيتون في جبال فلسطين آلاف السنين، وموسم القطاف يسمى العونة حيث تتعاون العائلات بفرح.",
                quizQuestionAr = "ماذا يسمى موسم التعاون الجماعي لقطف الزيتون في فلسطين؟",
                quizOptionsAr = new[] { "العونة", "المرساة", "البرواز" },
                correctOptionIndex = 0,
                xpReward = 100,
                isLandmark = false,
                spawnBearingDeg = 110f,
                spawnDistanceMeters = 32f,
                accentColor = new Color(0.42f, 0.68f, 0.34f)
            },
            new HeritageCharacterData {
                id = "poet_adib",
                modelResourceName = "Poet_Adib",
                nameAr = "الشاعر والأديب الفلسطيني",
                titleAr = "صوت القصيدة والهوية",
                cityId = "haifa",
                cityNameAr = "حيفا",
                eraAr = "الأدب العربي المعاصر",
                storyAr = "حملت القصيدة الفلسطينية ملامح الأرض والبرتقال والذاكرة إلى كل أنحاء العالم. كتب الشعراء والأدباء عن الأمل والجمال والكرامة الإنسانية لتبقى الكلمة العربية جسراً يربط الأجيال.",
                quizQuestionAr = "أي من الرموز التالية يتكرر في الأدب الفلسطيني؟",
                quizOptionsAr = new[] { "الزيتون وبرتقال يافا", "القطب المتجمد", "جبال الألب" },
                correctOptionIndex = 0,
                xpReward = 100,
                isLandmark = false,
                spawnBearingDeg = 200f,
                spawnDistanceMeters = 45f,
                accentColor = new Color(0.28f, 0.56f, 0.85f)
            },
            new HeritageCharacterData {
                id = "artist_tatreez",
                modelResourceName = "Artist_Tatreez",
                nameAr = "سيدة التطريز الفلسطيني",
                titleAr = "حافظة فن التطريز اليدوي",
                cityId = "bethlehem",
                cityNameAr = "بيت لحم",
                eraAr = "تراث عالمي - اليونسكو 2021",
                storyAr = "يعد الثوب الفلسطيني المطرز بغرزة الفلاح وثيقة ثقافية ناطقة، فلكل مدينة نقوشها وألوانها من نجمة رام الله إلى أشجار السرو وقبة الصخرة. أدرج فن التطريز في فلسطين على قائمة اليونسكو للتراث الثقافي عام 2021.",
                quizQuestionAr = "في أي عام أدرج التطريز الفلسطيني في قائمة اليونسكو للتراث؟",
                quizOptionsAr = new[] { "2021", "1995", "2010" },
                correctOptionIndex = 0,
                xpReward = 100,
                isLandmark = false,
                spawnBearingDeg = 290f,
                spawnDistanceMeters = 36f,
                accentColor = new Color(0.86f, 0.18f, 0.28f)
            },
            new HeritageCharacterData {
                id = "historian_quds",
                modelResourceName = "Historian_Quds",
                nameAr = "المؤرخ والرحالة المقدسي",
                titleAr = "حامل فانوس المعرفة والخرائط",
                cityId = "acre",
                cityNameAr = "عكا",
                eraAr = "العصور الإسلامية والرحلات التاريخية",
                storyAr = "يوثق المؤرخون والرحالة أسواق القدس وعكا ونابلس وخاناتها ومآذنها منذ قرون. بفانوس النحاس والخريطة المخطوطة، يرشدنا هذا الرحالة لاكتشاف الطبقات الحضارية المتعاقبة في كل مدينة فلسطينية.",
                quizQuestionAr = "أي أداة يستخدمها الرحالة لتحديد المواقع على الخرائط القديمة؟",
                quizOptionsAr = new[] { "البوصلة والخريطة", "السماعة الطبية", "المطرقة" },
                correctOptionIndex = 0,
                xpReward = 100,
                isLandmark = false,
                spawnBearingDeg = 340f,
                spawnDistanceMeters = 58f,
                accentColor = new Color(0.92f, 0.72f, 0.24f)
            },
            new HeritageCharacterData {
                id = "landmark_aqsa",
                modelResourceName = "Landmark_AqsaDome",
                nameAr = "منارة قبة الصخرة المشرفة",
                titleAr = "محطة المعرفة التراثية",
                cityId = "jerusalem",
                cityNameAr = "القدس",
                eraAr = "691 ميلادي - 72 هجري",
                storyAr = "تعد قبة الصخرة المشرفة من أروع تحف العمارة الإسلامية في العالم؛ شيدت عام 691 ميلادي بتصميم ثماني الأضلاع مزين بفسيفساء زرقاء وفيروزية وقبة ذهبية لامعة تتلألأ فوق هضبة الحرم القدسي الشريف.",
                quizQuestionAr = "ما هو الشكل الهندسي لمبنى قبة الصخرة المشرفة؟",
                quizOptionsAr = new[] { "ثماني الأضلاع", "مثلث", "مخروطي" },
                correctOptionIndex = 0,
                xpReward = 50,
                isLandmark = true,
                spawnBearingDeg = 0f,
                spawnDistanceMeters = 68f,
                accentColor = new Color(0.98f, 0.80f, 0.20f)
            }
        };

        public static PalestineCityData GetCity(string cityId)
        {
            for (int i = 0; i < Cities.Count; i++)
            {
                if (Cities[i].id == cityId) return Cities[i];
            }
            return Cities[0];
        }

        public static HeritageCharacterData GetCharacter(string id)
        {
            for (int i = 0; i < Characters.Count; i++)
            {
                if (Characters[i].id == id) return Characters[i];
            }
            return Characters[0];
        }
    }
}
