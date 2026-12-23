using System;
using UnityEngine;
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
using CrazyGames;
#endif

// Puente con el portal web donde corre el juego (2026-09-30: CrazyGames).
// Por qué un puente: el SDK de CrazyGames trae SiteLock, que congela el juego
// en cualquier dominio que no sea suyo (p. ej. nuestro GitHub Pages), y su
// Init tira excepción fuera de WebGL/Editor. Así que el SDK solo entra en el
// build de CrazyGames: ahí se importa el paquete y se define CRAZYGAMES_SDK
// (Player Settings > Scripting Define Symbols). Sin ese define, todo esto es
// un no-op y el juego se comporta como siempre (PC, Android, GitHub Pages).
public static class PortalSdk
{
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
    // en el portal (o Editor/localhost, donde el SDK simula el portal)
    static bool Active => CrazySDK.IsAvailable;
#endif

    // true solo dentro de CrazyGames (o localhost/Editor). Se detecta al ejecutar, así el
    // mismo build sirve para GitHub Pages sin anuncios ni cambios. Vale antes del Init.
    public static bool IsPortal
    {
        get
        {
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
            return Active;
#else
            return false;
#endif
        }
    }

    // el portal respondió "anuncios desactivados" (Basic Launch): no ofrecer más botones de video
    static bool adsDisabled;

    // hay un anuncio pedido y sin respuesta (evita pedir dos con doble clic)
    static bool adRunning;

    // ¿se puede ofrecer un anuncio con premio? false fuera del portal, con adblock o sin anuncios habilitados;
    // en Android, true si LevelPlay tiene uno cargado
    public static bool AdsAvailable
    {
        get
        {
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
            return !adsDisabled && Active && CrazySDK.IsInitialized
                   && CrazySDK.Ad.AdblockStatus != AdblockStatus.Present;
#elif UNITY_ANDROID
            // en Android solo se ofrece el video si ya hay uno cargado: un botón sin anuncio no sirve
            return AndroidAds.IsReady(rewarded: true);
#else
            return false;
#endif
        }
    }

    // anuncio entre niveles. onDone se llama siempre (visto, fallido o sin portal): nunca bloquea
    public static void ShowMidgame(Action onDone) => ShowAd(false, onDone, onDone);

    // anuncio con premio: onReward solo si se vio entero; onFail si no hubo anuncio
    public static void ShowRewarded(Action onReward, Action onFail) => ShowAd(true, onReward, onFail);

    // CrazyGames: la pausa y el silencio los hace el SDK (pauseGameDuringAd). Android: el anuncio abre otra
    // pantalla y Unity queda en pausa. En los dos, acá solo se tapan los clics hasta la respuesta.
    static void ShowAd(bool rewarded, Action onFinished, Action onFail)
    {
        if (adRunning) return;
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
        if (AdsAvailable)
        {
            RunAd(onFinished, onFail, (done, failed) =>
                CrazySDK.Ad.RequestAd(rewarded ? CrazyAdType.Rewarded : CrazyAdType.Midgame,
                    null,
                    error =>
                    {
                        Debug.Log($"[PortalSdk] Sin anuncio: {error?.code} {error?.message}");
                        if (error?.code != null && error.code.StartsWith("adsDisabled")) adsDisabled = true;
                        failed();
                    },
                    done));
            return;
        }
#elif UNITY_ANDROID
        if (AndroidAds.IsReady(rewarded))
        {
            RunAd(onFinished, onFail, (done, failed) => AndroidAds.Show(rewarded, done, failed));
            return;
        }
#endif
        onFail?.Invoke();
    }

    // pone la capa de bloqueo, pide el anuncio y la quita en cuanto llega una de las dos respuestas
    static void RunAd(Action onFinished, Action onFail, Action<Action, Action> request)
    {
        adRunning = true;
        bool closed = false;
        GameObject blocker = CreateAdBlocker();
        void Close(Action next)
        {
            if (closed) return; // la segunda respuesta (si el SDK manda dos) no hace nada
            closed = true;
            adRunning = false;
            UnityEngine.Object.Destroy(blocker);
            next?.Invoke();
        }
        request(() => Close(onFinished), () => Close(onFail));
    }

    // capa invisible encima de todo: sin ella se podría pulsar Menú mientras carga el anuncio
    static GameObject CreateAdBlocker()
    {
        RectTransform canvas = UiFactory.CreateOverlayCanvas("AdBlocker", 32100, clickable: true);
        UnityEngine.UI.Image panel = UiFactory.CreatePanel(canvas, "Block", Color.clear, blocksClicks: true);
        UiFactory.Stretch(panel.rectTransform);
        UnityEngine.Object.DontDestroyOnLoad(canvas.gameObject);
        return canvas.gameObject;
    }

    // true cuando el SDK terminó de inicializar (o cuando no hay portal: nada que esperar)
    public static bool Ready
    {
        get
        {
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
            return !Active || CrazySDK.IsInitialized;
#else
            return true;
#endif
        }
    }

    // inicializa el SDK y llama onReady al terminar; sin portal llama onReady al instante.
    // Se puede llamar varias veces (el SDK lo permite).
    public static void Init(Action onReady)
    {
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
        if (Active)
        {
            CrazySDK.Init(() =>
            {
                GameStorage.MigrateLocalProgress(); // jugadores que ya tenían progreso local no lo pierden
                onReady?.Invoke();
            });
            return;
        }
#endif
        onReady?.Invoke();
    }

    // el jugador empieza/retoma a jugar (inicio de nivel, reanudar pausa).
    // CrazyGames mide la carga hasta el primer GameplayStart.
    public static void GameplayStart()
    {
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
        if (Active && CrazySDK.IsInitialized) CrazySDK.Game.GameplayStart();
#endif
    }

    // pausa del juego: menú, fin de nivel, pausa
    public static void GameplayStop()
    {
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
        if (Active && CrazySDK.IsInitialized) CrazySDK.Game.GameplayStop();
#endif
    }

    // celebración del portal: usar poco (CrazyGames pide momentos especiales, no cada nivel)
    public static void HappyTime()
    {
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
        if (Active && CrazySDK.IsInitialized) CrazySDK.Game.HappyTime();
#endif
    }

    // true si el guardado debe ir al módulo Data del portal en vez de PlayerPrefs
    public static bool UsesPortalStorage
    {
        get
        {
#if CRAZYGAMES_SDK && (UNITY_WEBGL || UNITY_EDITOR)
            return Active && CrazySDK.IsInitialized;
#else
            return false;
#endif
        }
    }
}
