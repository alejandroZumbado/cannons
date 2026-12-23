#if UNITY_ANDROID
using Unity.Services.LevelPlay;
#endif

/// <summary>
/// Respuesta del jugador sobre anuncios personalizados (Android) y su envío a LevelPlay. Copiado de TSD.
///
/// Una sola pregunta cubre GDPR y CCPA y se hace a TODOS: saber quién está en la UE o California pediría
/// geolocalización, que es más datos personales sin ganar nada.
///
/// No cubre:
///   - AdMob en la UE/Reino Unido: pide una plataforma de consentimiento certificada por Google (IAB TCF,
///     Google UMP). Este sí/no no alcanza: sumar AdMob a LevelPlay obliga a sumar UMP antes.
///   - COPPA queda sin marcar porque el juego no apunta a menores de 13. Si el público de Play Console
///     llegara a incluirlos, hace falta LevelPlayPrivacySettings.SetCOPPA(true) y nada de ID de publicidad.
/// </summary>
public static class PrivacyConsent
{
    // sin respuesta = -1. Subir el sufijo si cambian las redes de anuncios o el uso de datos: las
    // respuestas viejas no cubren lo nuevo y hay que volver a preguntar
    const int NotAnswered = -1;

    public static bool HasAnswered => GameStorage.GetInt(GameStorage.AdsConsentKey, NotAnswered) != NotAnswered;

    /// <summary>False hasta que el jugador acepta explícitamente (no responder nunca es un sí).</summary>
    public static bool IsGranted => GameStorage.GetInt(GameStorage.AdsConsentKey, NotAnswered) == 1;

    public static void Save(bool granted)
    {
        GameStorage.SetInt(GameStorage.AdsConsentKey, granted ? 1 : 0);
        GameStorage.Save();
    }

    /// <summary>
    /// Debe correr antes de LevelPlay.Init. Se puede volver a llamar: un cambio vale para los anuncios que se
    /// pidan después, no para uno ya cargado.
    /// </summary>
    public static void ApplyToSdk()
    {
#if UNITY_ANDROID
        LevelPlayPrivacySettings.SetGDPRConsent(IsGranted);
        LevelPlayPrivacySettings.SetCCPA(!IsGranted); // invertido: true = NO acepta la venta de datos
#endif
    }
}
