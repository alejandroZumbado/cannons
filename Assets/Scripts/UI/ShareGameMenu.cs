using Cannons.Share;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

/// <summary>
/// "Compartir juego" del menú (2026-12-23, pedido de Alejandro: invitar con link + QR + compartir, lo más fácil).
/// Cannons es de un jugador (sin salas): comparte el link del juego, no una partida.
/// Botón arriba a la derecha, bajo el de idioma; abre un panel con QR, link, Compartir (menú nativo en
/// Android, navigator.share en web, si no copia) y Copiar link. Todo por código, como LanguageToggle.
/// No sale dentro de CrazyGames: el portal no permite enlaces que saquen al jugador a otro sitio.
/// </summary>
public class ShareGameMenu : MonoBehaviour
{
    // Web jugable en cualquier dispositivo (Pages). Cuando Play publique la app, valorar el link de la ficha.
    public const string GameUrl = "https://alejandrozumbado.github.io/cannons-build/";

    const string MenuScene = "Menu";
    const int ButtonSortingOrder = 10;    // como LanguageToggle
    const int PanelSortingOrder = 31000;  // sobre el menú, debajo de la intro (32000)
    static readonly Vector2 ButtonSize = new Vector2(240, 80);
    static readonly Vector2 PanelSize = new Vector2(1400, 820);
    static readonly Vector2 ActionSize = new Vector2(420, 100);
    static readonly Color Backdrop = new Color(0f, 0f, 0f, 0.75f);

    TMP_Text buttonLabel;
    GameObject panel;   // canvas del panel abierto (null = cerrado)
    Texture2D qr;       // se crea al abrir y se destruye al cerrar
    TMP_Text status;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Install()
    {
        SceneManager.sceneLoaded += (scene, _) =>
        {
            if (scene.name != MenuScene) return;
            if (PortalSdk.IsPortal && !Application.isEditor) return; // en el Editor el SDK simula el portal: se deja probar
            new GameObject(nameof(ShareGameMenu)).AddComponent<ShareGameMenu>();
        };
    }

    void Start()
    {
        RectTransform canvas = UiFactory.CreateOverlayCanvas("ShareCanvas", ButtonSortingOrder, clickable: true, transform);
        Button button = UiFactory.CreateButton(canvas, "ShareButton", ButtonSize, Color.white, 40f, Open, out buttonLabel);
        // bajo el botón de idioma (arriba derecha, 80 de alto + 20 de aire)
        UiFactory.Anchor((RectTransform)button.transform, new Vector2(1f, 1f), new Vector2(-30, -130), ButtonSize);
        Loc.Changed += Refresh;
        Refresh();
    }

    void OnDestroy()
    {
        Loc.Changed -= Refresh;
        Close();
    }

    void Refresh() => buttonLabel.text = Loc.T("menu.share");

    void Open()
    {
        if (panel != null) return;
        RectTransform canvas = UiFactory.CreateOverlayCanvas("SharePanel", PanelSortingOrder, clickable: true, transform);
        panel = canvas.gameObject;

        Image backdrop = UiFactory.CreatePanel(canvas, "Backdrop", Backdrop, blocksClicks: true);
        UiFactory.Stretch(backdrop.rectTransform);
        backdrop.gameObject.AddComponent<Button>().onClick.AddListener(Close); // tocar afuera cierra

        Image plank = UiFactory.CreatePanel(canvas, "Panel", Color.white, blocksClicks: true);
        UiFactory.Anchor(plank.rectTransform, new Vector2(0.5f, 0.5f), Vector2.zero, PanelSize);
        UiTheme.ApplyPlank(plank, Color.white);
        RectTransform root = plank.rectTransform;

        TMP_Text title = UiFactory.CreateLabel(root, "Title", 64f);
        title.text = Loc.T("share.title");
        UiFactory.Outline(title);
        UiFactory.Anchor(title.rectTransform, new Vector2(0.5f, 1f), new Vector2(0, -50), new Vector2(1200, 90));

        BuildQr(root);
        BuildActions(root);
    }

    // QR a la izquierda; si el link no cupiera (no pasa con el actual) queda solo el link y los botones
    void BuildQr(RectTransform root)
    {
        try
        {
            qr = QrTexture.Create(GameUrl);
        }
        catch (System.Exception e)
        {
            Debug.LogException(e);
            return;
        }
        var go = new GameObject("Qr", typeof(RawImage));
        var image = go.GetComponent<RawImage>();
        image.rectTransform.SetParent(root, false);
        image.texture = qr;
        image.raycastTarget = false;
        UiFactory.Anchor(image.rectTransform, new Vector2(0f, 0.5f), new Vector2(110, -40), new Vector2(480, 480));
    }

    void BuildActions(RectTransform root)
    {
        var column = new Vector2(0.5f, 0.5f);
        const float x = 280f; // columna derecha del panel

        TMP_Text hint = UiFactory.CreateLabel(root, "Hint", 34f, TMP_Settings.defaultFontAsset);
        hint.text = Loc.T("share.hint");
        UiFactory.Outline(hint);
        UiFactory.Anchor(hint.rectTransform, column, new Vector2(x, 200), new Vector2(700, 60));

        // link con la fuente de TextMeshPro: la pirata no tiene ":" ni "/" garantizados
        TMP_Text link = UiFactory.CreateLabel(root, "Link", 30f, TMP_Settings.defaultFontAsset);
        link.text = GameUrl;
        link.color = new Color(1f, 0.85f, 0.35f);
        UiFactory.Outline(link);
        UiFactory.Anchor(link.rectTransform, column, new Vector2(x, 140), new Vector2(700, 50));

        AddAction(root, "Send", "share.send", new Vector2(x, 40), Send);
        AddAction(root, "Copy", "share.copy", new Vector2(x, -80), Copy);
        AddAction(root, "Close", "share.close", new Vector2(x, -260), Close);

        status = UiFactory.CreateLabel(root, "Status", 32f, TMP_Settings.defaultFontAsset);
        UiFactory.Outline(status);
        UiFactory.Anchor(status.rectTransform, column, new Vector2(x, -165), new Vector2(700, 50));
    }

    static void AddAction(RectTransform root, string name, string key, Vector2 position, UnityEngine.Events.UnityAction onClick)
    {
        Button button = UiFactory.CreateButton(root, name, ActionSize, Color.white, 44f, onClick, out TMP_Text label);
        label.text = Loc.T(key);
        UiFactory.Anchor((RectTransform)button.transform, new Vector2(0.5f, 0.5f), position, ActionSize);
    }

    void Send()
    {
        var result = NativeShare.Share(Loc.Format("share.message", GameUrl), GameUrl, Loc.T("share.chooser"));
        ShowResult(result);
    }

    void Copy() => ShowResult(NativeShare.Copy(GameUrl));

    // Shared = el sistema mostró su menú: nada que decir. Failed = el link sigue a la vista para copiarlo a mano.
    void ShowResult(NativeShare.Result result)
    {
        if (status != null)
            status.text = result == NativeShare.Result.Copied ? Loc.T("share.copied") : "";
    }

    void Close()
    {
        if (qr != null) Destroy(qr);
        qr = null;
        if (panel != null) Destroy(panel);
        panel = null;
        status = null;
    }
}
