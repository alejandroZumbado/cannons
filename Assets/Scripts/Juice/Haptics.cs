using UnityEngine;

/// <summary>
/// Vibración corta en Android (2026-11-30). En PC/WebGL no hace nada.
/// Handheld.Vibrate no sirve: dura ~0.5 s fijo, se siente como notificación,
/// no como golpe; por eso se llama directo al Vibrator de Android con ms exactos.
/// Apagable con GameStorage.HapticsKey; botón en Pausa > Opciones (HapticsToggle, solo Android).
/// </summary>
public static class Haptics
{
#if UNITY_ANDROID && !UNITY_EDITOR
    static AndroidJavaObject vibrator;
    static bool failed; // si falla una vez (equipo sin vibrador / sin permiso) no se reintenta
#endif

    // Unity agrega el permiso VIBRATE al manifest solo si encuentra Handheld.Vibrate en el código.
    // Esta rama nunca corre (el campo nunca es true) pero queda en el IL: NO BORRAR o se pierde el permiso.
    static bool neverTrue;

    public static bool Enabled
    {
        get => GameStorage.GetInt(GameStorage.HapticsKey, 1) == 1;
        set { GameStorage.SetInt(GameStorage.HapticsKey, value ? 1 : 0); GameStorage.Save(); }
    }

    /// <summary>Alterna la vibración (botón de Opciones). Al prenderla vibra una vez para que se note.</summary>
    public static void Toggle()
    {
        Enabled = !Enabled;
        if (Enabled) Pulse(40);
    }

    /// <summary>Vibra `milliseconds` (10-40 = toque, 60-100 = golpe).</summary>
    public static void Pulse(long milliseconds)
    {
#if UNITY_ANDROID || UNITY_IOS
        if (neverTrue) Handheld.Vibrate(); // Handheld no existe en WebGL: compilar solo en móvil (build WebGL 11-30 falló sin este #if)
#endif
        if (!Enabled) return;
#if UNITY_ANDROID && !UNITY_EDITOR
        if (failed) return;
        try
        {
            if (vibrator == null)
            {
                using var player = new AndroidJavaClass("com.unity3d.player.UnityPlayer");
                using var activity = player.GetStatic<AndroidJavaObject>("currentActivity");
                vibrator = activity.Call<AndroidJavaObject>("getSystemService", "vibrator");
            }
            if (vibrator == null) { failed = true; return; }

            // API 26+: VibrationEffect con amplitud por defecto (-1); antes, vibrate(long) (minSdk del juego = 25)
            using var version = new AndroidJavaClass("android.os.Build$VERSION");
            if (version.GetStatic<int>("SDK_INT") >= 26)
            {
                using var effectClass = new AndroidJavaClass("android.os.VibrationEffect");
                using var effect = effectClass.CallStatic<AndroidJavaObject>("createOneShot", milliseconds, -1);
                vibrator.Call("vibrate", effect);
            }
            else
            {
                vibrator.Call("vibrate", milliseconds);
            }
        }
        catch (System.Exception e)
        {
            failed = true;
            Debug.LogWarning("[Haptics] No se pudo vibrar, se desactiva por esta sesión: " + e.Message);
        }
#endif
    }
}
