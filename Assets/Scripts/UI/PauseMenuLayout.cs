using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Ordena el menú de pausa por código, sin tocar la escena (pedido de Alejandro 2026-12-21: el marco tapaba
/// toda la pantalla y las opciones quedaban sueltas). Fondo oscuro a pantalla completa, marco centrado con
/// margen y las cuatro opciones en 2x2 sobre tablas de madera.
/// El Canvas de Game está en píxeles fijos, así que un tamaño fijo tapa una ventana chica: el marco se
/// escala según el Canvas, también si cambia de tamaño con la pausa abierta. No se cambia el modo del
/// Canvas porque achicaría los medallones de la partida y los paneles de ganar/perder.
/// </summary>
public class PauseMenuLayout : MonoBehaviour
{
    // Medidas en píxeles del arte BGOptions.png (1536x1024), que trae borde transparente alrededor del marco
    static readonly Vector2 ArtSize = new Vector2(1536f, 1024f);
    static readonly Vector2 VisibleSize = new Vector2(1425f, 830f);
    const float VisibleCenterY = 38f;   // el marco dibujado está 38 px por encima del centro de la imagen
    const float InnerCenterY = -6f;     // centro del hueco interior del marco

    // parte máxima de la pantalla que ocupa el marco: el resto deja ver el juego
    const float MaxWidth = 0.86f;
    const float MaxHeight = 0.82f;

    static readonly Vector2 ButtonSize = new Vector2(460f, 175f);
    static readonly Vector2 ButtonGap = new Vector2(40f, 40f);
    const float TextSideMargin = 62f;   // el texto no pisa las cortinas de la tabla
    const float FontSize = 64f;
    const float OptionsScale = 1.2f;    // caja de Opciones respecto del marco: entra en el hueco aun con el botón de vibración

    static readonly Color Dim = new Color(0f, 0f, 0f, 0.6f);

    // de izquierda a derecha y de arriba abajo; se identifican por la función que llaman, no por el nombre del objeto
    static readonly string[] ButtonOrder =
    {
        nameof(PauseUI.OnResumePressed), nameof(PauseUI.OnRetryPressed),
        nameof(PauseUI.OnOptionsPressed), nameof(PauseUI.OnMenuPressed),
    };

    RectTransform frame;
    RectTransform buttons;
    RectTransform optionsBox;

    /// <summary>Arma el menú sobre el panel de pausa de la escena. Llamar una sola vez, con el panel ya creado.</summary>
    public static PauseMenuLayout Install(GameObject pausePanel, GameObject optionsPanel)
    {
        var layout = pausePanel.AddComponent<PauseMenuLayout>();
        layout.Build(optionsPanel);
        return layout;
    }

    /// <summary>Con Opciones abierto los botones de la pausa se ocultan: asomaban por los costados de la caja.</summary>
    public void ShowButtons(bool visible) => buttons.gameObject.SetActive(visible);

    void Build(GameObject optionsPanel)
    {
        List<Button> found = FindButtons(optionsPanel);
        var root = (RectTransform)transform;

        // Imágenes nuevas en vez de reusar las del prefab: las heredadas (pack UI Samples) traen componentes
        // apagados y materiales propios, y modificadas no se veían (probado 12-21).
        var background = GetComponent<Image>();
        Sprite art = background != null ? background.sprite : null;
        if (background != null) background.enabled = false;
        var oldLayout = GetComponent<LayoutGroup>(); // repartía los botones por todo el panel
        if (oldLayout != null) oldLayout.enabled = false;
        UiFactory.Stretch(root);

        Image frameImage = UiFactory.CreatePanel(root, "Frame", Color.white, blocksClicks: true);
        frameImage.sprite = art;
        frameImage.preserveAspect = true;
        frame = frameImage.rectTransform;
        frame.SetAsFirstSibling(); // detrás de Opciones
        frame.sizeDelta = ArtSize;

        // fondo oscuro a pantalla completa, detrás del marco; también frena los clics al juego
        Image dim = UiFactory.CreatePanel(root, "Dim", Dim, blocksClicks: true);
        UiFactory.Stretch(dim.rectTransform);
        dim.transform.SetAsFirstSibling();

        buttons = new GameObject("Buttons", typeof(RectTransform)).GetComponent<RectTransform>();
        buttons.SetParent(frame, false);
        UiFactory.Stretch(buttons);
        for (int i = 0; i < found.Count; i++) PlaceButton(found[i], i);

        if (optionsPanel != null)
        {
            // el layout viejo del panel le había dado posición y tamaño 0: ahora ocupa toda la pantalla
            UiFactory.Stretch((RectTransform)optionsPanel.transform);
            optionsBox = optionsPanel.transform.Find("Box") as RectTransform;
            // el fondo de la pausa ya oscurece: el de Opciones queda invisible, solo frena los clics
            if (optionsPanel.TryGetComponent(out Image overlay)) overlay.color = Color.clear;
        }
        Fit();
    }

    // las opciones del menú en el orden de ButtonOrder; avisa si la escena ya no tiene alguna
    List<Button> FindButtons(GameObject optionsPanel)
    {
        var all = new List<Button>(GetComponentsInChildren<Button>(true));
        if (optionsPanel != null) all.RemoveAll(b => b.transform.IsChildOf(optionsPanel.transform)); // "Cerrar" también llama a OnOptionsPressed
        var ordered = new List<Button>();
        foreach (string method in ButtonOrder)
        {
            Button match = all.Find(b => b.onClick.GetPersistentEventCount() > 0 && b.onClick.GetPersistentMethodName(0) == method);
            if (match != null) ordered.Add(match);
            else Debug.LogWarning($"[PauseMenuLayout] No hay botón de pausa que llame a {method}.");
        }
        return ordered;
    }

    void PlaceButton(Button button, int index)
    {
        var rt = (RectTransform)button.transform;
        rt.SetParent(buttons, false);
        int column = index % 2, row = index / 2;
        Vector2 step = ButtonSize + ButtonGap;
        UiFactory.Anchor(rt, new Vector2(0.5f, 0.5f),
                         new Vector2((column - 0.5f) * step.x, InnerCenterY + (0.5f - row) * step.y), ButtonSize);

        // la imagen del botón estaba apagada en la escena (eran solo letras y se tocaba solo sobre ellas):
        // tabla nueva detrás del texto; el clic sobre ella llega al Button del padre
        if (button.TryGetComponent(out Image old)) old.enabled = false;
        Image plank = UiFactory.CreatePanel(rt, "Plank", Color.white, blocksClicks: true);
        UiFactory.Stretch(plank.rectTransform);
        plank.rectTransform.sizeDelta = Vector2.zero;
        plank.transform.SetAsFirstSibling();
        UiTheme.ApplyPlank(plank, Color.white);
        plank.pixelsPerUnitMultiplier = UiTheme.Current != null && UiTheme.Current.plank != null
            ? UiTheme.Current.plank.rect.height / ButtonSize.y : 1f; // estirada su tamaño es 0: ApplyPlank no lo puede medir
        button.targetGraphic = plank;

        var label = button.GetComponentInChildren<TMPro.TMP_Text>(true);
        if (label == null) return;
        UiFactory.Stretch(label.rectTransform);
        label.margin = new Vector4(TextSideMargin, 0f, TextSideMargin, 0f);
        label.alignment = TMPro.TextAlignmentOptions.Center;
        label.textWrappingMode = TMPro.TextWrappingModes.NoWrap;
        label.enableAutoSizing = true; // textos largos se achican en vez de salirse de la tabla
        label.fontSizeMin = FontSize * 0.5f;
        label.fontSizeMax = FontSize;
        label.raycastTarget = false;
        UiFactory.Outline(label);
    }

    void OnEnable() => Fit();

    // el panel ocupa todo el Canvas: esto avisa al girar el teléfono, agrandar la ventana o pasar a pantalla completa
    void OnRectTransformDimensionsChange() => Fit();

    void Fit()
    {
        if (frame == null) return; // Unity llama antes de Build
        Vector2 screen = ((RectTransform)transform.parent).rect.size;
        if (screen.x <= 0f || screen.y <= 0f) return; // Canvas sin medir todavía: OnEnable lo repite

        float scale = Mathf.Min(screen.x * MaxWidth / VisibleSize.x, screen.y * MaxHeight / VisibleSize.y);
        frame.localScale = new Vector3(scale, scale, 1f);
        frame.anchoredPosition = new Vector2(0f, -VisibleCenterY * scale);
        if (optionsBox == null) return;
        optionsBox.localScale = new Vector3(scale * OptionsScale, scale * OptionsScale, 1f);
        optionsBox.anchoredPosition = new Vector2(0f, (InnerCenterY - VisibleCenterY) * scale);
    }
}
