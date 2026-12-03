using System;
using UnityEngine;

/// <summary>
/// Un "momento del día" de la escena Game: cielo procedural + sol + luz ambiente + niebla.
/// Solo visual: no toca reglas ni tiempos, así la simulación de CannonsLevelGen sigue exacta.
/// </summary>
[Serializable]
public class AtmospherePreset
{
    [Tooltip("Nombre para el inspector y los logs (no se muestra al jugador: regla sin texto).")]
    public string name = "Día";

    [Header("Cielo (Skybox/Procedural)")]
    public Color skyTint = new Color(0.5f, 0.5f, 0.5f);
    public Color groundColor = new Color(0.37f, 0.35f, 0.34f);
    [Range(0f, 8f)] public float exposure = 1.3f;
    [Range(0f, 5f)] public float atmosphereThickness = 1f;
    [Tooltip("Tamaño del disco del sol; de noche uno chico y azulado se lee como luna.")]
    [Range(0f, 1f)] public float sunSize = 0.04f;

    [Header("Sol (luz direccional de la escena)")]
    public Color sunColor = new Color(1f, 0.957f, 0.839f);
    [Range(0f, 2f)] public float sunIntensity = 1f;
    [Tooltip("Rotación del sol (x = altura sobre el horizonte, y = rumbo). Mueve también el disco del cielo.")]
    public Vector3 sunEuler = new Vector3(50f, -30f, 0f);

    [Header("Luz ambiente (Trilight: no depende de recalcular GI)")]
    public Color ambientSky = new Color(0.6f, 0.65f, 0.75f);
    public Color ambientEquator = new Color(0.5f, 0.5f, 0.5f);
    public Color ambientGround = new Color(0.3f, 0.28f, 0.25f);

    [Header("Niebla (0 = sin niebla)")]
    public Color fogColor = new Color(0.7f, 0.75f, 0.8f);
    [Range(0f, 0.1f)] public float fogDensity = 0f;

    [Tooltip("Lluvia sobre la isla (AtmosphereSet.rainPrefab).")]
    public bool rain;
}
