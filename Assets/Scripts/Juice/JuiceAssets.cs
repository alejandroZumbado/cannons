using UnityEngine;

/// <summary>
/// Prefabs y tamaños del "juice" de combate (2026-11-30). Vive en
/// Resources/JuiceAssets.asset (lo crea Dev > Setup Juice Assets) para que
/// CombatJuice lo encuentre sin objetos en las escenas, igual que UiTheme.
/// Todo lo referenciado desde Resources va en cada build: solo efectos chicos.
/// </summary>
[CreateAssetMenu(fileName = "JuiceAssets", menuName = "Cannons/Juice Assets")]
public class JuiceAssets : ScriptableObject
{
    const string ResourcePath = "JuiceAssets";

    [Tooltip("Impacto de bala que no mata (Hovl 'Stones hit': astillas, se lee como madera/piedra, no magia).")]
    public GameObject hitEffect;
    public float hitScale = 0.6f;

    [Tooltip("Muerte de pirata (Hovl 'Explosion': fogonazo + humo de cañón).")]
    public GameObject deathEffect;
    public float deathScale = 1f;

    [Tooltip("Moneda de la lluvia al ganar: la misma PirateCoin que disparan los cañones.")]
    public GameObject coinPrefab;
    public float coinScale = 1f; // relativo a la escala propia del prefab

    [Tooltip("Esfera del tutorial (Hovl 'Magic shield yellow'): marca qué agarrar y dónde soltar. Sin texto (pedido 2026-11-30).")]
    public GameObject tutorialHighlight;
    // Prefab Hovl mide ~2.8 u de diámetro (escudo de personaje); 1.2 tapaba 2-3 casillas (feedback 2026-11-30). 0.45 ≈ una casilla; 0.405 = -10% (feedback 2026-12-01).
    public float highlightScale = 0.405f;
    [Tooltip("Altura sobre el punto marcado (cañón o casilla) para que la esfera lo envuelva.")]
    // 0.4 quedaba muy alta (feedback 2026-12-01): bajada a 0.2.
    public float highlightHeight = 0.2f;

    static JuiceAssets current;
    static bool searched;

    /// <summary>El asset de Resources, o null (con aviso una sola vez) si falta.</summary>
    public static JuiceAssets Current
    {
        get
        {
            if (!searched)
            {
                searched = true;
                current = Resources.Load<JuiceAssets>(ResourcePath);
                if (current == null)
                    Debug.LogWarning("[JuiceAssets] Falta Resources/JuiceAssets.asset (Dev > Setup Juice Assets): sin partículas ni lluvia de monedas.");
            }
            return current;
        }
    }
}
