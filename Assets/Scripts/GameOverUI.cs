using UnityEngine;
using UnityEngine.UI;

public class GameOverUI : MonoBehaviour
{
    [SerializeField] private GameObject btnPausar;

    // creado por código la primera vez que toca ofrecerlo (solo portal)
    private SkipLevelButton skipButton;
    private bool skipOffered;

    // sin consejo de texto al perder (quitado 2026-11-30, pedido del usuario: el juego enseña sin texto)
    void Awake()
    {
        EndPanelFit.Install(gameObject); // tamaño fijo tapaba pantallas chicas (2026-12-21)
        gameObject.SetActive(false);
    }

    public void Show()
    {
        gameObject.SetActive(true);
        if (btnPausar != null) btnPausar.SetActive(false);
        OfferSkip();
    }

    void OfferSkip()
    {
        skipOffered = AdPolicy.ShouldOfferSkip();
        if (skipOffered && skipButton == null)
        {
            Button retry = FindRetryButton();
            if (retry != null) skipButton = SkipLevelButton.Create(transform, retry);
            else Debug.LogWarning("[GameOverUI] No se encontró el botón Reintentar: no se ofrece saltar.");
        }
        if (skipButton != null) skipButton.Refresh(skipOffered);
    }

    // el botón de la escena que llama OnRestartPressed (así no hace falta otra referencia en la escena)
    Button FindRetryButton()
    {
        foreach (var button in GetComponentsInChildren<Button>(true))
            for (int i = 0; i < button.onClick.GetPersistentEventCount(); i++)
                if (button.onClick.GetPersistentMethodName(i) == nameof(OnRestartPressed))
                    return button;
        return null;
    }

    public void OnRestartPressed()
    {
        // si en este panel se ofreció saltar con video, no se encadena otro anuncio
        if (!skipOffered && AdPolicy.ShouldShowMidgame()) PortalSdk.ShowMidgame(Restart);
        else Restart();
    }

    void Restart()
    {
        gameObject.SetActive(false);
        LevelManager.Instance?.ReloadCurrentLevel();
    }

    public void OnMenuPressed()
    {
        LevelManager.Instance?.LoadMenu();
    }
}
