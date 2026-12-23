using System;
using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;
#if UNITY_ANDROID
using Unity.Services.LevelPlay;
#endif

/// <summary>
/// Anuncios de Android con LevelPlay (2026-12-23, decisión de Alejandro: Android sale con anuncios).
/// Solo lo usa <see cref="PortalSdk"/>: el resto del juego llama ShowMidgame/ShowRewarded igual que en
/// CrazyGames, y en PC/WebGL todo esto no existe (cuerpo dentro de UNITY_ANDROID).
///
/// Basado en TSD (Tinted Showdown/Assets/Scripts/Monetization/AdsService.cs) + anuncio recompensado.
/// Orden obligatorio: respuesta de privacidad → LevelPlay.Init → crear anuncios → cargarlos.
/// </summary>
public class AndroidAds : MonoBehaviour
{
    // ─── IDs del panel de LevelPlay (cloud.unity.com → LevelPlay → app com.drixwave.cannons) ───
    // TODO(Alejandro): la app aún no existe en LevelPlay. Al crearla, pegar aquí su App Key y los IDs de
    // los 2 ad units. No son secretos (viajan dentro del APK, como en TSD). Vacíos = sin anuncios: el
    // juego funciona igual, sin pregunta de privacidad ni SDK iniciado.
    const string AppKey = "";
    const string InterstitialUnitId = "";
    const string RewardedUnitId = "";

    // Modo prueba: true = abre el Test Suite de LevelPlay al iniciar (comprobar redes y ver anuncios de
    // prueba). Dejar en false en cualquier build que se suba a Play. Los anuncios de prueba "normales"
    // se ven registrando el teléfono como dispositivo de prueba en el panel de LevelPlay (sin código).
    static readonly bool TestSuite = false; // readonly, no const: evita el aviso de código inalcanzable

    const string MenuScene = "Menu";
    // sin conexión o sin anuncio disponible: reintento fijo, el tope de 3 min hace que nunca sea spam
    const float LoadRetrySeconds = 30f;
    // LevelPlay puede avisar del premio un poco después de cerrar el anuncio: se espera esto antes de
    // decidir que no hubo premio
    const float RewardGraceSeconds = 1.5f;

    static AndroidAds instance;

    /// <summary>True si este build tiene IDs puestos (Android). Sin ellos no se pregunta ni se inicia nada.</summary>
    public static bool Configured =>
#if UNITY_ANDROID
        !string.IsNullOrEmpty(AppKey) && !string.IsNullOrEmpty(InterstitialUnitId) && !string.IsNullOrEmpty(RewardedUnitId);
#else
        false;
#endif

    /// <summary>¿Hay un anuncio de ese tipo cargado y listo para mostrarse ya?</summary>
    public static bool IsReady(bool rewarded)
    {
#if UNITY_ANDROID
        if (instance == null) return false;
        return rewarded
            ? instance.rewardedAd != null && instance.rewardedAd.IsAdReady()
            : instance.interstitialAd != null && instance.interstitialAd.IsAdReady();
#else
        return false;
#endif
    }

    /// <summary>
    /// Muestra el anuncio. Llama exactamente una de las dos: onFinished (intersticial cerrado, o
    /// recompensado visto entero) u onFail (no se pudo mostrar, o se cerró sin premio).
    /// </summary>
    public static void Show(bool rewarded, Action onFinished, Action onFail)
    {
#if UNITY_ANDROID
        if (!IsReady(rewarded)) { onFail?.Invoke(); return; }
        instance.pending = new PendingAd { rewarded = rewarded, onFinished = onFinished, onFail = onFail };
        if (rewarded) instance.rewardedAd.ShowAd();
        else instance.interstitialAd.ShowAd();
#else
        onFail?.Invoke();
#endif
    }

    /// <summary>Abre la pregunta de privacidad (botón del menú: retirar el permiso debe ser tan fácil como darlo).</summary>
    public static void AskPrivacy()
    {
        if (instance != null) instance.AskConsent();
    }

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Install()
    {
        if (!Configured) return;
        var go = new GameObject(nameof(AndroidAds));
        DontDestroyOnLoad(go);
        instance = go.AddComponent<AndroidAds>();
        SceneManager.sceneLoaded += (scene, _) => { if (scene.name == MenuScene) instance.OnMenuLoaded(); };
    }

    // La pregunta sale en el menú y solo cuando el jugador ya llegó adonde empiezan los anuncios
    // (AdPolicy): un jugador nuevo entra a jugar sin ningún cartel.
    void OnMenuLoaded()
    {
        PrivacyConsentDialog.AddMenuButton(AskPrivacy);
        if (PrivacyConsent.HasAnswered) ApplyConsentAndInit();
        else if (ReachedAdLevels()) AskConsent();
    }

