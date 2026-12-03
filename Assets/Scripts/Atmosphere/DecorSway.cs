using UnityEngine;

/// <summary>Balanceo suave de decor (botes en el agua). Solo visual.</summary>
public class DecorSway : MonoBehaviour
{
    [SerializeField] float height = 0.025f;
    [SerializeField] float rollDegrees = 2.2f;
    [SerializeField] float period = 3.6f;

    Vector3 basePosition;
    Quaternion baseRotation;
    float phase;

    void Start()
    {
        basePosition = transform.localPosition;
        baseRotation = transform.localRotation;
        phase = basePosition.x * 1.7f + basePosition.z; // cada bote a su ritmo, sin azar
    }

    void Update()
    {
        float t = Time.time * 2f * Mathf.PI / period + phase;
        transform.localPosition = basePosition + Vector3.up * (Mathf.Sin(t) * height);
        // el vaivén lateral va un poco desfasado de la subida: si no, parece un ascensor
        transform.localRotation = baseRotation * Quaternion.Euler(Mathf.Sin(t * 0.7f) * rollDegrees * 0.4f, 0f, Mathf.Sin(t + 1f) * rollDegrees);
    }
}
