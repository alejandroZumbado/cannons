using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

/// <summary>
/// Arma los prefabs de escenario (Assets/Scenarios/) desde layouts en código y crea
/// Resources/ScenarioSet.asset (2026-12-02). Un prefab ya existente NO se pisa (puede haberse
/// retocado a mano); "Rebuild" sí lo pisa. Headless: -executeMethod ScenarioSetup.RunHeadless /
/// ScenarioSetup.RenderPreviewsHeadless (sin -nographics) -> Logs/scenarios/*.png
/// </summary>
public static class ScenarioSetup
{
    const string SetPath = "Assets/Resources/ScenarioSet.asset";
    const string PrefabDir = "Assets/Scenarios";
    const string GameScenePath = "Assets/Scenes/Game.unity";
    const string PreviewDir = "Logs/scenarios";
    const string CatBorg = "Assets/Scenes/CatBorg Studio/3D Pirates Lowpoly Pack/Prefabs/";
    // Altura del suelo de la isla en Game (medida: palmeras/Extras apoyan ahí). La isla no tiene colliders: no hay raycast posible.
    const float GroundY = 0.85f;
    // El mar queda un poco más bajo que la arena.
    const float SeaY = 0.55f;

    /// <summary>
    /// Pieza de decor ubicada por dónde se VE: (u, v) = punto de la pantalla de Game (0,0 abajo-izq, 1,1 arriba-der)
    /// proyectado al suelo. face = grados extra sobre "mirando a la cámara" (frente del modelo = +z).
    /// </summary>
    struct Piece
    {
        public string prefab; public float u, v, face, scale; public bool floats; // floats = va en el mar
        public Piece(string prefab, float u, float v, float face, float scale, bool floats = false)
        { this.prefab = prefab; this.u = u; this.v = v; this.face = face; this.scale = scale; this.floats = floats; }
    }

    struct Layout
    {
        public string name; public string[] hideGroups; public Piece[] pieces;
    }

    // Zonas libres en pantalla (preview 2026-12-02): la grilla ocupa u 0.2-0.65 / v 0.25-0.65 y el barril de
    // spawn u 0.4 / v 0.12 — nada ahí. Libres: arena abajo-der (u 0.68-0.80, v 0-0.25),
    // abajo-izq (u 0.03-0.3, v 0-0.25), fondo-izq (u 0.33, v 0.67). Los Banner_* de CatBorg son carteles para colgar: no usarlos sueltos. Más a la derecha es mar: ahí solo piezas con floats.
    static readonly Layout[] Layouts =
    {
        new Layout
        {
            name = "Puerto",
            hideGroups = new[] { "Extras" }, // cofres de tesoro: se guardan para el capítulo final
            pieces = new[]
            {
                new Piece(CatBorg + "03_FishermanHouse_FishermanStand_3.prefab", 0.78f, 0.40f, -30f, 0.3f, floats: true),
                new Piece(CatBorg + "03_FishermanHouse_FishermanStand_1.prefab", 0.72f, 0.20f, -20f, 0.3f),
                new Piece(CatBorg + "03_FishermanHouse_Bucket_Fishes.prefab", 0.14f, 0.10f, 20f, 0.45f),
                new Piece(CatBorg + "03_FishermanHouse_Bucket_Empty.prefab", 0.22f, 0.05f, 0f, 0.45f),
                new Piece(CatBorg + "03_FishermanHouse_FishTrap.prefab", 0.07f, 0.22f, 60f, 0.45f),
                new Piece(CatBorg + "03_FishermanHouse_FishermanCart.prefab", 0.78f, 0.05f, 30f, 0.3f),
                new Piece(CatBorg + "99_Ship_L1.prefab", 0.95f, 0.50f, 90f, 0.4f, floats: true),
            },
        },
        new Layout
        {
            name = "Mercado",
            hideGroups = new[] { "Extras" },
            pieces = new[]
            {
                new Piece(CatBorg + "01_House_5.prefab", 0.33f, 0.67f, 0f, 0.2f),
                new Piece(CatBorg + "02_Market_Barrel_Single_Closed.prefab", 0.77f, 0.05f, -30f, 0.3f),
                new Piece(CatBorg + "02_Market_Barrel_Stack_3.prefab", 0.69f, 0.11f, -20f, 0.2f),
                new Piece(CatBorg + "02_Market_Barrel_WithCrane.prefab", 0.73f, 0.24f, 40f, 0.2f),
                new Piece(CatBorg + "02_Market_Crate_1.prefab", 0.12f, 0.12f, 15f, 0.26f),
                new Piece(CatBorg + "02_Market_Crate_3.prefab", 0.20f, 0.05f, -10f, 0.26f),
                new Piece(CatBorg + "02_Market_Sack_Stack.prefab", 0.06f, 0.24f, 30f, 0.28f),
                new Piece(CatBorg + "02_Market_Sack_Single.prefab", 0.28f, 0.02f, 0f, 0.28f),
            },
        },
        new Layout
        {
            name = "FabricaCanones",
            hideGroups = new[] { "Extras" },
            // Sin cañones enteros de decor: se confundirían con los que el jugador arrastra.
            pieces = new[]
            {
                new Piece(CatBorg + "04_CannonShop_Cannon_Mold_Empty.prefab", 0.76f, 0.06f, -20f, 0.22f),
                new Piece(CatBorg + "04_CannonShop_CannonBalls_Crate.prefab", 0.69f, 0.13f, 20f, 0.26f),
                new Piece(CatBorg + "04_CannonShop_CannonBall_Stack_2.prefab", 0.73f, 0.24f, 0f, 0.26f),
                new Piece(CatBorg + "04_CannonShop_Cannon_Mold_Crashed.prefab", 0.15f, 0.10f, 15f, 0.22f),
                new Piece(CatBorg + "04_CannonShop_CannonBall_Stack.prefab", 0.25f, 0.05f, 0f, 0.35f),
            },
        },
    };

