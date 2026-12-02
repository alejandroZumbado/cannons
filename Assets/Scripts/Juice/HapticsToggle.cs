using TMPro;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Botón "Vibración: Sí/No" dentro del panel Opciones de la pausa (2026-12-02, pendiente para Play Store).
/// Se construye por código (mismo patrón que TutorialHints/LanguageToggle): la escena Game no cambia.
/// Solo en Android: es la única plataforma donde Haptics vibra, en PC/WebGL el botón no haría nada.
/// </summary>
public class HapticsToggle : MonoBehaviour
{
    const float ButtonHeight = 80f;   // igual que "Cerrar" del panel (PauseOptionsSetup)
    const float BoxGrowth = 110f;     // alto del botón + spacing del VerticalLayoutGroup (30)

    TMP_Text label;

    /// <summary>
    /// Agrega el botón al panel de Opciones, antes de "Close Button".
    /// No hace nada fuera de Android o si el panel no tiene la estructura de PauseOptionsSetup (lo avisa).
    /// </summary>
    public static void Install(GameObject optionsPanel)
    {
#if UNITY_ANDROID
        if (optionsPanel == null) return;
        var box = optionsPanel.transform.Find("Box") as RectTransform;
        Transform close = box != null ? box.Find("Close Button") : null;
        if (box == null || close == null)
        {
            Debug.LogWarning("[HapticsToggle] Panel de Opciones sin Box/Close Button (¿cambió PauseOptionsSetup?): sin botón de vibración.");
            return;
        }

        box.sizeDelta += new Vector2(0f, BoxGrowth);
        Button button = UiFactory.CreateButton(box, "Haptics Button", new Vector2(0f, ButtonHeight), Color.white,
                                               40f, Haptics.Toggle, out TMP_Text text);
        button.transform.SetSiblingIndex(close.GetSiblingIndex()); // queda justo arriba de "Cerrar"
        var toggle = button.gameObject.AddComponent<HapticsToggle>();
        toggle.label = text;
        toggle.Refresh();
        button.onClick.AddListener(toggle.Refresh);
#endif
    }

    void OnEnable()
    {
        Loc.Changed += Refresh;
        Refresh();
    }

    void OnDisable() => Loc.Changed -= Refresh;

    void Refresh()
    {
        if (label != null)
            label.text = Loc.T(Haptics.Enabled ? "game.vibration_on" : "game.vibration_off");
    }
}
