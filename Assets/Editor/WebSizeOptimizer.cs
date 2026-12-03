using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

// Dev → Optimize Web Size — baja el peso de descarga del build (2026-09-30).
// Por qué: el WebGL pesaba ~53 MB comprimido; CrazyGames pide <= 50 MB
// (<= 20 MB para su home móvil) y Poki apunta a ~8 MB. Cada MB extra pierde
// jugadores antes de que carguen.
// Qué hace (idempotente, se puede correr varias veces):
//   1. Texturas que usan las escenas del build → crunch (WebGL + Android),
//      tope 2048. Crunch baja mucho la descarga con poca pérdida visual.
//   2. Mallas del build → compresión Medium (Pirate.FBX sola pesaba 11 MB).
//   3. Splash "Made with Unity" apagado (Unity 6 Personal lo permite).
// Headless (sin build): -executeMethod WebSizeOptimizer.RunHeadless
public static class WebSizeOptimizer
{
    const int MaxTextureSize = 2048;
    const int CrunchQuality = 50; // 0-100; 50 = default de Unity, buen equilibrio peso/calidad
    // Piratas y monedas se ven de ~120 px: más textura que esta solo suma descarga (2026-12-02).
    const int SmallOnScreenSize = 512;
    static readonly string[] SmallOnScreenFolders = { "Assets/Pirate/", "Assets/DavePixel/" };
    static readonly string[] Platforms = { "WebGL", "Android" };

    [MenuItem("Dev/Optimize Web Size")]
    static void Run()
    {
        var deps = BuildDependencies();
        int textures = OptimizeTextures(deps);
        int meshes = OptimizeModels(deps);
        DisableSplash();
        AssetDatabase.SaveAssets();
        Debug.Log($"[WebSizeOptimizer] {textures} textura(s) y {meshes} modelo(s) cambiados; splash apagado. " +
                  "Revisar en Play Mode que nada se vea mal (fondos, piratas).");
    }

    // entrada para -batchmode; sale con 1 si algo tira excepción (no queda a medias en silencio)
    public static void RunHeadless()
    {
        try { Run(); EditorApplication.Exit(0); }
        catch (System.Exception e) { Debug.LogError($"[WebSizeOptimizer] Falló: {e}"); EditorApplication.Exit(1); }
    }

    // todos los assets que terminan en el build: dependencias recursivas de las escenas habilitadas
    static string[] BuildDependencies()
    {
        var scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray();
        if (scenes.Length == 0)
            throw new System.InvalidOperationException("No hay escenas habilitadas en Build Settings.");
        // Resources también viaja siempre (escenarios, ambiente, tema): sin esto sus modelos quedaban sin comprimir.
        var resources = AssetDatabase.FindAssets("", new[] { "Assets/Resources" }).Select(AssetDatabase.GUIDToAssetPath);
        return AssetDatabase.GetDependencies(scenes.Concat(resources).ToArray(), true);
    }

    // crunch en WebGL/Android para cada textura usada; devuelve cuántas cambiaron
    static int OptimizeTextures(IEnumerable<string> deps)
    {
        int changed = 0;
        foreach (var path in deps)
        {
            if (!(AssetImporter.GetAtPath(path) is TextureImporter importer)) continue;
            if (!path.StartsWith("Assets/")) continue; // texturas de paquetes son de solo lectura

            bool dirty = false;
            bool palette = IsPalette(path);
            foreach (var platform in Platforms)
                dirty |= palette ? ClearOverride(importer, platform) : ApplyCrunch(importer, platform, MaxSizeFor(path));

            if (dirty) { importer.SaveAndReimport(); changed++; }
        }
        return changed;
    }

    // Paletas de color (p. ej. 8x8 de CatBorg): la compresión mezcla celdas vecinas y cambia los colores; sin comprimir pesan ~nada.
    static bool IsPalette(string path)
    {
        var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        return tex != null && tex.width <= 32 && tex.height <= 32;
    }

    static bool ClearOverride(TextureImporter importer, string platform)
    {
        var s = importer.GetPlatformTextureSettings(platform);
        if (!s.overridden) return false;
        importer.ClearPlatformTextureSettings(platform);
        return true;
    }

    static int MaxSizeFor(string path) => SmallOnScreenFolders.Any(path.StartsWith) ? SmallOnScreenSize : MaxTextureSize;

    // devuelve true solo si hubo que cambiar algo (para no reimportar de más)
    static bool ApplyCrunch(TextureImporter importer, string platform, int maxSize)
    {
        var s = importer.GetPlatformTextureSettings(platform);
        int size = Mathf.Min(s.overridden ? s.maxTextureSize : importer.maxTextureSize, maxSize);
        bool already = s.overridden && s.crunchedCompression && s.compressionQuality == CrunchQuality
                       && s.maxTextureSize == size && s.format == TextureImporterFormat.Automatic;
        if (already) return false;

        s.overridden = true;
        s.maxTextureSize = size;
        s.format = TextureImporterFormat.Automatic; // Unity elige DXT/ETC según plataforma
        s.textureCompression = TextureImporterCompression.Compressed;
        s.crunchedCompression = true;
        s.compressionQuality = CrunchQuality;
        importer.SetPlatformTextureSettings(s);
        return true;
    }

    // compresión de malla Medium en modelos del build; devuelve cuántos cambiaron
    static int OptimizeModels(IEnumerable<string> deps)
    {
        int changed = 0;
        foreach (var path in deps)
        {
            if (!(AssetImporter.GetAtPath(path) is ModelImporter importer)) continue;
            if (!path.StartsWith("Assets/")) continue;
            // no bajar si alguien ya puso High a mano. Read/Write NO se toca:
            // partículas con forma de malla (Hovl) lo necesitan.
            if (importer.meshCompression >= ModelImporterMeshCompression.Medium) continue;

            importer.meshCompression = ModelImporterMeshCompression.Medium;
            importer.SaveAndReimport();
            changed++;
        }
        return changed;
    }

    static void DisableSplash()
    {
        PlayerSettings.SplashScreen.show = false;
        PlayerSettings.SplashScreen.showUnityLogo = false;
    }
}
