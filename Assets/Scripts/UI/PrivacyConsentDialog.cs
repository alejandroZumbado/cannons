using System;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Pregunta de anuncios personalizados (solo Android con LevelPlay, ver <see cref="AndroidAds"/>) y el botón
/// del menú que la vuelve a abrir. Hecho por código con el tema pirata, como LanguageToggle: en WebGL/PC nunca
/// se crea. Basado en TSD (PrivacyConsentDialog).
/// </summary>
public class PrivacyConsentDialog : MonoBehaviour
{
    // Play exige el enlace también dentro de la app.
    // TODO: hoy da 404; publicar docs/store/privacy.html en cannons-build antes de subir a Play.
    const string PrivacyPolicyUrl = "https://alejandrozumbado.github.io/cannons-build/privacy.html";

    const int DialogSortingOrder = 31000;  // sobre todo el menú, debajo de la intro (32000): aparece al terminarla
    const int MenuButtonSortingOrder = 10; // como LanguageToggle
    static readonly Vector2 PanelSize = new Vector2(1400, 860);
    static readonly Vector2 AnswerSize = new Vector2(440, 110);
    static readonly Vector2 MenuButtonSize = new Vector2(240, 80);
    static readonly Color Backdrop = new Color(0f, 0f, 0f, 0.75f);

    static PrivacyConsentDialog open;
    Action<bool> onAnswered;

    /// <summary>Abre la pregunta; no hace nada si ya está abierta.</summary>
    /// <param name="onAnswered">Recibe true si el jugador acepta anuncios personalizados.</param>
    public static void Show(Action<bool> onAnswered)
    {
        if (open != null) return;
        RectTransform canvas = UiFactory.CreateOverlayCanvas(nameof(PrivacyConsentDialog), DialogSortingOrder, clickable: true);
        open = canvas.gameObject.AddComponent<PrivacyConsentDialog>();
        open.onAnswered = onAnswered;
        open.Build(canvas);
    }

    /// <summary>Botón "Privacidad" abajo a la derecha del menú. Vive en la escena: se va al salir del menú.</summary>
    public static void AddMenuButton(Action onClick)
    {
        RectTransform canvas = UiFactory.CreateOverlayCanvas("PrivacyMenuCanvas", MenuButtonSortingOrder, clickable: true);
        Button button = UiFactory.CreateButton(canvas, "PrivacyButton", MenuButtonSize, Color.white, 36f, () => onClick(), out TMP_Text label);
        label.text = Loc.T("menu.privacy");
        UiFactory.Anchor((RectTransform)button.transform, new Vector2(1f, 0f), new Vector2(-30, 30), MenuButtonSize);
    }

    void Build(RectTransform canvas)
    {
        Image backdrop = UiFactory.CreatePanel(canvas, "Backdrop", Backdrop, blocksClicks: true); // tapa el menú
        UiFactory.Stretch(backdrop.rectTransform);

        Image panel = UiFactory.CreatePanel(canvas, "Panel", Color.white, blocksClicks: true);
        UiFactory.Anchor(panel.rectTransform, new Vector2(0.5f, 0.5f), Vector2.zero, PanelSize);
        UiTheme.ApplyPlank(panel, Color.white);
        RectTransform root = panel.rectTransform;

        TMP_Text title = UiFactory.CreateLabel(root, "Title", 64f);
        title.text = Loc.T("privacy.title");
        UiFactory.Outline(title);
        UiFactory.Anchor(title.rectTransform, new Vector2(0.5f, 1f), new Vector2(0, -60), new Vector2(1200, 90));

        // texto largo con la fuente por defecto de TextMeshPro: la pirata cuesta leer en párrafos
        TMP_Text body = UiFactory.CreateLabel(root, "Body", 34f, TMP_Settings.defaultFontAsset);
        body.text = Loc.T("privacy.body");
        body.textWrappingMode = TextWrappingModes.Normal;
        UiFactory.Outline(body);
        UiFactory.Anchor(body.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0, 40), new Vector2(1200, 460));

        // mismo tamaño y color a propósito: un "Aceptar" destacado no sería una elección libre
        AddButton(root, "Decline", "privacy.decline", new Vector2(-260, 150), AnswerSize, 44f, () => Answer(false));
        AddButton(root, "Accept", "privacy.accept", new Vector2(260, 150), AnswerSize, 44f, () => Answer(true));
        AddButton(root, "Policy", "privacy.policy", new Vector2(0, 50), new Vector2(520, 80), 32f,
            () => Application.OpenURL(PrivacyPolicyUrl));
    }

    static void AddButton(RectTransform parent, string name, string textKey, Vector2 position, Vector2 size,
                          float fontSize, Action onClick)
    {
        Button button = UiFactory.CreateButton(parent, name, size, Color.white, fontSize, () => onClick(), out TMP_Text label);
        label.text = Loc.T(textKey);
        UiFactory.Anchor((RectTransform)button.transform, new Vector2(0.5f, 0f), position, size);
    }

    void Answer(bool granted)
    {
        Destroy(gameObject);
        open = null;
        onAnswered?.Invoke(granted);
    }
}
