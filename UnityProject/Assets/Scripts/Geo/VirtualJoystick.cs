using UnityEngine;
using UnityEngine.EventSystems;

namespace PalestineARGo.Geo
{
    /// <summary>
    /// Smooth on-screen analog joystick for Indoor Exploration Mode.
    /// Compatible with Active Input Handling = Both and uGUI touch/mouse input.
    /// </summary>
    public class VirtualJoystick : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler
    {
        public RectTransform background;
        public RectTransform handle;
        public float handleRange = 64f;

        public Vector2 InputVector { get; private set; }
        public bool IsDragging { get; private set; }

        private Vector2 _centerScreenPos;

        public void OnPointerDown(PointerEventData eventData)
        {
            IsDragging = true;
            UpdateJoystick(eventData);
        }

        public void OnDrag(PointerEventData eventData)
        {
            UpdateJoystick(eventData);
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            IsDragging = false;
            InputVector = Vector2.zero;
            if (handle != null) handle.anchoredPosition = Vector2.zero;
        }

        private void UpdateJoystick(PointerEventData eventData)
        {
            if (background == null) return;
            RectTransformUtility.ScreenPointToLocalPointInRectangle(
                background, eventData.position, eventData.pressEventCamera, out Vector2 localPoint);
            float radius = Mathf.Max(20f, background.rect.width * 0.42f);
            Vector2 normalized = Vector2.ClampMagnitude(localPoint / radius, 1f);
            InputVector = normalized;
            if (handle != null)
            {
                handle.anchoredPosition = normalized * Mathf.Min(handleRange, radius);
            }
        }

        private void Update()
        {
            if (!IsDragging && handle != null && handle.anchoredPosition.sqrMagnitude > 0.1f)
            {
                handle.anchoredPosition = Vector2.Lerp(handle.anchoredPosition, Vector2.zero, Time.deltaTime * 12f);
            }
        }
    }
}
