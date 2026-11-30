using System.Collections.Generic;
using UnityEngine;

// Tutorial 100% visual (rehecho 2026-11-30, pedido del usuario: nada de texto
// ni rombo). Una esfera amarilla (Hovl "Magic shield yellow", ver JuiceAssets)
// marca QUÉ agarrar; al tenerlo en la mano, la misma esfera marca DÓNDE soltarlo.
// - Arrastre: en la posición 1, mientras haya menos de MinCannonsTaught
//   colocados. Esfera en el cañón del barril; agarrado = esfera en cada slot vacío.
// - Fusión: la primera vez que un nivel trae un pirata de HP >= MergeHp (no se
//   gana sin fusionar). Agarrado = esfera en los cañones ya colocados. Se marca
//   vista (GameStorage) al fusionar.
// - Mover (2026-10-20): niveles que solo se ganan arrastrando un cañón ya
//   colocado. La primera vez que un pirata queda a un paso del frente en una
//   columna sin cañón: esfera en el cañón colocado más cercano; agarrado =
//   esfera en la casilla en peligro. Se marca vista al mover un cañón colocado.
// Se crea solo desde GameManager (AddComponent): no requiere objetos en la
// escena. Las esferas son partículas sin collider: no tapan los OnMouse* del arrastre.
public class TutorialHints : MonoBehaviour
{
    const int MinCannonsTaught = 2;     // tras 2 colocaciones el arrastre ya se entendió
    const int MergeHp = 4;              // 3 disparos de daño 1 no alcanzan: hay que fusionar
    const string MergeSeenKey = GameStorage.TutorialMergeSeenKey;
    const string MoveSeenKey = GameStorage.TutorialMoveSeenKey;
    const int MaxHighlights = 6;        // 1 en el cañón a agarrar + hasta 5 slots

    GameManager manager;
    bool teachDrag;
    bool teachMerge;
    bool teachMove;

    readonly List<GameObject> pool = new List<GameObject>();
    readonly List<Vector3> targets = new List<Vector3>(); // dónde va cada esfera este cuadro

    // llamado por GameManager.Start; position = posición del nivel en la campaña (1 = primero)
    public void Init(GameManager gameManager, Level level, int position)
    {
        manager = gameManager;
        teachDrag = position == 1;
        teachMerge = GameStorage.GetInt(MergeSeenKey, 0) == 0 && HasStrongPirate(level);
        teachMove = GameStorage.GetInt(MoveSeenKey, 0) == 0 && level != null;
        JuiceAssets assets = JuiceAssets.Current;
        bool canShow = assets != null && assets.tutorialHighlight != null;
        if (!canShow && (teachDrag || teachMerge || teachMove))
            Debug.LogWarning("[TutorialHints] Sin JuiceAssets.tutorialHighlight (Dev > Setup Juice Assets): no hay tutorial.");
        enabled = canShow && (teachDrag || teachMerge || teachMove); // nada que enseñar: no gasta Update
    }

    static bool HasStrongPirate(Level level)
    {
        if (level == null) return false;
        foreach (var fila in level.filas)
            foreach (var c in fila.cuadros)
                if (c.tipo >= 1 && c.hp >= MergeHp) return true;
        return false;
    }

    void Update()
    {
        targets.Clear();
        if (!manager.GameEnded && manager.canDrag)
        {
            UpdateSeenFlags();
            ChooseTargets();
        }
        ShowAt(targets);
    }

    void UpdateSeenFlags()
    {
        if (teachMerge && AnyMerged())
        {
            teachMerge = false;
            MarkSeen(MergeSeenKey);
        }
        if (teachMove && manager.CannonMoves > 0)
        {
            teachMove = false;
            MarkSeen(MoveSeenKey);
        }
    }

    // misma prioridad que antes: fusión > mover > arrastre
    void ChooseTargets()
    {
        CannonManagement held = manager.DraggedCannon;
        ReceiptCannon dangerSlot;

        if (teachMerge && manager.cannons.Count >= 1 && StrongPirateOnBoard())
        {
            if (held == null) targets.Add(manager.centerCannon.position);
            else AddSlots(occupied: true, except: held.currentSlot); // soltar sobre otro cañón = fusión
        }
        else if (teachMove && manager.cannons.Count >= 1 && (dangerSlot = UnguardedDangerSlot()) != null)
        {
            if (held == null) targets.Add(ClosestPlacedCannon(dangerSlot));
            else targets.Add(dangerSlot.parent.position);
        }
        else if (teachDrag && manager.cannons.Count < MinCannonsTaught)
        {
            if (held == null) targets.Add(manager.centerCannon.position);
            else AddSlots(occupied: false, except: null);
        }
    }

