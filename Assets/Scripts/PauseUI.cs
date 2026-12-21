using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

public class PauseUI : MonoBehaviour
{
    [SerializeField] private GameManager gameManager;
    [SerializeField] private GameObject optionsPanel;

    // estado de drag al pausar: se restaura tal cual al reanudar. Si se forzara
    // true, pausar durante la fase de disparo (canDrag=false 5s) y reanudar
    // dejaría arrastrar en pleno disparo y el turno se ejecutaría dos veces.
    private bool _dragBeforePause;

    // false hasta terminar Awake: el panel arranca activo en la escena y eso no es una pausa
    private bool _ready;
    private PauseMenuLayout _layout;
    // medallón del nivel y botón de pausa: tapaban el menú (pedido 2026-12-21); vuelven al continuar
    private readonly List<GameObject> _hud = new List<GameObject>();
    private readonly List<GameObject> _hiddenHud = new List<GameObject>();

    void Awake()
    {
        HapticsToggle.Install(optionsPanel); // antes de desactivar: el panel ya existe en la escena
        _layout = PauseMenuLayout.Install(gameObject, optionsPanel);
        FindHud();
        gameObject.SetActive(false);
        _ready = true;
    }

    // La pausa empieza al activarse el panel, venga de donde venga: el botón de la escena llama a
    // SetActive(true) y no a Toggle(). Hasta 2026-12-21 eso no frenaba el juego y, al continuar,
    // canDrag quedaba en false: no se podía arrastrar más.
    void OnEnable()
    {
        if (_ready) BeginPause();
    }

    void FindHud()
    {
        var level = FindFirstObjectByType<LvlDisplay>(FindObjectsInactive.Include);
        if (level != null) _hud.Add(level.gameObject);
        // el botón de pausa es el que activa este panel
        foreach (var button in FindObjectsByType<Button>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            if (button.onClick.GetPersistentEventCount() > 0 && button.onClick.GetPersistentTarget(0) == gameObject)
                _hud.Add(button.gameObject);
        if (_hud.Count < 2) Debug.LogWarning("[PauseUI] Falta el medallón del nivel o el botón de pausa: no se ocultarán al pausar.");
    }

    // solo se vuelve a mostrar lo que esta pausa ocultó (WinUI también apaga el botón de pausa)
    void HideHud()
    {
        _hiddenHud.Clear();
        foreach (var item in _hud)
        {
            if (!item.activeSelf) continue;
            item.SetActive(false);
            _hiddenHud.Add(item);
        }
    }

    void RestoreHud()
    {
        foreach (var item in _hiddenHud) item.SetActive(true);
        _hiddenHud.Clear();
    }

    public void Toggle()
    {
        if (gameObject.activeSelf) Hide();
        else Show();
    }

    // Esc / atrás: primero cierra Opciones si está abierto, si no alterna la pausa
    public void HandleBack()
    {
        if (gameObject.activeSelf && optionsPanel != null && optionsPanel.activeSelf)
            ShowOptions(false);
        else
            Toggle();
    }

    void Show() => gameObject.SetActive(true); // OnEnable hace la pausa

    void BeginPause()
    {
        HideHud();
        Time.timeScale = 0f;
        PortalSdk.GameplayStop(); // portal: pausa = corte de juego
        if (gameManager != null)
        {
            _dragBeforePause = gameManager.canDrag;
            gameManager.canDrag = false;
        }
    }

    void Hide()
    {
        ShowOptions(false); // la próxima pausa empieza en las cuatro opciones
        gameObject.SetActive(false);
        RestoreHud();
        Time.timeScale = 1f;
        if (gameManager != null && !gameManager.GameEnded)
        {
            gameManager.canDrag = _dragBeforePause;
            PortalSdk.GameplayStart(); // portal: retoma el juego
        }
    }

    public void OnResumePressed() => Hide();

    public void OnRetryPressed()
    {
        Hide();
        LevelManager.Instance?.ReloadCurrentLevel();
    }

    public void OnMenuPressed()
    {
        Time.timeScale = 1f;
        LevelManager.Instance?.LoadMenu();
    }

    public void OnOptionsPressed()
    {
        if (optionsPanel != null) ShowOptions(!optionsPanel.activeSelf);
    }

    void ShowOptions(bool visible)
    {
        if (optionsPanel == null) return;
        optionsPanel.SetActive(visible);
        _layout.ShowButtons(!visible);
    }
}
