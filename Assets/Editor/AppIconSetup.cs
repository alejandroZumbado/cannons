using UnityEditor;
using UnityEditor.Android;
using UnityEditor.Build;
using UnityEngine;

/// <summary>
/// Iconos de Android (2026-12-23, OK de Alejandro): adaptable (fondo + frente), redondo y legacy, todos
/// sacados de Assets/UI/iconApp.png. Desde 12-23 (tarde) las capas fg/bg y el redondo son los de la ficha
/// Play (_fichas_play/CAN: escena a 81dp, más grande que make_adaptive.py); el monocromo lo añade
/// AndroidMonochromeIcon al generar Gradle. Sin el adaptable,
/// Android 8+ mostraba el icono achicado dentro de un círculo blanco. El icono por defecto (PC/WebGL)
/// sigue siendo iconApp.png y no se toca. Idempotente. Basado en TSD (AppIconSetup).
/// Headless: -executeMethod AppIconSetup.ApplyHeadless
/// </summary>
public static class AppIconSetup
{
    const string Legacy = "Assets/UI/iconApp.png";
    const string Dir = "Assets/UI/AdaptiveIcon/";
    const string Round = Dir + "icon_round.png";
    const string AdaptiveBg = Dir + "icon_bg.png";
    const string AdaptiveFg = Dir + "icon_fg.png";

    [MenuItem("Dev/Apply Android Icons")]
    public static void Apply()
    {
        var legacy = Load(Legacy);
        var round = Load(Round);
        var bg = Load(AdaptiveBg);
        var fg = Load(AdaptiveFg);

        // Legacy/Round están marcados obsoletos en Unity 6.3, pero minSdk es 25 y Android < 8 (API 26)
        // no usa el adaptable: se siguen llenando. Quitar si minSdk sube a 26+.
#pragma warning disable CS0618
        SetAll(AndroidPlatformIconKind.Legacy, legacy);
        SetAll(AndroidPlatformIconKind.Round, round);
#pragma warning restore CS0618
        SetAll(AndroidPlatformIconKind.Adaptive, bg, fg); // orden de capas en Unity: fondo, frente

        AssetDatabase.SaveAssets();
        Debug.Log("[AppIconSetup] Iconos Android aplicados (legacy, round, adaptive).");
    }

    /// <summary>Para -batchmode: sale con código 1 si algo falla (no falla en silencio).</summary>
    public static void ApplyHeadless()
    {
        try
        {
            Apply();
        }
        catch (System.Exception e)
        {
            Debug.LogError("[AppIconSetup] " + e);
            EditorApplication.Exit(1);
        }
    }

    // Unity pide una textura por densidad (mdpi…xxxhdpi); se usa la misma y Unity la escala.
    static void SetAll(PlatformIconKind kind, params Texture2D[] layers)
    {
        var icons = PlayerSettings.GetPlatformIcons(NamedBuildTarget.Android, kind);
        foreach (var icon in icons)
            icon.SetTextures(layers);
        PlayerSettings.SetPlatformIcons(NamedBuildTarget.Android, kind, icons);
    }

    static Texture2D Load(string path)
    {
        AssetDatabase.ImportAsset(path);
        var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        if (tex == null)
            throw new System.IO.FileNotFoundException("Falta la textura del icono", path);
        return tex;
    }
}
