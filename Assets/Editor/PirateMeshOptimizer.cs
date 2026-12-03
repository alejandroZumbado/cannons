using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Aligera el pirata de Game (2026-12-02): reduce las mallas visibles con el generador de Mesh LOD de Unity
/// (conserva huesos, pesos y UV) y suelta las de piezas apagadas, que igual viajaban en el build (3.4 MB).
/// Por qué: cada pirata tenía 79 mil triángulos para verse de ~120 px; toda la isla tiene 80 mil.
/// Siempre parte de Pirate.FBX, así que se puede repetir con otro presupuesto. Vuelta atrás: revertir Piratelvl1.prefab en git.
/// Headless: -executeMethod PirateMeshOptimizer.RunHeadless
/// </summary>
public static class PirateMeshOptimizer
{
    const string PrefabPath = "Assets/Prefabs/Piratas/Piratas/Piratelvl1.prefab";
    const string SourcePath = "Assets/Pirate/Mesh/Pirate.FBX";
    const string OutputPath = "Assets/Pirate/Mesh/PirateLite.asset";

    // Triángulos máximos por pieza; las que no están acá usan DefaultBudget.
    const int DefaultBudget = 1200;
    static readonly Dictionary<string, int> Budget = new Dictionary<string, int>
    {
        { "Pirate_Cloth_Body_01", 3000 },
        { "Pirate_Head", 2200 },
        { "Pirate_Shoes", 1600 },
        { "Pirate_Beard", 3500 }, // mechones sueltos: con menos se le ven huecos
        { "Pirate_Eyes", 260 },
        { "Pirate_Ring_02", 400 },
    };

    [MenuItem("Dev/Optimize Pirate Mesh")]
    static void RunFromMenu() => Run();

    public static void RunHeadless() => EditorApplication.Exit(Run() ? 0 : 1);

    static bool Run()
    {
        var sources = AssetDatabase.LoadAllAssetsAtPath(SourcePath).OfType<Mesh>().ToDictionary(m => m.name);
        var root = PrefabUtility.LoadPrefabContents(PrefabPath);
        var output = AssetDatabase.LoadAllAssetsAtPath(OutputPath).OfType<Mesh>().ToDictionary(m => m.name);
        int before = 0, after = 0;
        bool ok = true;
        try
        {
            foreach (var renderer in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                // El nombre del objeto es el de su malla en el FBX.
                if (!sources.TryGetValue(renderer.name, out var source))
                {
                    Debug.LogWarning($"[PirateMesh] {renderer.name}: no hay malla con ese nombre en {SourcePath}; queda como está.");
                    continue;
                }
                if (!IsVisible(renderer))
                {
                    renderer.sharedMesh = null;
                    continue;
                }
                int budget = Budget.TryGetValue(renderer.name, out int b) ? b : DefaultBudget;
                var lite = Save(Reduce(source, budget), output);
                renderer.sharedMesh = lite;
                before += Triangles(source);
                after += Triangles(lite);
                Debug.Log($"[PirateMesh] {renderer.name}: {Triangles(source)} -> {Triangles(lite)} triángulos");
            }
            PrefabUtility.SaveAsPrefabAsset(root, PrefabPath, out ok);
        }
        finally { PrefabUtility.UnloadPrefabContents(root); }
        AssetDatabase.SaveAssets();
        Debug.Log($"[PirateMesh] Total visible: {before} -> {after} triángulos, guardado={ok}");
        return ok;
    }

    static bool IsVisible(Renderer r)
    {
        if (!r.enabled) return false;
        for (var t = r.transform; t != null; t = t.parent)
            if (!t.gameObject.activeSelf) return false;
        return true;
    }

    static int Triangles(Mesh m) => (int)m.GetIndexCount(0) / 3;

    // Primer nivel de detalle que entra en el presupuesto (cada nivel tiene ~la mitad de triángulos).
    static Mesh Reduce(Mesh source, int budget)
    {
        var work = Object.Instantiate(source);
        MeshLodUtility.GenerateMeshLods(work, -1);
        var range = work.GetLod(0, 0);
        for (int lod = 1; lod < work.lodCount && range.indexCount / 3 > budget; lod++) range = work.GetLod(0, lod);

        int[] indices;
        using (var data = Mesh.AcquireReadOnlyMeshData(work))
            indices = work.indexFormat == UnityEngine.Rendering.IndexFormat.UInt16
                ? data[0].GetIndexData<ushort>().Select(i => (int)i).ToArray()
                : data[0].GetIndexData<uint>().Select(i => (int)i).ToArray();
        var used = indices.Skip((int)range.indexStart).Take((int)range.indexCount).ToArray();
        var lite = Compact(source, used);
        Object.DestroyImmediate(work);
        return lite;
    }

    // Copia solo los vértices usados. bindposes intacto: el orden de huesos del renderer no cambia.
    static Mesh Compact(Mesh source, int[] triangles)
    {
        var map = new Dictionary<int, int>();
        var keep = new List<int>();
        var remapped = new int[triangles.Length];
        for (int i = 0; i < triangles.Length; i++)
        {
            if (!map.TryGetValue(triangles[i], out int index))
            {
                index = keep.Count;
                map[triangles[i]] = index;
                keep.Add(triangles[i]);
            }
            remapped[i] = index;
        }
        T[] Pick<T>(T[] all) => keep.Select(i => all[i]).ToArray();
        var mesh = new Mesh
        {
            name = source.name + "_Lite",
            vertices = Pick(source.vertices),
            normals = Pick(source.normals),
            tangents = Pick(source.tangents),
            uv = Pick(source.uv),
            boneWeights = Pick(source.boneWeights),
            bindposes = source.bindposes,
        };
        mesh.triangles = remapped;
        mesh.bounds = source.bounds;
        return mesh;
    }

    // Reusa la malla ya guardada (mismo id) para no romper referencias al repetir.
    static Mesh Save(Mesh mesh, Dictionary<string, Mesh> existing)
    {
        MeshUtility.SetMeshCompression(mesh, ModelImporterMeshCompression.Medium);
        if (existing.TryGetValue(mesh.name, out var old))
        {
            EditorUtility.CopySerialized(mesh, old);
            return old;
        }
        if (File.Exists(OutputPath)) AssetDatabase.AddObjectToAsset(mesh, OutputPath);
        else AssetDatabase.CreateAsset(mesh, OutputPath);
        return mesh;
    }
}
