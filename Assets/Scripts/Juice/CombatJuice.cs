using System.Collections;
using UnityEngine;

/// <summary>
/// Punto único del "juice" de combate (2026-11-30): partículas, sacudida de
/// cámara y vibración por evento. Pedido: que cada golpe se sienta, sin cambiar
/// reglas ni tiempos del juego (todo es visual/táctil; la simulación de
/// CannonsLevelGen no se entera). Los arte son del proyecto (Hovl, DavePixel),
/// nada generado.
/// </summary>
public static class CombatJuice
{
    const float EffectLifetime = 3f;  // los efectos Hovl duran ~1 s + humo; se borran después
    const int CoinsNormal = 18;
    const int CoinsPeak = 40;         // niveles pico (isHard): festejo más grande
    const float CoinRainSeconds = 1.2f;
    const float CoinLifetime = 3.5f;

    /// <summary>Bala que pega sin matar.</summary>
    public static void Hit(Vector3 position)
    {
        Spawn(Assets?.hitEffect, position, Assets != null ? Assets.hitScale : 1f);
        CameraShake.Shake(0.04f, 0.12f);
    }

    /// <summary>Pirata muerto.</summary>
    public static void Kill(Vector3 position)
    {
        Spawn(Assets?.deathEffect, position, Assets != null ? Assets.deathScale : 1f);
        CameraShake.Shake(0.1f, 0.25f);
        Haptics.Pulse(20);
    }

    /// <summary>Fusión de cañones (el pop y el "xN" ya los hace CannonManagement).</summary>
    public static void Merge()
    {
        CameraShake.Shake(0.07f, 0.2f);
        Haptics.Pulse(35);
    }

    /// <summary>Un pirata llegó al frente: golpe fuerte y largo.</summary>
    public static void Lose()
    {
        CameraShake.Shake(0.25f, 0.6f);
        Haptics.Pulse(120);
    }

    /// <summary>Lluvia de monedas pirata sobre el tablero (`center`, `halfWidth` a cada lado) al ganar.</summary>
    public static void Celebrate(MonoBehaviour host, Vector3 center, float halfWidth, bool peakLevel)
    {
        if (host == null || Assets == null || Assets.coinPrefab == null) return;
        host.StartCoroutine(CoinRain(center, halfWidth, peakLevel ? CoinsPeak : CoinsNormal));
        Haptics.Pulse(peakLevel ? 60 : 30);
    }

    static JuiceAssets Assets => JuiceAssets.Current;

    static void Spawn(GameObject prefab, Vector3 position, float scale)
    {
        if (prefab == null) return; // sin asset: el juego sigue igual, ya se avisó al cargar
        GameObject fx = Object.Instantiate(prefab, position, Quaternion.identity);
        fx.transform.localScale *= scale; // los Hovl escalan con la jerarquía (scalingMode Hierarchy)
        // los prefabs Hovl vienen en loop (su demo los repite): acá es un solo estallido
        foreach (var system in fx.GetComponentsInChildren<ParticleSystem>())
        {
            var main = system.main;
            main.loop = false;
        }
        Object.Destroy(fx, EffectLifetime);
    }

    // monedas que caen girando desde arriba del tablero, repartidas en el tiempo
    static IEnumerator CoinRain(Vector3 center, float halfWidth, int count)
    {
        Camera cam = Camera.main;
        Vector3 right = cam != null ? cam.transform.right : Vector3.right;
        float gap = CoinRainSeconds / count;
        for (int i = 0; i < count; i++)
        {
            Vector3 start = center + right * Random.Range(-halfWidth, halfWidth) + Vector3.up * Random.Range(5f, 7f)
                          + Vector3.forward * Random.Range(-1.5f, 1.5f);
            DropCoin(start);
            yield return new WaitForSeconds(gap);
        }
    }

    static void DropCoin(Vector3 start)
    {
        GameObject coin = Object.Instantiate(Assets.coinPrefab, start, Random.rotation);
        coin.transform.localScale *= Assets.coinScale;
        // es la bala de los cañones: sin colliders ni tag "Shoot" no puede dañar ni la borra DeleteBullet
        foreach (var col in coin.GetComponentsInChildren<Collider>()) col.enabled = false;
        foreach (var t in coin.GetComponentsInChildren<Transform>()) t.gameObject.tag = "Untagged";
        foreach (var damage in coin.GetComponentsInChildren<BulletDamage>()) Object.Destroy(damage);

        var body = coin.GetComponent<Rigidbody>();
        if (body != null)
        {
            body.useGravity = true;
            body.linearVelocity = Vector3.down * Random.Range(1f, 3f);
            body.angularVelocity = Random.insideUnitSphere * 12f; // giran: brillan desde distintos ángulos
        }
        Object.Destroy(coin, CoinLifetime);
    }
}
