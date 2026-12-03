using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Crea Assets/Resources/AtmosphereSet.asset + el material Skybox/Procedural base (2026-12-02).
/// Idempotente: si el asset ya tiene capítulos no los pisa (los ajustes a mano en el inspector se conservan).
/// Headless: -executeMethod AtmosphereSetup.RunHeadless
/// Previews: -executeMethod AtmosphereSetup.RenderPreviewsHeadless -> Logs/atmosphere/*.png
/// (sin -nographics: necesita GPU para renderizar la cámara).
/// </summary>
public static class AtmosphereSetup
{
    const string AssetPath = "Assets/Resources/AtmosphereSet.asset";
    const string MaterialPath = "Assets/Resources/Atmosphere/SkyProcedural.mat";
    const string GameScenePath = "Assets/Scenes/Game.unity";
    const string PreviewDir = "Logs/atmosphere";

    [MenuItem("Dev/Setup Atmospheres")]
    static void RunFromMenu()
    {
        if (Run()) Selection.activeObject = AssetDatabase.LoadAssetAtPath<AtmosphereSet>(AssetPath);
    }

    public static void RunHeadless() => EditorApplication.Exit(Run() ? 0 : 1);

    [MenuItem("Dev/Render Atmosphere Previews")]
    static void PreviewsFromMenu()
    {
        // Abre Game en modo Single: dar la opción de guardar lo abierto antes de cerrarlo.
        if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) RenderPreviews();
    }

    public static void RenderPreviewsHeadless() => EditorApplication.Exit(RenderPreviews() ? 0 : 1);

    static bool Run()
    {
        var mat = EnsureMaterial();
        if (mat == null) return false;

        var set = AssetDatabase.LoadAssetAtPath<AtmosphereSet>(AssetPath);
        if (set == null)
        {
            set = ScriptableObject.CreateInstance<AtmosphereSet>();
            AssetDatabase.CreateAsset(set, AssetPath);
        }
        if (set.skyMaterial == null) set.skyMaterial = mat;
        if (set.rainPrefab == null) set.rainPrefab = EnsureRain();
        if (set.chapters == null || set.chapters.Count == 0)
        {
            set.chapters = DefaultChapters();
            set.peakPreset = PeakPreset();
        }

        EditorUtility.SetDirty(set);
        AssetDatabase.SaveAssets();
        Debug.Log($"[AtmosphereSetup] {AssetPath}: {set.chapters.Count} capítulos de {set.levelsPerChapter} niveles, pico={set.usePeakPreset}");
        return true;
    }

    // Lluvia barata: un solo sistema de rayitas estiradas sobre la isla, sin colisiones ni luces.
    static GameObject EnsureRain()
    {
        const string path = "Assets/Resources/Atmosphere/Rain.prefab", matPath = "Assets/Resources/Atmosphere/Rain.mat";
        var existing = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (existing != null) return existing;

        var mat = new Material(Shader.Find("Legacy Shaders/Particles/Alpha Blended"));
        AssetDatabase.CreateAsset(mat, matPath);

        var go = new GameObject("Rain");
        go.transform.SetPositionAndRotation(new Vector3(0f, 8f, 1f), Quaternion.Euler(84f, 20f, 0f)); // casi vertical: un poco de viento
        var ps = go.AddComponent<ParticleSystem>();
        var main = ps.main;
        main.startSpeed = 13f;
        main.startLifetime = 0.65f;
        main.startSize = new ParticleSystem.MinMaxCurve(0.01f, 0.018f);
        main.startColor = new Color(0.75f, 0.84f, 0.95f, 0.4f);
        main.maxParticles = 800;
        main.prewarm = true;
        var emission = ps.emission;
        emission.rateOverTime = 1100f;
        var shape = ps.shape;
        shape.shapeType = ParticleSystemShapeType.Box;
        shape.scale = new Vector3(14f, 13f, 0.1f); // el eje z local apunta hacia abajo
        var r = go.GetComponent<ParticleSystemRenderer>();
        r.sharedMaterial = mat;
        r.renderMode = ParticleSystemRenderMode.Stretch;
        r.velocityScale = 0.03f;
        r.lengthScale = 1f;
        r.shadowCastingMode = ShadowCastingMode.Off;
        r.receiveShadows = false;
        var prefab = PrefabUtility.SaveAsPrefabAsset(go, path);
        Object.DestroyImmediate(go);
        return prefab;
    }

    static Material EnsureMaterial()
    {
        var mat = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
        if (mat != null) return mat;

        var shader = Shader.Find("Skybox/Procedural");
        if (shader == null)
        {
            Debug.LogError("[AtmosphereSetup] No existe el shader Skybox/Procedural (¿cambió el render pipeline?).");
            return null;
        }
        Directory.CreateDirectory(Path.GetDirectoryName(MaterialPath));
        mat = new Material(shader) { name = "SkyProcedural" };
        // Disco simple: los capítulos solo cambian _SunSize, nunca el keyword (otra variante podría quedar fuera del build).
        mat.SetFloat("_SunDisk", 1f);
        mat.EnableKeyword("_SUNDISK_SIMPLE");
        AssetDatabase.CreateAsset(mat, MaterialPath);
        return mat;
    }

    // Orden del ciclo: amanecer -> día -> tarde -> atardecer -> noche -> tormenta (6 capítulos de 25 = 150 niveles por vuelta).
    static List<AtmospherePreset> DefaultChapters() => new List<AtmospherePreset>
    {
        new AtmospherePreset
        {
            // Frío y rosado (no naranja): con naranja se confundía con Atardecer y el pico en las previews.
            // Sol a 40°: más bajo, la sombra del barco grande tapaba toda la cuadrícula (niveles 1-25).
            name = "Amanecer",
            skyTint = new Color(0.55f, 0.52f, 0.62f), groundColor = new Color(0.4f, 0.38f, 0.42f),
            exposure = 1.2f, atmosphereThickness = 1.3f, sunSize = 0.05f,
            sunColor = new Color(1f, 0.84f, 0.8f), sunIntensity = 1.15f, sunEuler = new Vector3(40f, -60f, 0f),
            ambientSky = new Color(0.56f, 0.56f, 0.68f), ambientEquator = new Color(0.52f, 0.48f, 0.55f), ambientGround = new Color(0.26f, 0.25f, 0.3f),
            fogColor = new Color(0.96f, 0.8f, 0.74f), fogDensity = 0.004f,
        },
        new AtmospherePreset
        {
            name = "Mediodía",
            skyTint = new Color(0.5f, 0.5f, 0.5f), groundColor = new Color(0.37f, 0.35f, 0.34f),
            exposure = 1.3f, atmosphereThickness = 1f, sunSize = 0.04f,
            sunColor = new Color(1f, 0.957f, 0.839f), sunIntensity = 1.1f, sunEuler = new Vector3(50f, -30f, 0f),
            ambientSky = new Color(0.6f, 0.66f, 0.78f), ambientEquator = new Color(0.52f, 0.52f, 0.5f), ambientGround = new Color(0.3f, 0.28f, 0.25f),
            fogColor = new Color(0.78f, 0.89f, 0.97f), fogDensity = 0.004f,
        },
        new AtmospherePreset
        {
            name = "Tarde dorada",
            skyTint = new Color(0.56f, 0.5f, 0.42f), groundColor = new Color(0.4f, 0.36f, 0.32f),
            exposure = 1.2f, atmosphereThickness = 1.25f, sunSize = 0.045f,
            sunColor = new Color(1f, 0.86f, 0.62f), sunIntensity = 1.05f, sunEuler = new Vector3(33f, -20f, 0f),
            ambientSky = new Color(0.6f, 0.6f, 0.65f), ambientEquator = new Color(0.56f, 0.5f, 0.42f), ambientGround = new Color(0.3f, 0.26f, 0.22f),
            fogColor = new Color(0.98f, 0.85f, 0.66f), fogDensity = 0.004f,
        },
        new AtmospherePreset
        {
            name = "Atardecer",
            // Tinte casi neutro: uno rojo fuerte vuelve verde oscuro la parte alta del cielo procedural; el naranja sale del espesor + sol bajo.
            skyTint = new Color(0.56f, 0.46f, 0.48f), groundColor = new Color(0.36f, 0.26f, 0.26f),
            exposure = 0.8f, atmosphereThickness = 2.4f, sunSize = 0.06f,
            sunColor = new Color(1f, 0.56f, 0.32f), sunIntensity = 1.25f, sunEuler = new Vector3(24f, 205f, 0f),
            ambientSky = new Color(0.62f, 0.5f, 0.6f), ambientEquator = new Color(0.6f, 0.44f, 0.42f), ambientGround = new Color(0.22f, 0.16f, 0.16f),
            fogColor = new Color(0.8f, 0.5f, 0.4f), fogDensity = 0.014f,
        },
        new AtmospherePreset
        {
            // Sol arriba con disco chico y azulado = luna: así la escena sigue iluminada y jugable.
            name = "Noche de luna",
            skyTint = new Color(0.16f, 0.22f, 0.4f), groundColor = new Color(0.05f, 0.06f, 0.1f),
            exposure = 0.3f, atmosphereThickness = 0.6f, sunSize = 0.025f,
            sunColor = new Color(0.6f, 0.66f, 0.78f), sunIntensity = 0.9f, sunEuler = new Vector3(40f, -120f, 0f),
            ambientSky = new Color(0.34f, 0.38f, 0.5f), ambientEquator = new Color(0.25f, 0.29f, 0.43f), ambientGround = new Color(0.1f, 0.11f, 0.16f),
            fogColor = new Color(0.1f, 0.13f, 0.22f), fogDensity = 0.006f,
        },
        new AtmospherePreset
        {
            name = "Tormenta",
            skyTint = new Color(0.32f, 0.35f, 0.38f), groundColor = new Color(0.2f, 0.21f, 0.22f),
            exposure = 0.9f, atmosphereThickness = 0.7f, sunSize = 0f,
            sunColor = new Color(0.72f, 0.77f, 0.82f), sunIntensity = 0.6f, sunEuler = new Vector3(60f, 0f, 0f),
            ambientSky = new Color(0.46f, 0.5f, 0.55f), ambientEquator = new Color(0.34f, 0.36f, 0.38f), ambientGround = new Color(0.16f, 0.17f, 0.18f),
            fogColor = new Color(0.4f, 0.45f, 0.5f), fogDensity = 0.022f,
            rain = true,
        },
    };

    // Picos de arco: cielo de batalla rojizo, combina con la música de jefe.
    static AtmospherePreset PeakPreset() => new AtmospherePreset
    {
        name = "Batalla (pico)",
        // Más oscuro y rojo que Atardecer para que el pico se distinga del capítulo.
        skyTint = new Color(0.52f, 0.38f, 0.4f), groundColor = new Color(0.16f, 0.08f, 0.08f),
        exposure = 0.55f, atmosphereThickness = 2.8f, sunSize = 0.08f,
        sunColor = new Color(1f, 0.46f, 0.36f), sunIntensity = 1.1f, sunEuler = new Vector3(28f, 205f, 0f),
        ambientSky = new Color(0.36f, 0.22f, 0.26f), ambientEquator = new Color(0.36f, 0.2f, 0.2f), ambientGround = new Color(0.14f, 0.07f, 0.08f),
        fogColor = new Color(0.4f, 0.13f, 0.1f), fogDensity = 0.016f,
    };

    /// <summary>Abre Game, aplica cada ambiente y guarda una captura de la cámara principal por cada uno.</summary>
    static bool RenderPreviews()
    {
        if (!Run()) return false;
        var set = AssetDatabase.LoadAssetAtPath<AtmosphereSet>(AssetPath);
        EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single);
        var cam = Camera.main;
        if (cam == null)
        {
            Debug.LogError("[AtmosphereSetup] Game no tiene Main Camera: no hay previews.");
            return false;
        }
        Directory.CreateDirectory(PreviewDir);
        ScenarioDirector.Apply(1); // el mar hasta el horizonte es parte de lo que se ve

        // Capítulo i -> primera posición de ese capítulo; el pico se fuerza con un Level temporal isHard.
        for (int i = 0; i < set.chapters.Count; i++)
        {
            AtmosphereDirector.Apply(null, i * set.levelsPerChapter + 1);
            Capture(cam, $"{PreviewDir}/{i + 1}_{Safe(set.chapters[i].name)}.png");
        }
        var peak = ScriptableObject.CreateInstance<Level>();
        peak.isHard = true;
        AtmosphereDirector.Apply(peak, 1);
        Capture(cam, $"{PreviewDir}/pico_{Safe(set.peakPreset.name)}.png");
        Object.DestroyImmediate(peak);
        // Reabrir sin guardar: Apply tocó sol/niebla/cielo de la escena y eso no debe quedar en Game.unity.
        EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single);

        Debug.Log($"[AtmosphereSetup] Previews en {Path.GetFullPath(PreviewDir)}");
        return true;
    }

    /// <summary>Renderiza la cámara a un PNG 1280x720 (también lo usa ScenarioSetup).</summary>
    internal static void Capture(Camera cam, string path)
    {
        // fuera de Play las partículas no avanzan solas
        foreach (var ps in Object.FindObjectsByType<ParticleSystem>(FindObjectsSortMode.None)) ps.Simulate(1f, true, true);
        const int w = 1280, h = 720;
        var rt = new RenderTexture(w, h, 24) { antiAliasing = 4 };
        var prev = cam.targetTexture;
        cam.targetTexture = rt;
        cam.Render();
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        File.WriteAllBytes(path, tex.EncodeToPNG());
        cam.targetTexture = prev;
        RenderTexture.active = null;
        Object.DestroyImmediate(tex);
        Object.DestroyImmediate(rt);
    }

    static string Safe(string s) => s.Replace(' ', '_').Replace('(', '_').Replace(')', '_');
}
