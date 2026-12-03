using System;
using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Un lugar del viaje (2026-12-02): decor extra alrededor de la grilla + grupos del decor base
/// (MapaNivel/Decoracion/&lt;grupo&gt;) que se ocultan. La grilla y la cámara nunca se mueven,
/// así la simulación de CannonsLevelGen sigue exacta.
/// </summary>
[Serializable]
public class ScenarioPreset
{
    public string name = "Playa";
    [Tooltip("Prefab armado en coordenadas de MUNDO de Game (se instancia en la raíz, sin padre). Vacío = solo el decor base.")]
    public GameObject decorPrefab;
    [Tooltip("Hijos de MapaNivel/Decoracion a ocultar (Extras, Barcos, Arboles).")]
    public List<string> hideGroups = new List<string>();
}

/// <summary>
/// Escenario por capítulo. Los capítulos son los mismos del día/noche (AtmosphereSet.levelsPerChapter).
/// Vive en Resources/ScenarioSet.asset (Dev > Setup Scenarios). Todo prefab referenciado acá va
/// en cada build: medir el peso WebGL al sumar escenarios (límite CrazyGames 50 MB).
/// </summary>
[CreateAssetMenu(fileName = "ScenarioSet", menuName = "Cannons/Scenario Set")]
public class ScenarioSet : ScriptableObject
{
    const string ResourcePath = "ScenarioSet";

    [Tooltip("Se instancia en TODOS los capítulos: el mar hasta el horizonte (sin él, detrás de la isla se ve el vacío del cielo).")]
    public GameObject commonDecor;

    public List<ScenarioPreset> scenarios = new List<ScenarioPreset>();

    [Tooltip("Índice de escenario por capítulo (0-based). Si la campaña tiene más capítulos que entradas, se repite la lista.")]
    public List<int> chapterScenario = new List<int>();

    /// <summary>Escenario del capítulo, o null si no hay datos o el índice es inválido (con aviso).</summary>
    public ScenarioPreset PresetForChapter(int chapter)
    {
        if (scenarios.Count == 0 || chapterScenario.Count == 0) return null;
        int index = chapterScenario[chapter % chapterScenario.Count];
        if (index < 0 || index >= scenarios.Count)
        {
            Debug.LogWarning($"[ScenarioSet] Capítulo {chapter + 1} apunta al escenario {index}, que no existe: queda el decor base.");
            return null;
        }
        return scenarios[index];
    }

    static ScenarioSet current;
    static bool searched;

    /// <summary>El asset de Resources, o null (con aviso una sola vez) si falta.</summary>
    public static ScenarioSet Current
    {
        get
        {
            if (!searched)
            {
                searched = true;
                current = Resources.Load<ScenarioSet>(ResourcePath);
                if (current == null)
                    Debug.LogWarning("[ScenarioSet] Falta Resources/ScenarioSet.asset (Dev > Setup Scenarios): queda el decor base.");
            }
            return current;
        }
    }
}
