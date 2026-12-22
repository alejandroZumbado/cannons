using UnityEngine;

/// <summary>
/// Escala los paneles de Ganar y Perder para que entren en cualquier pantalla (pedido 2026-12-21, mismo
/// problema que tenía la pausa). El Canvas de Game está en píxeles fijos y el panel mide 1103x735: en una
/// ventana chica o en vertical se salía de la pantalla. No se cambia el modo del Canvas porque achicaría
/// los medallones de la partida (ver <see cref="PauseMenuLayout"/>).
/// Escala uniforme sobre el panel entero: botones y placa de contraseña (EndScreenText) van con él.
/// Al mostrarse oculta el medallión del nivel, como la pausa: en pantallas chicas apaisadas pisaba la
/// esquina del panel. No se restaura: tras ganar o perder la escena siempre se recarga.
/// </summary>
public class EndPanelFit : MonoBehaviour
{
    // mismas proporciones máximas que el marco de la pausa, para que los tres menús se vean del mismo tamaño
    const float MaxWidth = 0.86f;
    const float MaxHeight = 0.82f;

    RectTransform panel;
    RectTransform canvasRect;
    Vector2 baseSize;      // tamaño del panel en la escena, sin escalar
    Vector2 lastScreen;
    // false durante Install: AddComponent llama a OnEnable con el panel aún activo en la escena, y eso no es mostrarlo
    bool ready;

    /// <summary>Agregar en Awake del panel, antes de apagarlo. Avisa y no hace nada si el panel no está en un Canvas.</summary>
    public static void Install(GameObject panelObject)
    {
        var fit = panelObject.AddComponent<EndPanelFit>();
        fit.panel = (RectTransform)panelObject.transform;
        fit.baseSize = fit.panel.rect.size;
        var canvas = panelObject.GetComponentInParent<Canvas>(true);
        if (canvas != null) fit.canvasRect = (RectTransform)canvas.rootCanvas.transform;
        else Debug.LogWarning($"[EndPanelFit] {panelObject.name} no está dentro de un Canvas: no se escala.");
        fit.ready = true;
    }

    void OnEnable()
    {
        if (!ready) return;
        HideLevelBadge();
        Fit(force: true);
    }

    static void HideLevelBadge()
    {
        var badge = FindFirstObjectByType<LvlDisplay>();
        if (badge != null) badge.gameObject.SetActive(false);
    }

    // El panel tiene tamaño fijo, así que no recibe OnRectTransformDimensionsChange cuando el Canvas cambia
    // (girar el teléfono, pantalla completa): se compara el tamaño del Canvas cada frame, solo mientras se ve.
    void LateUpdate() => Fit(force: false);

    void Fit(bool force)
    {
        if (panel == null || canvasRect == null) return;
        Vector2 screen = canvasRect.rect.size;
        if (screen.x <= 0f || screen.y <= 0f || baseSize.x <= 0f || baseSize.y <= 0f) return; // Canvas sin medir todavía
        if (!force && screen == lastScreen) return;
        lastScreen = screen;

        float scale = Mathf.Min(screen.x * MaxWidth / baseSize.x, screen.y * MaxHeight / baseSize.y);
        panel.localScale = new Vector3(scale, scale, 1f);
    }
}
