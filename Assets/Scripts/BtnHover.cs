using UnityEngine;
using UnityEngine.EventSystems;

// agrega a cualquier boton: escala + sonido al hacer hover
public class BtnHover : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler
{
    [SerializeField] private float hoverScale = 1.1f;
    [SerializeField] private float speed = 8f;
    [SerializeField] private AudioClip hoverClip;
    [SerializeField] private AudioSource audioSource;

    private Vector3 _baseScale;
    private Vector3 _targetScale;

    void Awake()
    {
        _baseScale = transform.localScale;
        _targetScale = _baseScale;
    }

    void Update()
    {
        transform.localScale = Vector3.Lerp(transform.localScale, _targetScale, Time.unscaledDeltaTime * speed);
    }

    // al ocultar el menú con el cursor encima no llega OnPointerExit: sin esto el botón reaparecía agrandado
    void OnDisable()
    {
        _targetScale = _baseScale;
        transform.localScale = _baseScale;
    }

    public void OnPointerEnter(PointerEventData _)
    {
        _targetScale = _baseScale * hoverScale;
        if (hoverClip != null && audioSource != null)
            audioSource.PlayOneShot(hoverClip);
    }

    public void OnPointerExit(PointerEventData _) => _targetScale = _baseScale;
}
