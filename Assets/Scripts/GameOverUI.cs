using UnityEngine;

public class GameOverUI : MonoBehaviour
{
    [SerializeField] private GameObject btnPausar;

    // sin consejo de texto al perder (quitado 2026-11-30, pedido del usuario: el juego enseña sin texto)
    void Awake() => gameObject.SetActive(false);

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