    // Capítulo -> escenario (índice en Layouts + 1; 0 = Playa = decor base). Plan completo en INIT.md.
    static readonly int[] ChapterScenario = { 0, 0, 0, 1, 1, 2, 2, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };

    [MenuItem("Dev/Setup Scenarios")]
    static void RunFromMenu() => Run(rebuild: false);

    [MenuItem("Dev/Rebuild Scenario Prefabs (pisa retoques)")]
    static void RebuildFromMenu()
    {
        if (EditorUtility.DisplayDialog("Rebuild", "Rearma los prefabs de Assets/Scenarios desde el código y pisa cualquier retoque hecho a mano. ¿Seguir?", "Sí", "No"))
            Run(rebuild: true);
    }

    public static void RunHeadless() => EditorApplication.Exit(Run(rebuild: false) ? 0 : 1);
    public static void RebuildHeadless() => EditorApplication.Exit(Run(rebuild: true) ? 0 : 1);

    [MenuItem("Dev/Render Scenario Previews")]
    static void PreviewsFromMenu()
    {
        if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) RenderPreviews();
    }

    public static void RenderPreviewsHeadless() => EditorApplication.Exit(RenderPreviews() ? 0 : 1);

    static bool Run(bool rebuild)
    {
        Directory.CreateDirectory(PrefabDir);
        var scenarios = new List<ScenarioPreset> { new ScenarioPreset { name = "Playa" } };
        bool ok = true;
        foreach (var layout in Layouts)
        {
            var prefab = BuildPrefab(layout, rebuild, ref ok);
            scenarios.Add(new ScenarioPreset { name = layout.name, decorPrefab = prefab, hideGroups = new List<string>(layout.hideGroups) });
        }

        var set = AssetDatabase.LoadAssetAtPath<ScenarioSet>(SetPath);
        if (set == null)
        {
            set = ScriptableObject.CreateInstance<ScenarioSet>();
            AssetDatabase.CreateAsset(set, SetPath);
        }
        set.scenarios = scenarios;
        set.chapterScenario = new List<int>(ChapterScenario);
        EditorUtility.SetDirty(set);
        AssetDatabase.SaveAssets();
        Debug.Log($"[ScenarioSetup] {SetPath}: {scenarios.Count} escenarios, {ChapterScenario.Length} capítulos mapeados, ok={ok}");
        return ok;
    }

    static GameObject BuildPrefab(Layout layout, bool rebuild, ref bool ok)
    {
        string path = $"{PrefabDir}/Scenario_{layout.name}.prefab";
        var existing = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (existing != null && !rebuild) return existing;

        // Se arma con Game abierta: las posiciones salen de su cámara.
        EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single);
        var cam = Camera.main;
        if (cam == null)
        {
            Debug.LogError("[ScenarioSetup] Game no tiene Main Camera: no se puede ubicar el decor.");
            ok = false;
            return existing;
        }
        cam.aspect = 16f / 9f; // en batchmode la pantalla no es 16:9; el layout se piensa en 1920x1080 (Canvas Scaler)
        var root = new GameObject($"Scenario_{layout.name}");
        foreach (var p in layout.pieces)
        {
            var src = AssetDatabase.LoadAssetAtPath<GameObject>(p.prefab);
            if (src == null)
            {
                Debug.LogError($"[ScenarioSetup] '{layout.name}': no existe {p.prefab}");
                ok = false;
                continue;
            }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(src, root.transform);
            var pos = ScreenToGround(cam, p.u, p.v, p.floats ? SeaY : GroundY);
            // Frente (+z) hacia la cámara, más el giro propio de la pieza.
            float faceCamera = cam.transform.eulerAngles.y + 180f;
            go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, faceCamera + p.face, 0f));
            go.transform.localScale = Vector3.one * p.scale;
            if (!p.floats) RestOnGround(go);
            // Decor puro: sin colliders, así nunca se roba un click del drag de cañones (ver gotcha de ReceiptCannon).
            foreach (var c in go.GetComponentsInChildren<Collider>()) Object.DestroyImmediate(c);
        }
        var prefab = PrefabUtility.SaveAsPrefabAsset(root, path);
        Object.DestroyImmediate(root);
        EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single); // descartar cambios de la escena
        return prefab;
    }

    // El pivote de varios modelos CatBorg no está en la base: sin esto flotan o se hunden.
    static void RestOnGround(GameObject go)
    {
        var renderers = go.GetComponentsInChildren<Renderer>();
        if (renderers.Length == 0) return;
        float bottom = float.MaxValue;
        foreach (var r in renderers) bottom = Mathf.Min(bottom, r.bounds.min.y);
        go.transform.position += Vector3.up * (GroundY - bottom);
    }

    // Punto de la pantalla (viewport) proyectado al plano horizontal y. La cámara de Game mira hacia abajo, así que siempre corta.
    static Vector3 ScreenToGround(Camera cam, float u, float v, float y)
    {
        var ray = cam.ViewportPointToRay(new Vector3(u, v, 0f));
        new Plane(Vector3.up, new Vector3(0f, y, 0f)).Raycast(ray, out float dist);
        return ray.GetPoint(dist);
    }

    /// <summary>Una captura por escenario, con el ambiente del primer capítulo que lo usa.</summary>
    static bool RenderPreviews()
    {
        if (!Run(rebuild: false)) return false;
        var set = AssetDatabase.LoadAssetAtPath<ScenarioSet>(SetPath);
        var atmospheres = AssetDatabase.LoadAssetAtPath<AtmosphereSet>("Assets/Resources/AtmosphereSet.asset");
        int perChapter = atmospheres != null ? atmospheres.levelsPerChapter : 25;
        Directory.CreateDirectory(PreviewDir);

        for (int s = 0; s < set.scenarios.Count; s++)
        {
            int chapter = set.chapterScenario.IndexOf(s);
            if (chapter < 0) continue; // escenario sin capítulo asignado
            int position = chapter * perChapter + 1;
            EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single);
            AtmosphereDirector.Apply(null, position);
            ScenarioDirector.Apply(position);
            AtmosphereSetup.Capture(Camera.main,$"{PreviewDir}/{s}_{set.scenarios[s].name}.png");
        }
        EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single); // reabrir sin guardar
        Debug.Log($"[ScenarioSetup] Previews en {Path.GetFullPath(PreviewDir)}");
        return true;
    }
}
