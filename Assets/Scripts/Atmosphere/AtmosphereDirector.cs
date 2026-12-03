using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Aplica el ambiente (cielo, sol, ambiente, niebla) del nivel al iniciar Game.
/// Solo visual. Si falta el AtmosphereSet o su material, deja la escena como está.
/// </summary>
public static class AtmosphereDirector
{
    static Material skyInstance; // copia en runtime: nunca modificar el .mat del proyecto

    /// <summary>Aplica el ambiente para la posición dada (1-based; 0 = nivel de prueba).</summary>
    public static void Apply(Level level, int position)
    {
        var set = AtmosphereSet.Current;
        if (set == null) return;

        bool isPeak = level != null && level.isHard;
        var preset = set.PresetFor(position, isPeak);
        if (preset == null)
        {
            Debug.LogWarning("[Atmosphere] AtmosphereSet sin capítulos: la escena queda con su cielo de siempre.");
            return;
        }

        ApplySky(set, preset, level);
        ApplySun(preset);
        ApplyAmbientAndFog(preset);
        ApplyHorizon(preset, level);
        if (preset.rain && set.rainPrefab != null) Object.Instantiate(set.rainPrefab).name = set.rainPrefab.name;
        // Reflejos/sondas por defecto salen del skybox: recalcularlos con el cielo nuevo.
        DynamicGI.UpdateEnvironment();
    }

    static void ApplySky(AtmosphereSet set, AtmospherePreset preset, Level level)
    {
        // Level.skybox existe desde el inicio sin uso; si un nivel lo trae, manda sobre el capítulo.
        if (level != null && level.skybox != null)
        {
            RenderSettings.skybox = level.skybox;
            return;
        }
        if (set.skyMaterial == null)
        {
            Debug.LogWarning("[Atmosphere] AtmosphereSet sin skyMaterial: solo cambian luz y niebla.");
            return;
        }

        if (skyInstance == null) skyInstance = new Material(set.skyMaterial);
        skyInstance.SetColor("_SkyTint", preset.skyTint);
        skyInstance.SetColor("_GroundColor", preset.groundColor);
        skyInstance.SetFloat("_Exposure", preset.exposure);
        skyInstance.SetFloat("_AtmosphereThickness", preset.atmosphereThickness);
        skyInstance.SetFloat("_SunSize", preset.sunSize);
        RenderSettings.skybox = skyInstance;
    }

    // La cámara solo ve una franja de cielo pegada al horizonte, donde el cielo procedural da amarillos y olivas feos.
    // Con el color de la niebla de fondo, el mar se funde con el cielo. Un Level.skybox propio sí se muestra.
    static void ApplyHorizon(AtmospherePreset preset, Level level)
    {
        var cam = Camera.main;
        if (cam == null || preset.fogDensity <= 0f || (level != null && level.skybox != null)) return;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = preset.fogColor;
    }

    static void ApplySun(AtmospherePreset preset)
    {
        var sun = RenderSettings.sun;
        if (sun == null)
        {
            Debug.LogWarning("[Atmosphere] La escena no tiene Sun en Lighting: el sol no cambia.");
            return;
        }
        // La luz de Game usa temperatura 6570K; apagarla para que el color del preset sea el real.
        sun.useColorTemperature = false;
        sun.color = preset.sunColor;
        sun.intensity = preset.sunIntensity;
        sun.transform.rotation = Quaternion.Euler(preset.sunEuler);
    }

    static void ApplyAmbientAndFog(AtmospherePreset preset)
    {
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = preset.ambientSky;
        RenderSettings.ambientEquatorColor = preset.ambientEquator;
        RenderSettings.ambientGroundColor = preset.ambientGround;

        RenderSettings.fog = preset.fogDensity > 0f;
        RenderSettings.fogMode = FogMode.ExponentialSquared;
        RenderSettings.fogColor = preset.fogColor;
        RenderSettings.fogDensity = preset.fogDensity;
    }
}
