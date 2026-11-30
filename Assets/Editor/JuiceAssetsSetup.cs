using UnityEditor;
using UnityEngine;

/// <summary>
/// Crea/completa Assets/Resources/JuiceAssets.asset con los efectos del juice de
/// combate (2026-11-30). Idempotente: solo llena lo que esté vacío, así un ajuste
/// hecho a mano en el inspector (otro prefab, otra escala) no se pisa.
/// Headless: Unity -batchmode -quit -executeMethod JuiceAssetsSetup.RunHeadless
/// </summary>
public static class JuiceAssetsSetup
{
    const string AssetPath = "Assets/Resources/JuiceAssets.asset";
    const string HitPath = "Assets/Hovl Studio/Magic effects pack/Prefabs/Hits and explosions/Stones hit.prefab";
    const string DeathPath = "Assets/Hovl Studio/Magic effects pack/Prefabs/Hits and explosions/Explosion.prefab";
    const string CoinPath = "Assets/Prefabs/PirateCoin.prefab";
    const string HighlightPath = "Assets/Hovl Studio/Magic effects pack/Prefabs/Magic shields/Magic shield yellow.prefab";

    [MenuItem("Dev/Setup Juice Assets")]
    static void RunFromMenu()
    {
        if (Run()) Selection.activeObject = AssetDatabase.LoadAssetAtPath<JuiceAssets>(AssetPath);
    }

    public static void RunHeadless() => EditorApplication.Exit(Run() ? 0 : 1);

    // false (con error en consola) si falta algún prefab: el asset queda incompleto
    static bool Run()
    {
        var assets = AssetDatabase.LoadAssetAtPath<JuiceAssets>(AssetPath);
        if (assets == null)
        {
            assets = ScriptableObject.CreateInstance<JuiceAssets>();
            AssetDatabase.CreateAsset(assets, AssetPath);
        }

        bool ok = true;
        if (assets.hitEffect == null) ok &= Assign(ref assets.hitEffect, HitPath);
        if (assets.deathEffect == null) ok &= Assign(ref assets.deathEffect, DeathPath);
        if (assets.coinPrefab == null) ok &= Assign(ref assets.coinPrefab, CoinPath);
        if (assets.tutorialHighlight == null) ok &= Assign(ref assets.tutorialHighlight, HighlightPath);

        EditorUtility.SetDirty(assets);
        AssetDatabase.SaveAssets();
        Debug.Log($"[JuiceAssetsSetup] {AssetPath}: hit={assets.hitEffect?.name}, death={assets.deathEffect?.name}, coin={assets.coinPrefab?.name}, highlight={assets.tutorialHighlight?.name}");
        return ok;
    }

    static bool Assign(ref GameObject field, string path)
    {
        field = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (field != null) return true;
        Debug.LogError($"[JuiceAssetsSetup] No se encontró el prefab {path} (¿se movió o borró el pack?).");
        return false;
    }
}
