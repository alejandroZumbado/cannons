using System.Collections.Generic;
using UnityEngine;

public class GameManager : MonoBehaviour
{
    private CannonCreator spawnCannon;
    private CannonManagement newCannon;
    public List<CannonManagement> cannons;
    public List<PirateManager> pirates;
    public AudioManager AudioManager;
    public Transform centerCannon;
    public PirateSpawnManager spawnPirate;
    public Matriz matriz;
    [SerializeField] private GameOverUI gameOverUI;
    [SerializeField] private WinUI winUI;
    private Level _level;
    private bool _gameEnded = false;
    public bool GameEnded => _gameEnded;
    public int round = 0;
    public bool canDrag = false;
    private ReceiptCannon[] slots;
    public IReadOnlyList<ReceiptCannon> Slots => slots; // solo lectura, lo usa TutorialHints
    void Start()
    {
        _level = LevelManager.Instance != null
            ? LevelManager.Instance.CurrentLevel
            : null;

        matriz = GetComponent<Matriz>();
        matriz.SetDimensions(4, 5);
        spawnCannon = GetComponent<CannonCreator>();
        spawnPirate = GetComponent<PirateSpawnManager>();
        spawnPirate.SetMatriz(matriz);
        slots = FindObjectsByType<ReceiptCannon>(FindObjectsSortMode.None);
        int position = LevelManager.Instance != null ? LevelManager.Instance.CurrentLevelPosition : 0;
        AtmosphereDirector.Apply(_level, position); // cielo/luz por capítulo (solo visual)
        ScenarioDirector.Apply(position);           // decor del lugar del viaje (solo visual)
        gameObject.AddComponent<TutorialHints>().Init(this, _level, position); // se apaga solo si no hay nada que enseñar
        gameObject.AddComponent<PauseHotkey>().Init(this); // Esc / atrás de Android = pausa
        nextRound();
        GameFlow1();
        PortalSdk.GameplayStart(); // portal: empieza el juego real (mide la carga hasta acá)
        if (_level != null && _level.isHard)
            AudioManager.PlayHardLvl();
        else
            AudioManager.PlayNormalLvl();
        AudioManager.PreloadLevelTracks(_level != null && _level.isHard); // la música se baja aparte: se adelantan las que vienen
    }

    public void nextRound()
    {
        if (_gameEnded) return;
        PirateAdvance();
        if (_level != null && _level.filas.Count > round)
            SpawnPiratesForRound(_level.filas[round]);
        round++;

        // musica final: solo la primera vez que se agotan las oleadas
        if (_level != null && round == _level.filas.Count)
            AudioManager.PlayFinalLvl(_level.isHard);

        // win: todas las oleadas terminaron y no quedan piratas vivos
        // cubre el caso donde el jugador mato todo antes de que round llegara a filas.Count
        if (_level != null && round >= _level.filas.Count && pirates.Count == 0)
            Win();
    }

    public void SpawnPiratesForRound(Level.Fila fila)
    {
        foreach (Level.Cuadro cuadro in fila.cuadros)
        {
            if (cuadro.tipo >= 1)
                NextPirate(cuadro);
        }
    }

    public void NextPirate(Level.Cuadro cuadro)
    {
        PirateManager newPirate = spawnPirate.SpawnPirate(cuadro);
        newPirate.SetManager(this);
        pirates.Add(newPirate);
    }
    public void RemovePirate(PirateManager pirate)
    {
        pirates.Remove(pirate);
        volleyKills++;
        if (volleyKills >= 2) ShowStreak(pirate.transform.position);
        if (pirates.Count == 0 && _level != null && round >= _level.filas.Count)
            Win();
    }

    public void Win()
    {
        if (_gameEnded) return;
        _gameEnded = true;
        canDrag = false;
        LevelManager.Instance?.LevelCompleted();
        AdPolicy.RegisterWin(_level);
        PortalSdk.GameplayStop();
        CheerMilestone();
        AudioManager.PlayWinLvl();
        CelebrateWin();
        Invoke(nameof(ShowWinDelayed), 1.5f);
    }

    const int LevelsPerChapter = 25; // mismo tamaño de capítulo que la atmósfera y los escenarios