    static bool ReachedAdLevels()
    {
        LevelManager levels = LevelManager.Instance;
        return levels != null && levels.GetMaxLevelIndex() + 1 >= AdPolicy.FirstPositionWithAds;
    }

    void AskConsent()
    {
        PrivacyConsentDialog.Show(granted =>
        {
            PrivacyConsent.Save(granted);
            ApplyConsentAndInit();
        });
    }

#if UNITY_ANDROID
    struct PendingAd
    {
        public bool rewarded;
        public Action onFinished, onFail;
    }

    LevelPlayInterstitialAd interstitialAd;
    LevelPlayRewardedAd rewardedAd;
    PendingAd? pending;
    bool rewardEarned;
    bool initStarted;

    // El SDK no puede arrancar antes de la respuesta. Si la respuesta cambia luego, solo se actualiza.
    void ApplyConsentAndInit()
    {
        PrivacyConsent.ApplyToSdk();
        if (initStarted) return;
        initStarted = true;
        if (TestSuite) LevelPlay.SetMetaData("is_test_suite", "enable");
        LevelPlay.OnInitSuccess += OnInitSuccess;
        LevelPlay.OnInitFailed += OnInitFailed;
        LevelPlay.Init(AppKey);
    }

    void OnInitSuccess(LevelPlayConfiguration config)
    {
        Debug.Log("[AndroidAds] LevelPlay iniciado");
        if (TestSuite) LevelPlay.LaunchTestSuite();
        // los anuncios se crean solo después del init
        interstitialAd = new LevelPlayInterstitialAd(InterstitialUnitId);
        interstitialAd.OnAdLoadFailed += error => RetryLoad(nameof(LoadInterstitial), error);
        interstitialAd.OnAdDisplayed += _ => AdPolicy.RegisterMidgameShown(); // solo impresiones reales
        interstitialAd.OnAdDisplayFailed += (_, error) => Fail(error);
        interstitialAd.OnAdClosed += _ => { Finish(true); LoadInterstitial(); };

        rewardedAd = new LevelPlayRewardedAd(RewardedUnitId);
        rewardedAd.OnAdLoadFailed += error => RetryLoad(nameof(LoadRewarded), error);
        rewardedAd.OnAdDisplayFailed += (_, error) => Fail(error);
        rewardedAd.OnAdRewarded += (_, __) => rewardEarned = true;
        rewardedAd.OnAdClosed += _ => { StartCoroutine(FinishRewarded()); LoadRewarded(); };

        LoadInterstitial();
        LoadRewarded();
    }

    // sin reintento: es un problema de configuración o de red de este arranque; se juega sin anuncios
    void OnInitFailed(LevelPlayInitError error) =>
        Debug.LogError($"[AndroidAds] LevelPlay no inició: {error.ErrorMessage}");

    void LoadInterstitial() => interstitialAd?.LoadAd();
    void LoadRewarded() => rewardedAd?.LoadAd();

    void RetryLoad(string loader, LevelPlayAdError error)
    {
        Debug.LogWarning($"[AndroidAds] Sin anuncio para cargar ({loader}): {error.ErrorMessage}; reintento en {LoadRetrySeconds}s");
        Invoke(loader, LoadRetrySeconds);
    }

    void Fail(LevelPlayAdError error)
    {
        Debug.LogWarning($"[AndroidAds] No se pudo mostrar: {error.ErrorMessage}");
        Finish(false);
        LoadInterstitial();
        LoadRewarded();
    }

    IEnumerator FinishRewarded()
    {
        float end = Time.realtimeSinceStartup + RewardGraceSeconds;
        while (!rewardEarned && Time.realtimeSinceStartup < end) yield return null;
        Finish(rewardEarned);
    }

    // cierra el anuncio pendiente una sola vez (cierre y fallo pueden llegar los dos)
    void Finish(bool success)
    {
        if (pending == null) return;
        PendingAd ad = pending.Value;
        pending = null;
        rewardEarned = false;
        (success ? ad.onFinished : ad.onFail)?.Invoke();
    }

    void OnDestroy()
    {
        LevelPlay.OnInitSuccess -= OnInitSuccess;
        LevelPlay.OnInitFailed -= OnInitFailed;
        interstitialAd?.DestroyAd();
        rewardedAd?.DestroyAd();
        if (instance == this) instance = null;
    }
#else
    void ApplyConsentAndInit() { }
#endif
}