    void AddSlots(bool occupied, ReceiptCannon except)
    {
        foreach (var slot in manager.Slots)
            if ((slot.cannon != null) == occupied && slot != except)
                targets.Add(slot.parent.position);
    }

    // lección aprendida para siempre (guardado inmediato, WebGL puede cerrarse sin aviso)
    static void MarkSeen(string key)
    {
        GameStorage.SetInt(key, 1);
        GameStorage.Save();
    }

    // casilla vacía de una columna donde un pirata llega al frente en el próximo avance; null si no hay
    ReceiptCannon UnguardedDangerSlot()
    {
        Matriz matriz = manager.matriz;
        // PirateManager.Advance pierde si no hay barril DOS filas adelante: la fila rows-2 es la última segura
        int dangerRow = matriz.rows - 2;
        foreach (var pirate in manager.pirates)
        {
            if (pirate == null || pirate.Hp <= 0) continue;
            if (!matriz.TryGetCoordinates(pirate.Barrel, out int row, out int column) || row != dangerRow) continue;
            ReceiptCannon slot = SlotOfColumn(column);
            if (slot != null && slot.cannon == null) return slot;
        }
        return null;
    }

    // casilla alineada con la columna: la más cercana (en planta) al último barril de esa columna
    ReceiptCannon SlotOfColumn(int column)
    {
        GameObject lastBarrel = manager.matriz.GetLastElementOfColumn(column);
        if (lastBarrel == null) return null;
        ReceiptCannon best = null;
        float bestDist = float.MaxValue;
        foreach (var slot in manager.Slots)
        {
            Vector3 delta = slot.parent.position - lastBarrel.transform.position;
            float d = new Vector2(delta.x, delta.z).sqrMagnitude; // se ignora la altura
            if (d < bestDist) { bestDist = d; best = slot; }
        }
        return best;
    }

    // posición del cañón colocado más cercano a `target` (el que conviene mover)
    Vector3 ClosestPlacedCannon(ReceiptCannon target)
    {
        Vector3 best = manager.centerCannon.position; // no debería pasar: se pide con al menos 1 colocado
        float bestDist = float.MaxValue;
        foreach (var cannon in manager.cannons)
        {
            if (cannon == null) continue;
            float d = Vector3.Distance(cannon.transform.position, target.parent.position);
            if (d < bestDist) { bestDist = d; best = cannon.transform.position; }
        }
        return best;
    }

    // pirata vivo que todavía necesita fusión (con 1 disparo ya recibido, HP 3 sigue pidiéndola)
    bool StrongPirateOnBoard()
    {
        foreach (var p in manager.pirates)
            if (p != null && p.Hp >= MergeHp - 1) return true;
        return false;
    }

    bool AnyMerged()
    {
        foreach (var c in manager.cannons)
            if (c != null && c.GetDamage() > 1) return true;
        return false;
    }

    // ─── esferas (pool: se reutilizan, nunca se crean/destruyen por cuadro) ───

    void ShowAt(List<Vector3> positions)
    {
        int count = Mathf.Min(positions.Count, MaxHighlights);
        for (int i = 0; i < count; i++)
        {
            GameObject sphere = Highlight(i);
            sphere.transform.position = positions[i] + Vector3.up * JuiceAssets.Current.highlightHeight;
            if (!sphere.activeSelf) sphere.SetActive(true); // al activarse, las partículas arrancan solas (playOnAwake)
        }
        for (int i = count; i < pool.Count; i++)
            if (pool[i].activeSelf) pool[i].SetActive(false);
    }

    GameObject Highlight(int index)
    {
        while (pool.Count <= index)
        {
            JuiceAssets assets = JuiceAssets.Current;
            GameObject sphere = Instantiate(assets.tutorialHighlight); // sin padre: la escala del GameManager no la deforma
            sphere.transform.localScale *= assets.highlightScale;
            sphere.SetActive(false);
            pool.Add(sphere);
        }
        return pool[index];
    }
}
