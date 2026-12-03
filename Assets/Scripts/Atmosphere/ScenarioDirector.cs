using UnityEngine;

/// <summary>
/// Pone el escenario del capítulo al iniciar Game: oculta grupos del decor base e instancia el decor extra.
/// Solo visual. Si falta algo, deja el decor base y avisa.
/// </summary>
public static class ScenarioDirector
{
    // Nombre de la instancia en Game.unity; si se renombra en la escena, los escenarios no pueden ocultar grupos.
    const string BaseDecorName = "MapaNivel (decor)";
    const string GroupsPath = "Decoracion";

    /// <summary>Aplica el escenario para la posición (1-based; 0 = nivel de prueba = capítulo 1).</summary>
    public static void Apply(int position)
    {
        var set = ScenarioSet.Current;
        if (set == null) return;
        if (set.commonDecor != null) Object.Instantiate(set.commonDecor).name = set.commonDecor.name;

        var atmospheres = AtmosphereSet.Current;
        int chapter = atmospheres != null ? atmospheres.ChapterOf(position) : 0;
        var preset = set.PresetForChapter(chapter);
        if (preset == null) return;

        HideGroups(preset);
        if (preset.decorPrefab != null)
            Object.Instantiate(preset.decorPrefab).name = preset.decorPrefab.name;
    }

    static void HideGroups(ScenarioPreset preset)
    {
        if (preset.hideGroups == null || preset.hideGroups.Count == 0) return;

        var baseDecor = GameObject.Find(BaseDecorName);
        var groups = baseDecor != null ? baseDecor.transform.Find(GroupsPath) : null;
        if (groups == null)
        {
            Debug.LogWarning($"[Scenario] No está {BaseDecorName}/{GroupsPath} en la escena: '{preset.name}' no puede ocultar el decor base.");
            return;
        }
        foreach (var name in preset.hideGroups)
        {
            var group = groups.Find(name);
            if (group != null) group.gameObject.SetActive(false);
            else Debug.LogWarning($"[Scenario] '{preset.name}': no existe el grupo {GroupsPath}/{name}.");
        }
    }
}
