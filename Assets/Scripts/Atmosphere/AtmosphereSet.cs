using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Ambientes de la campaña por capítulos (decisión 2026-12-02): cada tramo de
/// <see cref="levelsPerChapter"/> posiciones tiene un momento del día, en ciclo, así
/// avanzar se nota sin texto. Vive en Resources/AtmosphereSet.asset (Dev > Setup Atmospheres),
/// igual que JuiceAssets: sin objetos en las escenas.
/// </summary>
[CreateAssetMenu(fileName = "AtmosphereSet", menuName = "Cannons/Atmosphere Set")]
public class AtmosphereSet : ScriptableObject
{
    const string ResourcePath = "AtmosphereSet";

    [Tooltip("Material Skybox/Procedural base. Referenciarlo desde acá es lo que mete el shader en el build (Shader.Find solo no alcanza).")]
    public Material skyMaterial;

    [Tooltip("Partículas de lluvia, en coordenadas de mundo de Game.")]
    public GameObject rainPrefab;

    [Tooltip("Posiciones por capítulo. 25 = 20 capítulos en la campaña de 500.")]
    [Min(1)] public int levelsPerChapter = 25;

    [Tooltip("Un ambiente por capítulo, en orden; al terminar la lista vuelve a empezar.")]
    public List<AtmospherePreset> chapters = new List<AtmospherePreset>();

    [Tooltip("Los picos de cada arco (Level.isHard, mismos que ponen la música de jefe) usan este ambiente en vez del del capítulo.")]
    public bool usePeakPreset = true;
    public AtmospherePreset peakPreset = new AtmospherePreset();

    /// <summary>Capítulo 0-based de una posición 1-based; posición 0 (niveles de prueba / sin LevelManager) = capítulo 0.</summary>
    public int ChapterOf(int position) => position <= 0 ? 0 : (position - 1) / levelsPerChapter;

    /// <summary>Ambiente para esa posición, o null si la lista está vacía.</summary>
    public AtmospherePreset PresetFor(int position, bool isPeak)
    {
        if (isPeak && usePeakPreset && peakPreset != null) return peakPreset;
        if (chapters == null || chapters.Count == 0) return null;
        return chapters[ChapterOf(position) % chapters.Count];
    }

    static AtmosphereSet current;
    static bool searched;

    /// <summary>El asset de Resources, o null (con aviso una sola vez) si falta.</summary>
    public static AtmosphereSet Current
    {
        get
        {
            if (!searched)
            {
                searched = true;
                current = Resources.Load<AtmosphereSet>(ResourcePath);
                if (current == null)
                    Debug.LogWarning("[AtmosphereSet] Falta Resources/AtmosphereSet.asset (Dev > Setup Atmospheres): la escena queda con su cielo de siempre.");
            }
            return current;
        }
    }
}
