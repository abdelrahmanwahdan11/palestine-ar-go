using System;
using PalestineARGo.Audio;
using UnityEngine;

namespace PalestineARGo.AR
{
    /// <summary>
    /// Swipe-to-Throw physics controller for the luminous Olive Branch discovery token (OliveToken.fbx).
    /// Supports both touch swipe and desktop mouse drag with forgiving AR target-ring hit detection.
    /// </summary>
    public class OliveBranchProjectile : MonoBehaviour
    {
        public Transform targetTransform;
        public Camera arCamera;
        public float hitRadius = 0.72f;
        public bool CanThrow { get; set; } = true;

        public event Action OnTargetHit;
        public event Action OnMissReset;

        private bool _dragging;
        private bool _inFlight;
        private Vector2 _dragStartScreen;
        private Vector3 _velocity;
        private float _flightTime;
        private Vector3 _restLocalOffset = new Vector3(0f, -0.34f, 0.95f);

        private void Start()
        {
            if (arCamera == null) arCamera = Camera.main;
            ResetToHand();
        }

        public void ResetToHand()
        {
            _inFlight = false;
            _dragging = false;
            _velocity = Vector3.zero;
            _flightTime = 0f;
            if (arCamera != null)
            {
                transform.position = arCamera.transform.TransformPoint(_restLocalOffset);
                transform.rotation = arCamera.transform.rotation;
            }
            gameObject.SetActive(true);
        }

        private void Update()
        {
            if (_inFlight)
            {
                UpdateFlight();
                return;
            }

            if (arCamera != null)
            {
                Vector3 holdPos = arCamera.transform.TransformPoint(_restLocalOffset + new Vector3(0f, Mathf.Sin(Time.time * 3f) * 0.025f, 0f));
                transform.position = Vector3.Lerp(transform.position, holdPos, Time.deltaTime * 14f);
                transform.Rotate(Vector3.up, Time.deltaTime * 70f, Space.Self);
            }

            if (!CanThrow) return;

            if (Input.GetMouseButtonDown(0))
            {
                if (UnityEngine.EventSystems.EventSystem.current != null &&
                    UnityEngine.EventSystems.EventSystem.current.IsPointerOverGameObject())
                {
                    return;
                }
                _dragging = true;
                _dragStartScreen = Input.mousePosition;
            }
            else if (Input.GetMouseButtonUp(0) && _dragging)
            {
                _dragging = false;
                Vector2 delta = (Vector2)Input.mousePosition - _dragStartScreen;
                if (delta.y > 45f)
                {
                    Launch(delta);
                }
            }
        }

        public void Launch(Vector2 swipeDelta)
        {
            if (_inFlight || arCamera == null) return;
            _inFlight = true;
            _flightTime = 0f;
            HeritageAudioManager.Instance?.PlayThrow();

            float power = Mathf.Clamp(swipeDelta.magnitude / (Screen.height * 0.35f), 0.75f, 1.45f);
            float lateral = Mathf.Clamp(swipeDelta.x / Screen.width, -0.35f, 0.35f);
            Vector3 forward = arCamera.transform.forward;
            Vector3 right = arCamera.transform.right;
            Vector3 up = arCamera.transform.up;

            // Gentle aim assist towards target ring so mobile AR throwing feels rewarding
            Vector3 dir = (forward * 1.15f + up * 0.38f + right * lateral * 0.55f).normalized;
            if (targetTransform != null)
            {
                Vector3 toTarget = (targetTransform.position + Vector3.up * 0.9f) - transform.position;
                dir = Vector3.Lerp(dir, toTarget.normalized + Vector3.up * 0.25f, 0.55f).normalized;
            }

            _velocity = dir * (4.4f * power);
        }

        public void ThrowQuickTowardsTarget()
        {
            if (!CanThrow || _inFlight) return;
            Launch(new Vector2(0f, Screen.height * 0.30f));
        }

        private void UpdateFlight()
        {
            _flightTime += Time.deltaTime;
            _velocity += Vector3.down * 4.2f * Time.deltaTime;
            transform.position += _velocity * Time.deltaTime;
            transform.Rotate(new Vector3(360f, 180f, 0f) * Time.deltaTime, Space.Self);

            if (targetTransform != null)
            {
                Vector3 aimPoint = targetTransform.position + Vector3.up * 0.9f;
                if (Vector3.Distance(transform.position, aimPoint) <= hitRadius)
                {
                    _inFlight = false;
                    gameObject.SetActive(false);
                    OnTargetHit?.Invoke();
                    return;
                }
            }

            if (_flightTime > 2.2f)
            {
                ResetToHand();
                OnMissReset?.Invoke();
            }
        }
    }
}
