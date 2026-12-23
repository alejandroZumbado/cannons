using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Cuándo toca un anuncio en el portal (2026-12-22, ver ADS_CAN). Solo memoria de la sesión: recargar la
/// página reinicia las cuentas, a favor del jugador. Tope de 1 intersticial cada 3 min: en web lo pone CrazyGames,
/// en Android este archivo (MidgameCooldownOver).
/// </summary>
public static class AdPolicy
{
    public const int FirstPositionWithAds = 4;  // los primeros niveles enseñan a jugar: sin cortes
    const int GamesBeforeFirstAd = 3;    // ni apenas se entra con la partida ya avanzada
    public const int LossesToOfferSkip = 3;

    // Android: el tope lo ponemos nosotros (en CrazyGames lo pone el portal, 1 cada 3 min)
    const float MinSecondsBetweenMidgames = 180f;

    static int gamesFinished;
    static float lastMidgameTime = float.NegativeInfinity;
    static readonly Dictionary<int, int> losses = new Dictionary<int, int>(); // por levelNumber

    public static void RegisterWin(Level level)
    {
        gamesFinished++;
        if (level != null) losses.Remove(level.levelNumber);
    }

    public static void RegisterLoss(Level level)
    {
        gamesFinished++;
        if (level == null) return;
        losses.TryGetValue(level.levelNumber, out int count);
        losses[level.levelNumber] = count + 1;
    }

    /// <summary>Intersticial al pulsar Siguiente o Reintentar (nunca en niveles de prueba: posición 0).</summary>
    public static bool ShouldShowMidgame()
    {
        LevelManager levels = LevelManager.Instance;
        return levels != null && levels.CurrentLevelPosition >= FirstPositionWithAds
               && gamesFinished >= GamesBeforeFirstAd && MidgameCooldownOver();
    }

    /// <summary>"Saltar nivel" con video: tras varias derrotas en el mismo nivel, si hay siguiente y anuncios.</summary>
    public static bool ShouldOfferSkip()
    {
        LevelManager levels = LevelManager.Instance;
        if (levels == null || !levels.HasNextLevel || levels.CurrentLevel == null) return false;
        return losses.TryGetValue(levels.CurrentLevel.levelNumber, out int count)
               && count >= LossesToOfferSkip && PortalSdk.AdsAvailable;
    }

    /// <summary>Lo llama AndroidAds cuando un intersticial se ve de verdad (un fallo no gasta el tope).</summary>
    public static void RegisterMidgameShown() => lastMidgameTime = Time.realtimeSinceStartup;

    static bool MidgameCooldownOver()
    {
#if UNITY_ANDROID && !UNITY_EDITOR
        return Time.realtimeSinceStartup - lastMidgameTime >= MinSecondsBetweenMidgames;
#else
        return true; // portal: su propio tope; Editor: sin espera para poder probar
#endif
    }
}
