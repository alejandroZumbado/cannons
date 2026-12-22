using System.Collections.Generic;

/// <summary>
/// Cuándo toca un anuncio en el portal (2026-12-22, ver ADS_CAN). Solo memoria de la sesión: recargar la
/// página reinicia las cuentas, a favor del jugador. El tope de frecuencia (1 cada 3 min) lo pone CrazyGames.
/// </summary>
public static class AdPolicy
{
    const int FirstPositionWithAds = 4;  // los primeros niveles enseñan a jugar: sin cortes
    const int GamesBeforeFirstAd = 3;    // ni apenas se entra con la partida ya avanzada
    public const int LossesToOfferSkip = 3;

    static int gamesFinished;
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
               && gamesFinished >= GamesBeforeFirstAd;
    }

    /// <summary>"Saltar nivel" con video: tras varias derrotas en el mismo nivel, si hay siguiente y anuncios.</summary>
    public static bool ShouldOfferSkip()
    {
        LevelManager levels = LevelManager.Instance;
        if (levels == null || !levels.HasNextLevel || levels.CurrentLevel == null) return false;
        return losses.TryGetValue(levels.CurrentLevel.levelNumber, out int count)
               && count >= LossesToOfferSkip && PortalSdk.AdsAvailable;
    }
}
