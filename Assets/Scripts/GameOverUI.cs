using UnityEngine;

public class GameOverUI : MonoBehaviour
{
    [SerializeField] private GameObject btnPausar;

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
    }

    public void OnRestartPressed()
    {
        gameObject.SetActive(false);
        LevelManager.Instance?.ReloadCurrentLevel();
    }

    public void OnMenuPressed()
    {
        LevelManager.Instance?.LoadMenu();
    }
}
