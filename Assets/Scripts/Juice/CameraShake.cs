using UnityEngine;

/// <summary>
/// Sacudida corta de la cámara (2026-11-30). Se agrega sola a Camera.main y
/// mueve un desplazamiento sobre la posición base, que restaura al terminar:
/// la cámara del juego es fija, así que nunca queda corrida.
/// Varias sacudidas seguidas no se suman: gana la más fuerte.
/// </summary>
public class CameraShake : MonoBehaviour
{
    const float Frequency = 25f; // oscilaciones por segundo: rápido = golpe, lento = mareo

    Vector3 basePosition;
    float strength;
    float duration;
    float age;

    /// <summary>strength en unidades de mundo (0.05 = toque, 0.2 = golpe fuerte).</summary>
    public static void Shake(float strength, float duration)
    {
        Camera cam = Camera.main;
        if (cam == null) return;
        var shake = cam.GetComponent<CameraShake>();
        if (shake == null)
        {
            shake = cam.gameObject.AddComponent<CameraShake>();
            shake.basePosition = cam.transform.localPosition;
            shake.age = shake.duration = 0f;
        }
        else if (shake.Remaining() * shake.strength > strength)
        {
            return; // la que está corriendo pega más fuerte: no se pisa
        }
        shake.strength = strength;
        shake.duration = duration;
        shake.age = 0f;
    }

    float Remaining() => duration > 0f ? Mathf.Clamp01(1f - age / duration) : 0f;

    void LateUpdate()
    {
        if (age >= duration) return;
        age += Time.unscaledDeltaTime; // también tiembla en la pausa del final (no depende de timeScale)
        float fade = Remaining(); // se apaga suave, sin corte brusco
        if (fade <= 0f)
        {
            transform.localPosition = basePosition;
            return;
        }
        float t = Time.unscaledTime * Frequency;
        // Perlin y no Random: movimiento continuo, no "teletransporte" de cuadro a cuadro
        var offset = new Vector3(Mathf.PerlinNoise(t, 0.1f) - 0.5f, Mathf.PerlinNoise(0.7f, t) - 0.5f, 0f) * 2f;
        transform.localPosition = basePosition + transform.localRotation * offset * (strength * fade);
    }

    void OnDisable() => transform.localPosition = basePosition;
}
