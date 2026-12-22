using TMPro;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Botón "Saltar nivel" del panel de derrota (solo portal, ver <see cref="AdPolicy"/>). Es una copia del
/// botón Reintentar: mismo tamaño y estilo, para que la opción gratis no quede escondida (regla de
/// CrazyGames). Lleva un icono de video para que se sepa que hay un anuncio antes de pulsarlo.
/// </summary>
public class SkipLevelButton : MonoBehaviour
{
    const float IconSize = 64f;
    const int IconPixels = 64;
    static Sprite iconSprite;

    Button button;
    TMP_Text label;
    Image icon;

    /// <summary>Crea el botón en la zona libre del panel copiando <paramref name="template"/>.</summary>
    public static SkipLevelButton Create(Transform panel, Button template)
    {
        var copy = Instantiate(template, panel);
        copy.name = "SkipLevel";
        var skip = copy.gameObject.AddComponent<SkipLevelButton>();
        skip.Setup(copy);
        return skip;
    }

    void Setup(Button copy)
    {
        button = copy;
        // evento nuevo: el clonado traería el "Reintentar" puesto en la escena
        button.onClick = new Button.ButtonClickedEvent();
        button.onClick.AddListener(() => Sfx.Play(SfxId.Click));
        button.onClick.AddListener(Watch);

        label = GetComponentInChildren<TMP_Text>(true);
        var localized = label.GetComponent<LocalizedText>(); // volvería a escribir "Reintentar"
        if (localized != null) DestroyImmediate(localized);
        label.textWrappingMode = TextWrappingModes.NoWrap;
        label.overflowMode = TextOverflowModes.Overflow;

        var rect = (RectTransform)transform;
        Vector2 size = rect.rect.size;
        UiFactory.Anchor(rect, new Vector2(0.5f, EndScreenText.LowerArea), Vector2.zero, size);
        rect.pivot = new Vector2(0.5f, 0.5f);
        if (GetComponent<LayoutElement>() == null) gameObject.AddComponent<LayoutElement>().ignoreLayout = true;

        icon = new GameObject("VideoIcon", typeof(Image)).GetComponent<Image>();
        icon.transform.SetParent(label.transform, false);
        icon.sprite = VideoIcon();
        icon.color = EndScreenText.ValueColor;
        icon.raycastTarget = true; // tocar el icono también cuenta
    }

    /// <summary>Muestra u oculta el botón, con el texto en el idioma actual.</summary>
    public void Refresh(bool visible)
    {
        gameObject.SetActive(visible);
        if (!visible) return;
        button.interactable = true;
        icon.enabled = true;
        label.text = Loc.T("game.skip");
        // el icono va pegado a la izquierda del texto, sea cual sea el idioma
        label.ForceMeshUpdate();
        UiFactory.Anchor(icon.rectTransform, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(IconSize, IconSize));
        icon.rectTransform.anchoredPosition = new Vector2(-(label.preferredWidth + IconSize) * 0.5f - 16f, 0f);
    }

    void Watch()
    {
        PortalSdk.ShowRewarded(
            () => LevelManager.Instance?.SkipLevel(),
            () =>
            {
                // sin anuncio no hay premio: se avisa en el mismo botón; Reintentar sigue ahí
                button.interactable = false;
                icon.enabled = false;
                label.text = Loc.T("game.no_ad");
            });
    }

    // cuadro con un triángulo de "reproducir" hueco, dibujado por código (la fuente pirata no trae el símbolo)
    static Sprite VideoIcon()
    {
        if (iconSprite != null) return iconSprite;
        var texture = new Texture2D(IconPixels, IconPixels, TextureFormat.RGBA32, false);
        for (int y = 0; y < IconPixels; y++)
        for (int x = 0; x < IconPixels; x++)
        {
            float u = (x + 0.5f) / IconPixels, v = (y + 0.5f) / IconPixels;
            bool screen = u > 0.04f && u < 0.96f && v > 0.14f && v < 0.86f;
            bool play = u > 0.36f && u < 0.70f && Mathf.Abs(v - 0.5f) < (0.70f - u) * 0.65f;
            texture.SetPixel(x, y, screen && !play ? Color.white : Color.clear);
        }
        texture.Apply();
        iconSprite = Sprite.Create(texture, new Rect(0, 0, IconPixels, IconPixels), new Vector2(0.5f, 0.5f));
        return iconSprite;
    }
}
