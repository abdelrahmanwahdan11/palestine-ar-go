using System;
using System.Collections;
using PalestineARGo.Core;
using PalestineARGo.Progression;
using UnityEngine;
#if UNITY_ANDROID
using UnityEngine.Android;
#endif

namespace PalestineARGo.Geo
{
    /// <summary>
    /// Dual-mode location manager supporting real Android GPS (with Lerp smoothing to remove jitter)
    /// AND Indoor Virtual Joystick exploration with instant teleport across 9 Palestinian cities.
    /// </summary>
    public class LocationServiceManager : MonoBehaviour
    {
        public static LocationServiceManager Instance { get; private set; }

        [Header("Exploration Controls")]
        public bool indoorJoystickMode = true;
        public float walkSpeedMetersPerSec = 9.5f; // brisk fun exploration speed on radar
        public float smoothingFactor = 6.5f;

        public double AnchorLatitude { get; private set; }
        public double AnchorLongitude { get; private set; }
        public Vector2 SmoothedLocalOffsetMeters { get; private set; } // (East X, North Z)
        public float PlayerHeadingDeg { get; private set; }
        public bool GpsActive { get; private set; }
        public string StatusTextAr { get; private set; } = "وضع التجول الحر مفعّل";

        public event Action<PalestineCityData> OnCityChanged;

        private Vector2 _targetLocalOffset;
        private Vector2 _virtualOffsetMeters;
        private bool _locationStarted;

        private const double EarthRadiusMeters = 6378137.0;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
            indoorJoystickMode = HeritageDatabase.UseIndoorJoystick;
            string initialCity = PlayerProgressionManager.Instance != null
                ? PlayerProgressionManager.Instance.Data.lastCityId
                : HeritageDatabase.ActiveCityId;
            ApplyCity(string.IsNullOrEmpty(initialCity) ? "jerusalem" : initialCity, false);
        }

        private void Start()
        {
            StartCoroutine(RequestAndStartGps());
        }

        private IEnumerator RequestAndStartGps()
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            if (!Permission.HasUserAuthorizedPermission(Permission.FineLocation))
            {
                Permission.RequestUserPermission(Permission.FineLocation);
                float wait = 0f;
                while (!Permission.HasUserAuthorizedPermission(Permission.FineLocation) && wait < 6f)
                {
                    wait += Time.deltaTime;
                    yield return null;
                }
            }
            if (!Permission.HasUserAuthorizedPermission(Permission.FineLocation))
            {
                StatusTextAr = "تم تفعيل وضع التجول الحر (صلاحية الموقع غير متاحة)";
                indoorJoystickMode = true;
                yield break;
            }
#endif
            if (!Input.location.isEnabledByUser)
            {
                StatusTextAr = "خدمة GPS مطفأة — التجول الحر جاهز";
                indoorJoystickMode = true;
                yield break;
            }

            Input.location.Start(5f, 3f);
            Input.compass.enabled = true;
            _locationStarted = true;

            int maxWait = 10;
            while (Input.location.status == LocationServiceStatus.Initializing && maxWait > 0)
            {
                yield return new WaitForSeconds(1f);
                maxWait--;
            }

            if (Input.location.status == LocationServiceStatus.Running)
            {
                GpsActive = true;
                StatusTextAr = indoorJoystickMode ? "التجول الحر مفعّل (GPS متاح)" : "تم الاتصال بموقع GPS بدقة";
            }
            else
            {
                GpsActive = false;
                indoorJoystickMode = true;
                StatusTextAr = "وضع التجول الحر مفعّل";
            }
        }

        public void SetIndoorMode(bool enabled)
        {
            indoorJoystickMode = enabled;
            HeritageDatabase.UseIndoorJoystick = enabled;
            StatusTextAr = enabled
                ? "وضع التجول الحر مفعّل"
                : (GpsActive ? "تتبع GPS الحقيقي مفعّل" : "جارٍ انتظار إشارة GPS...");
        }

        public void TeleportToCity(string cityId)
        {
            ApplyCity(cityId, true);
        }

        private void ApplyCity(string cityId, bool notify)
        {
            PalestineCityData city = HeritageDatabase.GetCity(cityId);
            HeritageDatabase.ActiveCityId = city.id;
            AnchorLatitude = city.latitude;
            AnchorLongitude = city.longitude;
            _virtualOffsetMeters = Vector2.zero;
            _targetLocalOffset = Vector2.zero;
            SmoothedLocalOffsetMeters = Vector2.zero;
            PlayerProgressionManager.Instance?.SetLastCity(city.id);
            StatusTextAr = "المدينة الحالية: " + city.nameAr;
            if (notify) OnCityChanged?.Invoke(city);
        }

        public void ApplyJoystickStep(Vector2 joystickInput, float deltaTime)
        {
            if (!indoorJoystickMode || joystickInput.sqrMagnitude < 0.002f) return;
            Vector2 move = joystickInput * (walkSpeedMetersPerSec * deltaTime);
            _virtualOffsetMeters += move;
            // Clamp virtual walking radius comfortably within radar arena (160m)
            _virtualOffsetMeters = Vector2.ClampMagnitude(_virtualOffsetMeters, 155f);
            PlayerHeadingDeg = Mathf.Atan2(joystickInput.x, joystickInput.y) * Mathf.Rad2Deg;
        }

        private void Update()
        {
            if (indoorJoystickMode || !GpsActive || Input.location.status != LocationServiceStatus.Running)
            {
                _targetLocalOffset = _virtualOffsetMeters;
            }
            else
            {
                LocationInfo info = Input.location.lastData;
                _targetLocalOffset = LatLonToLocalMeters(info.latitude, info.longitude);
                if (Input.compass.enabled)
                {
                    PlayerHeadingDeg = Mathf.LerpAngle(PlayerHeadingDeg, Input.compass.trueHeading, Time.deltaTime * 5f);
                }
            }

            SmoothedLocalOffsetMeters = Vector2.Lerp(
                SmoothedLocalOffsetMeters, _targetLocalOffset, Time.deltaTime * smoothingFactor);
        }

        public Vector2 LatLonToLocalMeters(double lat, double lon)
        {
            double dLat = (lat - AnchorLatitude) * Math.PI / 180.0;
            double dLon = (lon - AnchorLongitude) * Math.PI / 180.0;
            double meanLatRad = AnchorLatitude * Math.PI / 180.0;
            float north = (float)(dLat * EarthRadiusMeters);
            float east = (float)(dLon * EarthRadiusMeters * Math.Cos(meanLatRad));
            return new Vector2(east, north);
        }

        public static float HaversineDistance(double lat1, double lon1, double lat2, double lon2)
        {
            double rLat1 = lat1 * Math.PI / 180.0;
            double rLat2 = lat2 * Math.PI / 180.0;
            double dLat = (lat2 - lat1) * Math.PI / 180.0;
            double dLon = (lon2 - lon1) * Math.PI / 180.0;
            double a = Math.Sin(dLat / 2) * Math.Sin(dLat / 2) +
                       Math.Cos(rLat1) * Math.Cos(rLat2) * Math.Sin(dLon / 2) * Math.Sin(dLon / 2);
            double c = 2 * Math.Atan2(Math.Sqrt(a), Math.Sqrt(1 - a));
            return (float)(EarthRadiusMeters * c);
        }

        private void OnDestroy()
        {
            if (_locationStarted)
            {
                Input.location.Stop();
            }
        }
    }
}