    // CrazyGames pide usar "happytime" poco: solo al cerrar un capítulo o la campaña
    void CheerMilestone()
    {
        LevelManager levels = LevelManager.Instance;
        if (levels == null || levels.IsTestLevel) return;
        int position = levels.CurrentLevelPosition;
        if (position % LevelsPerChapter == 0 || !levels.HasNextLevel) PortalSdk.HappyTime();
    }

    void ShowWinDelayed() => winUI?.Show();

    public void GameOver()
    {
        if (_gameEnded) return;
        _gameEnded = true;
        canDrag = false;
        AdPolicy.RegisterLoss(_level);
        AudioManager.PlayLoseLvl();
        PortalSdk.GameplayStop();
        CombatJuice.Lose();
        Invoke(nameof(ShowGameOverDelayed), 1.5f);
    }

    void ShowGameOverDelayed() => gameOverUI?.Show();
    public void PirateAdvance()
    {
        foreach (PirateManager pirate in pirates)
        {
            pirate.Advance();
        }
    }
    public CannonCreator SpawnCannon() => spawnCannon;

    // ─── juice (2026-11-30): solo visual/sonoro, no cambia reglas ───

    int volleyKills; // piratas muertos en la andanada actual (desde el último GameFlow2)
    const float StreakFontSize = 96f;
    static readonly Color StreakColor = new Color(1f, 0.6f, 0.15f); // naranja fuego: distinto del dorado de fusión

    // "¡Doble!" / "¡Triple!" / "¡Andanada!" sobre el pirata que completó la racha
    void ShowStreak(Vector3 piratePosition)
    {
        string key = volleyKills == 2 ? "game.streak.2" : volleyKills == 3 ? "game.streak.3" : "game.streak.4";
        FloatingText.Spawn(piratePosition + Vector3.up * 2.5f, Loc.T(key), StreakColor, StreakFontSize);
        Sfx.Play(SfxId.Merge, 1f, 1f + 0.12f * (volleyKills - 1)); // tono sube con la racha
        CameraShake.Shake(0.08f + 0.03f * volleyKills, 0.3f);
    }

    // lluvia de monedas sobre la fila de cañones; más grande en los niveles pico
    void CelebrateWin()
    {
        if (slots == null || slots.Length == 0) return;
        Vector3 center = Vector3.zero;
        foreach (ReceiptCannon slot in slots) center += slot.transform.position;
        center /= slots.Length;
        float halfWidth = 0.5f;
        foreach (ReceiptCannon slot in slots)
            halfWidth = Mathf.Max(halfWidth, Vector3.Distance(center, slot.transform.position) + 0.5f);
        CombatJuice.Celebrate(this, center, halfWidth, _level != null && _level.isHard);
    }

    // busca el slot cuya area se superpone con el area del cañon soltado, o null si no hay ninguno
    public ReceiptCannon FindSlotAt(Bounds cannonBounds)
    {
        foreach (ReceiptCannon slot in slots)
            if (slot.GetBounds().Intersects(cannonBounds))
                return slot;
        return null;
    }

    public void GameFlow2()
    {
        canDrag = false; // bloquea drag al entrar en fase de acción
        volleyKills = 0; // racha nueva por cada andanada
        foreach (CannonManagement cannon in cannons)
        {
            cannon.Shoot();
        }
        Invoke(nameof(GameFlow1), 5f);
        Invoke(nameof(nextRound), 5f);
    }

    void GameFlow1()
    {
        if (_gameEnded) return;
        canDrag = true; // habilita drag en fase de agarre
        if (newCannon == null || cannons.Contains(newCannon))
        {
            newCannon = spawnCannon.SpawnCannon();
            newCannon.SetManager(this);
            newCannon.SetCenter(centerCannon);
            newCannon.CenterCannon();
            newCannon.ShowIcon();
        }
    }

    // cañón que el jugador tiene agarrado ahora (null = ninguno); lo usa TutorialHints para marcar dónde soltarlo
    public CannonManagement DraggedCannon { get; private set; }
    public void SetDragged(CannonManagement cannon) => DraggedCannon = cannon;

    // veces que el jugador movió un cañón ya colocado a otra casilla (lo usa TutorialHints)
    public int CannonMoves { get; private set; }
    public void RegisterCannonMove() => CannonMoves++;

    public void AddCannonInTable(CannonManagement cannon)
    {
        if (!cannons.Contains(cannon))
            cannons.Add(cannon);
    }

    public void RemoveCannonInTable(CannonManagement cannon)
    {
        cannons.Remove(cannon);
    }
}
