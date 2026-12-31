using Il2CppScheduleOne.DevUtilities;
using Il2CppScheduleOne.UI;
using Il2CppTMPro;
using UnityEngine;

namespace RX7FD
{
    /// <summary>The driving mode below the game's speed display, in the same lettering.</summary>
    internal static class Hud
    {
        private static TextMeshProUGUI _text;
        private static bool? _drift;

        internal static void Show(Car mine)
        {
            bool on = mine != null && mine.V.LocalPlayerIsDriver;
            if (_text == null)
            {
                if (!on || !Singleton<VehicleCanvas>.InstanceExists) return;
                var speed = Singleton<VehicleCanvas>.Instance.SpeedText;
                _text = Object.Instantiate(speed, speed.transform.parent);
                _text.name = "RX-7 mode";
                _text.enableAutoSizing = false;
                _text.enableWordWrapping = false;
                _text.fontSize = speed.fontSize * 0.45f;
                _text.rectTransform.anchoredPosition = speed.rectTransform.anchoredPosition + new Vector2(0f, -42f);
                _drift = null;
            }
            if (_text.gameObject.activeSelf != on) _text.gameObject.SetActive(on);
            if (!on || _drift == mine.Drift) return;
            _drift = mine.Drift;
            _text.text = mine.Drift ? "DRIFT MODE" : "CASUAL MODE";
            _text.color = mine.Drift ? new Color(1f, 0.55f, 0.1f) : Color.white;
        }
    }
}
