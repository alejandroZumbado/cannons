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

    /// <summary>
    /// Pieza en coordenadas de mundo de Game: se apoya sobre la altura y (arena 0.72, muelle 0.96) y gira yaw.
    /// Para escenarios armados como un lugar completo; baseAtPivot = respetar el pivote (modelos hechos en su lugar o que flotan);
    /// sways = se balancea en el agua; pirateSails = barco CatBorg con las velas de calavera izadas.
    /// </summary>
    struct Placed
    {
        public string prefab; public float x, y, z, yaw, scale; public bool baseAtPivot, sways, pirateSails;
        public Placed(string prefab, float x, float y, float z, float yaw, float scale, bool baseAtPivot = false)
        { this.prefab = prefab; this.x = x; this.y = y; this.z = z; this.yaw = yaw; this.scale = scale; this.baseAtPivot = baseAtPivot; sways = pirateSails = false; }
    }

    struct Layout
    {
        public string name; public string[] hideGroups; public Piece[] pieces; public Placed[] placed;
        public Rect[] clearings; // claros sin palmeras (x, z de mundo): con Arboles en hideGroups, las de afuera se vuelven a poner
    }

    // Modelos propios (Blender, fuente en ArtSource/): sin material propio, usan el de la paleta de CatBorg.
    const string Models = "Assets/Scenarios/Models/";
    const string PaletteMaterialPath = "Assets/Scenes/CatBorg Studio/3D Pirates Lowpoly Pack/Materials/M_Imphenzia_LowPollyStyle.mat";
    const string GlowMaterialPath = "Assets/Scenarios/Models/LanternGlow.mat";
    const string MoltenMaterialPath = "Assets/Scenarios/Models/MoltenGlow.mat";
    const float OnGround = float.NaN; // apoyar en la altura real del terreno en ese (x, z)
    const float Sand = 0.72f; // arena de la orilla derecha (medida; GroundY es la del centro de la isla)
    const float Deck = 0.96f; // cara de arriba del muelle: DECK_Y en ArtSource/harbour/harbour.py

    // Zonas libres en pantalla (preview 2026-12-02): la grilla ocupa u 0.2-0.65 / v 0.25-0.65 y el barril de
    // spawn u 0.4 / v 0.12 — nada ahí. Libres: arena abajo-der (u 0.68-0.80, v 0-0.25),
    // abajo-izq (u 0.03-0.3, v 0-0.25), fondo-izq (u 0.33, v 0.67). Los Banner_* de CatBorg son letreros de techo: van sobre una casa (así los usa su demo). Más a la derecha es mar: ahí solo piezas con floats.
    static readonly Layout[] Layouts =
    {
        new Layout
        {
            name = "Puerto",
            hideGroups = new[] { "Extras" }, // cofres de tesoro: se guardan para el capítulo final
            // Muelle de pescadores en la orilla derecha, entre la grilla y el barco grande.
            placed = new[]
            {
                new Placed(Models + "Harbour_Dock.obj", 0f, 0f, 0f, 0f, 1f, baseAtPivot: true),
                new Placed(CatBorg + "01_House_5.prefab", 0.4f, Deck, -2.4f, 180f, 0.28f),
                new Placed(CatBorg + "03_FishermanHouse_Banner_BigFish.prefab", 0.4f, 1.98f, -2.4f, 180f, 0.28f),
                new Placed(CatBorg + "03_FishermanHouse_FishermanStand_2.prefab", -0.75f, Deck, -2.75f, 90f, 0.22f),
                new Placed(CatBorg + "03_FishermanHouse_Bucket_Fishes.prefab", -0.85f, Deck, -2.2f, 20f, 0.28f),
                new Placed(CatBorg + "03_FishermanHouse_FishTrap.prefab", -2.75f, Deck, -2.1f, 40f, 0.3f),
                new Placed(CatBorg + "02_Market_Crate_1.prefab", -2.3f, Deck, -2.78f, 12f, 0.2f),
                new Placed(CatBorg + "02_Market_Crate_2.prefab", -0.35f, Deck, -1.98f, -18f, 0.2f),
                new Placed(CatBorg + "03_FishermanHouse_FishermanStand_3.prefab", -3.95f, 0.66f, -2.2f, 65f, 0.24f),
                new Placed(Models + "Harbour_Lantern.obj", -2.9f, Deck, -2.95f, 90f, 1f, baseAtPivot: true),
                new Placed(Models + "Harbour_Lantern.obj", -1.0f, Deck, -2.95f, -90f, 1f, baseAtPivot: true),
                new Placed(Models + "Harbour_Pennants.obj", -2.9f, 2.15f, -2.95f, 0f, 1f, baseAtPivot: true),
                new Placed(Models + "Harbour_Rowboat.obj", -2.8f, 0.5f, -3.95f, 5f, 1f, baseAtPivot: true) { sways = true },
                new Placed(Models + "Harbour_Gull.obj", -2.26f, 1.165f, -3.09f, 195f, 1.35f, baseAtPivot: true),
                new Placed(Models + "Harbour_Gull.obj", -2.19f, 1.185f, -5.07f, -140f, 1.35f, baseAtPivot: true),
                // playa izquierda: bote varado
                new Placed(Models + "Harbour_Rowboat.obj", -3.85f, 0.83f, 5.0f, 55f, 1f, baseAtPivot: true),
                new Placed(CatBorg + "03_FishermanHouse_Bucket_Fishes.prefab", -3.95f, 0.77f, 4.2f, 0f, 0.28f),
            },
        },
        new Layout
        {
            name = "Mercado",
            hideGroups = new[] { "Extras", "Arboles" },
            clearings = new[] { new Rect(1.5f, -3.7f, 3.6f, 9.9f) }, // atrás de la grilla: ahí van los puestos
            // Calle de puestos detrás de la grilla + muelle de carga de piedra en la orilla derecha.
            placed = new[]
            {
                new Placed(Models + "Market_StallFruit.obj", 3.25f, OnGround, 3.9f, -78f, 1.1f, baseAtPivot: true),
                new Placed(Models + "Market_StallCloth.obj", 3.5f, OnGround, 2.2f, -86f, 1.1f, baseAtPivot: true),
                new Placed(Models + "Market_StallSpice.obj", 3.5f, OnGround, 0.5f, -94f, 1.1f, baseAtPivot: true),
                new Placed(Models + "Market_StallFruit.obj", 3.3f, OnGround, -1.2f, -102f, 1.1f, baseAtPivot: true),
                new Placed(CatBorg + "01_House_1.prefab", 5.3f, OnGround, 3.2f, 94f, 0.46f),
                new Placed(CatBorg + "01_House_3.prefab", 5.3f, OnGround, -0.3f, 86f, 0.46f),
                new Placed(Models + "Harbour_Pennants.obj", 3.1f, 2.35f, 3.0f, 90f, 1f, baseAtPivot: true),
                new Placed(Models + "Market_Quay.obj", 0f, 0f, 0f, 0f, 1f, baseAtPivot: true),
                new Placed(Models + "Market_Crane.obj", -1.0f, 0.93f, -2.75f, 60f, 1f, baseAtPivot: true),
                new Placed(CatBorg + "02_Market_Barrel_Stack_3.prefab", 0.1f, 0.93f, -2.4f, 100f, 0.25f),
                new Placed(CatBorg + "02_Market_Sack_Stack.prefab", -1.7f, 0.93f, -2.2f, 20f, 0.3f),
                new Placed(CatBorg + "02_Market_Crate_3.prefab", -0.5f, 0.93f, -2.05f, 8f, 0.24f),
                new Placed(CatBorg + "02_Market_Barrel_Single_Closed.prefab", -0.35f, 0.93f, -2.95f, 0f, 0.24f),
                new Placed(CatBorg + "02_Market_Sack_Single.prefab", -2.0f, 0.93f, -2.75f, 50f, 0.3f),
                new Placed(CatBorg + "02_Market_Crate_2.prefab", -2.7f, 1.17f, -2.22f, 22f, 0.16f),
                new Placed(CatBorg + "02_Market_Crate_1.prefab", -2.75f, 0.93f, -2.2f, -14f, 0.22f),
                new Placed(Models + "Harbour_Lantern.obj", -2.95f, 0.93f, -3.1f, 90f, 1f, baseAtPivot: true),
                new Placed(Models + "Market_Carpet.obj", -4.0f, OnGround, 4.55f, -80f, 1f, baseAtPivot: true),
                new Placed(Models + "Market_Parrot.obj", -1.35f, 1.13f, -3.24f, -60f, 1.4f, baseAtPivot: true),
            },
        },
        new Layout
        {
            name = "FabricaCanones",
            hideGroups = new[] { "Extras", "Arboles" },
            clearings = new[] { new Rect(1.5f, -3.7f, 3.6f, 9.9f) }, // atrás de la grilla: herrería, horno y carbonera
            // Fundición detrás de la grilla + patio de colada en la orilla derecha.
            // Sin cañones enteros de decor: se confundirían con los que el jugador arrastra (en los moldes solo va la silueta).
            placed = new[]
            {
                new Placed(Models + "Foundry_Smithy.obj", 3.45f, OnGround, 3.5f, -80f, 1.1f, baseAtPivot: true),
                new Placed(Models + "Foundry_Furnace.obj", 3.7f, OnGround, 1.3f, -90f, 1.1f, baseAtPivot: true),
                new Placed(Models + "Foundry_CoalBin.obj", 3.3f, OnGround, -0.9f, -100f, 1.1f, baseAtPivot: true),
                new Placed(CatBorg + "01_House_3.prefab", 5.3f, OnGround, -0.9f, 86f, 0.46f),
                new Placed(Models + "Foundry_Yard.obj", 0f, 0f, 0f, 0f, 1f, baseAtPivot: true),
                new Placed(Models + "Foundry_Casting.obj", 0f, 0f, 0f, 0f, 1f, baseAtPivot: true),
                new Placed(Models + "Harbour_Lantern.obj", -2.95f, 0.93f, -3.1f, 90f, 1f, baseAtPivot: true),
                new Placed(CatBorg + "04_CannonShop_CannonBall_Stack.prefab", -2.75f, 0.93f, -2.15f, 0f, 0.3f),
                new Placed(Models + "Foundry_OreCart.obj", -4.0f, OnGround, 4.5f, -80f, 1f, baseAtPivot: true),
                new Placed(Models + "Foundry_Anvil.obj", -3.8f, OnGround, -1.65f, -60f, 1f, baseAtPivot: true),
                new Placed(CatBorg + "04_CannonShop_CannonBalls_Crate.prefab", -4.3f, OnGround, -1.6f, 20f, 0.22f),
            },
        },
        new Layout
        {
            name = "Destileria",
            hideGroups = new[] { "Extras", "Arboles" },
            clearings = new[] { new Rect(1.5f, -3.7f, 3.6f, 9.9f) }, // atrás de la grilla: alambique, cubas y estante de barricas
            // Destilería de ron detrás de la grilla + muelle de carga de barricas en la orilla derecha. Modelos: ArtSource/distillery/distillery.py
            placed = new[]
            {
                new Placed(Models + "Distillery_StillHouse.obj", 3.5f, OnGround, 3.55f, -80f, 1.25f, baseAtPivot: true),
                new Placed(Models + "Distillery_Fermenters.obj", 3.7f, OnGround, 1.3f, -90f, 1.1f, baseAtPivot: true),
                new Placed(Models + "Distillery_CaskRack.obj", 3.3f, OnGround, -0.9f, -100f, 1.1f, baseAtPivot: true),
                new Placed(CatBorg + "01_House_3.prefab", 5.3f, OnGround, -0.9f, 86f, 0.46f),
                // letrero de techo (botella): va sobre la casa, como en la demo de CatBorg
                new Placed(CatBorg + "05_Destilery_Banner_Destilary.prefab", 5.3f, 1.95f, -0.9f, 86f, 0.3f),
                new Placed(Models + "Distillery_Wharf.obj", 0f, 0f, 0f, 0f, 1f, baseAtPivot: true),
                new Placed(Models + "Distillery_CaskStack.obj", -0.6f, 0.93f, -2.5f, -90f, 0.9f, baseAtPivot: true),
                new Placed(CatBorg + "05_Destilery_Rum_Crate_1.prefab", -2.4f, 0.93f, -2.2f, 15f, 0.2f),
                new Placed(CatBorg + "05_Destilery_Rum_Crate_2.prefab", -2.65f, 0.93f, -2.75f, -10f, 0.2f),
                new Placed(Models + "Harbour_Lantern.obj", -2.95f, 0.93f, -3.1f, 90f, 1f, baseAtPivot: true),
                new Placed(Models + "Distillery_CaneCart.obj", -3.7f, OnGround, 4.2f, -80f, 1f, baseAtPivot: true),
                new Placed(Models + "Distillery_Tasting.obj", -3.8f, OnGround, -1.65f, -60f, 1f, baseAtPivot: true),
            },
        },
        new Layout
        {
            name = "Taberna",
            hideGroups = new[] { "Extras", "Arboles" },
            clearings = new[] { new Rect(1.5f, -3.7f, 3.6f, 9.9f) }, // atrás de la grilla: barra, fogón y mesas con sombrilla
            // Taberna al aire libre detrás de la grilla + terraza con guirnalda de faroles en el muelle. Modelos: ArtSource/tavern/tavern.py
            placed = new[]
            {
                new Placed(Models + "Tavern_Bar.obj", 3.5f, OnGround, 3.55f, -80f, 1.25f, baseAtPivot: true),
                new Placed(Models + "Tavern_Hearth.obj", 3.7f, OnGround, 1.3f, -90f, 1.1f, baseAtPivot: true),
                new Placed(CatBorg + "07_Tavern_UmbrelaTable_1.prefab", 3.4f, OnGround, -0.35f, -90f, 0.3f),
                new Placed(CatBorg + "07_Tavern_UmbrelaTable_2.prefab", 3.2f, OnGround, -1.55f, -70f, 0.3f),
                new Placed(CatBorg + "01_House_3.prefab", 5.3f, OnGround, -0.9f, 86f, 0.46f),
                // letrero de techo (jarra): va sobre la casa, como en la demo de CatBorg
                new Placed(CatBorg + "07_Tavern_Banner.prefab", 5.3f, 1.95f, -0.9f, 86f, 0.3f),
                new Placed(Models + "Tavern_Terrace.obj", 0f, 0f, 0f, 0f, 1f, baseAtPivot: true),
                new Placed(Models + "Tavern_Feast.obj", -3.7f, OnGround, 4.2f, -80f, 1f, baseAtPivot: true),
                new Placed(Models + "Tavern_Dice.obj", -3.8f, OnGround, -1.65f, -60f, 1f, baseAtPivot: true),
            },
        },
        new Layout
        {
            name = "FlotaEnemiga",
            // Los barcos del decor base dejan lugar a la flota. Quedan el bote y "Break Ship": sobre ese naufragio crecen las palmeras de la izquierda.
            hideGroups = new[] { "Extras", "Arboles", "Barcos/Ship(Whiite)01", "Barcos/Ship(Whiite)02", "Barcos/Ship(Whiite)03", "Barcos/Ship(Red)02" },
            clearings = new[]
            {
                new Rect(1.5f, -3.7f, 3.6f, 9.9f), // atrás de la grilla: campamento de desembarco
                new Rect(1.5f, -9f, 7.5f, 4.8f),   // orilla derecha: tapaban la calavera del buque insignia
            },
            // La flota pirata desembarcó: barcos con velas de calavera, campamento con empalizada y muelle de pólvora.
            // Modelos: ArtSource/fleet/fleet.py. Sin cañones de decor (se confundirían con los del jugador).
            placed = new[]
            {
                new Placed(CatBorg + "99_Ship_L2.prefab", 6.4f, -0.12f, -6.6f, -62f, 0.82f, baseAtPivot: true) { sways = true, pirateSails = true },
                new Placed(CatBorg + "99_Ship_L1.prefab", 16f, -0.1f, -5.5f, -78f, 0.8f, baseAtPivot: true) { sways = true, pirateSails = true },
                new Placed(CatBorg + "99_Ship_L1.prefab", 12f, -0.2f, 11.5f, -122f, 1f, baseAtPivot: true) { sways = true, pirateSails = true },
                new Placed(CatBorg + "99_Ship_L2.prefab", 21f, -0.25f, 13f, -115f, 1.1f, baseAtPivot: true) { sways = true, pirateSails = true },
                new Placed(Models + "Fleet_CommandTent.obj", 3.5f, OnGround, 3.55f, -80f, 1.2f, baseAtPivot: true),
                new Placed(Models + "Fleet_SignalTower.obj", 3.8f, OnGround, 1.2f, -90f, 1f, baseAtPivot: true),
                new Placed(Models + "Fleet_ArmsRack.obj", 3.35f, OnGround, -0.9f, -98f, 1.05f, baseAtPivot: true),
                new Placed(Models + "Fleet_Palisade.obj", 4.95f, OnGround, 2.3f, -86f, 1f, baseAtPivot: true),
                new Placed(Models + "Fleet_Palisade.obj", 4.95f, OnGround, -0.3f, -92f, 1f, baseAtPivot: true),
                new Placed(Models + "Fleet_Palisade.obj", 4.65f, OnGround, -2.7f, -106f, 1f, baseAtPivot: true),
                new Placed(Models + "Fleet_WarBanner.obj", 2.75f, OnGround, 2.3f, -85f, 1f, baseAtPivot: true),
                new Placed(Models + "Fleet_WarBanner.obj", 2.75f, OnGround, 4.95f, -75f, 1f, baseAtPivot: true),
                new Placed(Models + "Fleet_Landing.obj", 0f, 0f, 0f, 0f, 1f, baseAtPivot: true),
                new Placed(Models + "Fleet_Longboat.obj", -2.4f, 0.5f, -4.35f, 12f, 1f, baseAtPivot: true) { sways = true },
                new Placed(Models + "Fleet_Longboat.obj", 1.2f, 0.5f, -5.7f, -50f, 1f, baseAtPivot: true) { sways = true },
                new Placed(Models + "Fleet_Longboat.obj", 5.2f, 0.5f, 9.0f, 215f, 1f, baseAtPivot: true) { sways = true },
                new Placed(Models + "Fleet_WarTable.obj", -3.5f, OnGround, 4.2f, -80f, 1f, baseAtPivot: true),
                new Placed(Models + "Fleet_Anchor.obj", -4.05f, OnGround, -1.2f, -78f, 1f, baseAtPivot: true),
            },
        },
        new Layout
        {
            name = "Armeria",
            hideGroups = new[] { "Extras", "Arboles", "Barcos/Ship(Whiite)02" }, // ese barco tapaba el muelle de tiro y las dianas
            clearings = new[] { new Rect(1.5f, -3.7f, 3.6f, 9.9f), new Rect(5f, -4.2f, 2.8f, 3f), new Rect(2f, -6f, 2f, 2f) }, // atrás de la grilla: taller, armero y polvorín
            // Armería: taller del armero y polvorín detrás de la grilla + muelle de tiro con dianas flotantes. Modelos: ArtSource/armory/armory.py
            placed = new[]
            {
                new Placed(Models + "Armory_Shop.obj", 3.5f, OnGround, 3.55f, -80f, 1.2f, baseAtPivot: true),
                new Placed(Models + "Armory_Rack.obj", 3.4f, OnGround, 1.15f, -90f, 1.05f, baseAtPivot: true),
                new Placed(Models + "Armory_Magazine.obj", 3.6f, OnGround, -1.1f, -100f, 1.1f, baseAtPivot: true),
                new Placed(CatBorg + "01_House_3.prefab", 6.4f, OnGround, -2f, 84f, 0.42f),
                // letrero de techo (mosquetes): va sobre la casa, como en la demo de CatBorg
                new Placed(CatBorg + "06_MusketShop_Banner.prefab", 6.4f, 1.85f, -2f, 84f, 0.4f),
                new Placed(Models + "Armory_Range.obj", 0f, 0f, 0f, 0f, 1f, baseAtPivot: true),
                new Placed(Models + "Armory_Crate.obj", 1.5f, OnGround, -2.75f, -75f, 1f, baseAtPivot: true),
                new Placed(Models + "Armory_Target.obj", -1.5f, 0.5f, -4.7f, -40f, 1f, baseAtPivot: true) { sways = true },
                new Placed(Models + "Armory_Target.obj", 2f, 0.5f, -5.6f, -48f, 1f, baseAtPivot: true) { sways = true },
                new Placed(Models + "Armory_Target.obj", 5.5f, 0.5f, -6.6f, -55f, 1f, baseAtPivot: true) { sways = true },
                new Placed(Models + "Armory_Workbench.obj", -3.6f, OnGround, 4.2f, -80f, 1f, baseAtPivot: true),
                new Placed(Models + "Armory_Grindstone.obj", -3.9f, OnGround, -1.6f, -65f, 1f, baseAtPivot: true),
            },
        },
        new Layout
        {
            name = "IslaTesoro",
            hideGroups = new[] { "Extras", "Arboles", "Barcos/Ship(Whiite)02" }, // ese barco tapaba la lancha del botín y las rocas
            clearings = new[] { new Rect(1.5f, -3.7f, 4.2f, 9.9f), new Rect(5f, -4.2f, 2.8f, 3f), new Rect(2f, -6f, 2f, 2f) }, // atrás de la grilla: altar, roca-calavera y naufragio
            // Final del viaje: la roca-calavera derrama oro, el altar del ídolo, un galeón naufragado con la bodega llena
            // y el muelle donde se pesa el botín. Modelos: ArtSource/treasure/treasure.py
            placed = new[]
            {
                new Placed(Models + "Treasure_Shrine.obj", 3.3f, OnGround, 4.1f, -74f, 1f, baseAtPivot: true),
                new Placed(Models + "Treasure_SkullRock.obj", 4.0f, OnGround, 1.2f, -88f, 1.05f, baseAtPivot: true),
                new Placed(Models + "Treasure_Wreck.obj", 3.3f, OnGround, -1.8f, -102f, 0.95f, baseAtPivot: true),
                new Placed(Models + "Treasure_Wharf.obj", 0f, 0f, 0f, 0f, 1f, baseAtPivot: true),
                new Placed(Models + "Treasure_Boat.obj", -1.5f, 0.45f, -4.3f, 12f, 1.1f, baseAtPivot: true) { sways = true },
                new Placed(Models + "Treasure_SeaStack.obj", 2.2f, 0.5f, -5.6f, -60f, 1.1f, baseAtPivot: true),
                new Placed(Models + "Treasure_Dig.obj", -3.6f, OnGround, 4.2f, -80f, 1f, baseAtPivot: true),
                new Placed(Models + "Treasure_Throne.obj", -4.15f, OnGround, -1.2f, -68f, 0.74f, baseAtPivot: true),
            },
        },
    };

    // Capítulo -> escenario (índice en Layouts + 1; 0 = Playa = decor base). Plan completo en INIT.md.
    static readonly int[] ChapterScenario = { 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 6, 7, 7, 7, 8 };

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
        set.commonDecor = OceanPrefab();
        set.chapterScenario = new List<int>(ChapterScenario);
        EditorUtility.SetDirty(set);
        AssetDatabase.SaveAssets();
        Debug.Log($"[ScenarioSetup] {SetPath}: {scenarios.Count} escenarios, {ChapterScenario.Length} capítulos mapeados, ok={ok}");
        return ok;
    }

    // Mar hasta el horizonte, mismo color que el mar de Ground.png y apenas más bajo para no pisarlo.
    static GameObject OceanPrefab()
    {
        const string path = PrefabDir + "/Ocean.prefab", matPath = PrefabDir + "/Ocean.mat";
        var existing = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (existing != null) return existing;
        var mat = new Material(Shader.Find("Standard")) { color = new Color32(102, 147, 225, 255) };
        mat.SetFloat("_Glossiness", 0f);
        AssetDatabase.CreateAsset(mat, matPath);
        var go = GameObject.CreatePrimitive(PrimitiveType.Plane);
        go.name = "Ocean";
        Object.DestroyImmediate(go.GetComponent<Collider>());
        go.transform.position = new Vector3(0f, 0.3f, 0f);
        go.transform.localScale = Vector3.one * 60f; // 600 x 600: la niebla la funde antes del borde
        var r = go.GetComponent<MeshRenderer>();
        r.sharedMaterial = mat;
        r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        var prefab = PrefabUtility.SaveAsPrefabAsset(go, path);
        Object.DestroyImmediate(go);
        return prefab;
    }

    static GameObject BuildPrefab(Layout layout, bool rebuild, ref bool ok)
    {
        string path = $"{PrefabDir}/Scenario_{layout.name}.prefab";
        var existing = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        string only = ArgValue("-scenario"); // rearmar uno solo: los demás quedan como están
        if (existing != null && (!rebuild || (only != null && only != layout.name))) return existing;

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
        var ground = AddGroundColliders();
        foreach (var p in layout.placed ?? new Placed[0]) ok &= AddPlaced(p, root.transform, layout.name, ground);
        if (layout.clearings != null) ReplantTrees(layout.clearings, root.transform);
        foreach (var p in layout.pieces ?? new Piece[0])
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
            if (!p.floats) RestOn(go, GroundY);
            // Decor puro: sin colliders, así nunca se roba un click del drag de cañones (ver gotcha de ReceiptCannon).
            foreach (var c in go.GetComponentsInChildren<Collider>()) Object.DestroyImmediate(c);
        }
        var prefab = PrefabUtility.SaveAsPrefabAsset(root, path);
        Object.DestroyImmediate(root);
        EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single); // descartar cambios de la escena
        return prefab;
    }

    // El terreno no tiene colliders: se agregan solo mientras se arma (la escena se reabre sin guardar).
    static List<Collider> AddGroundColliders()
    {
        var list = new List<Collider>();
        foreach (var filter in GameObject.Find("MapaNivel (decor)/Terreno").GetComponentsInChildren<MeshFilter>())
        {
            var c = filter.gameObject.AddComponent<MeshCollider>();
            c.sharedMesh = filter.sharedMesh;
            list.Add(c);
        }
        Physics.SyncTransforms();
        return list;
    }

    static float GroundHeight(List<Collider> ground, float x, float z)
    {
        float best = float.MinValue;
        var ray = new Ray(new Vector3(x, 50f, z), Vector3.down);
        foreach (var c in ground)
            if (c.Raycast(ray, out var hit, 100f)) best = Mathf.Max(best, hit.point.y);
        if (best > float.MinValue) return best;
        Debug.LogWarning($"[ScenarioSetup] No hay terreno en ({x}, {z}): se usa {GroundY}");
        return GroundY;
    }

    // Copia las palmeras del decor base que quedan fuera de los claros.
    static void ReplantTrees(Rect[] clearings, Transform root)
    {
        var trees = new GameObject("Arboles").transform;
        trees.SetParent(root, false);
        foreach (Transform tree in GameObject.Find("MapaNivel (decor)/Decoracion/Arboles").transform)
        {
            var pos = tree.position;
            if (System.Array.Exists(clearings, c => c.Contains(new Vector2(pos.x, pos.z)))) continue;
            var src = PrefabUtility.GetCorrespondingObjectFromOriginalSource(tree.gameObject);
            var copy = (GameObject)PrefabUtility.InstantiatePrefab(src, trees);
            copy.transform.SetPositionAndRotation(pos, tree.rotation);
            copy.transform.localScale = tree.lossyScale;
            foreach (var c in copy.GetComponentsInChildren<Collider>()) Object.DestroyImmediate(c);
        }
    }

    static bool AddPlaced(Placed p, Transform root, string layoutName, List<Collider> ground)
    {
        if (float.IsNaN(p.y)) p.y = GroundHeight(ground, p.x, p.z);
        if (p.prefab.EndsWith(".obj")) EnsureModelImport(p.prefab);
        var src = AssetDatabase.LoadAssetAtPath<GameObject>(p.prefab);
        if (src == null)
        {
            Debug.LogError($"[ScenarioSetup] '{layoutName}': no existe {p.prefab}");
            return false;
        }
        var go = (GameObject)PrefabUtility.InstantiatePrefab(src, root);
        go.transform.SetPositionAndRotation(new Vector3(p.x, p.y, p.z), Quaternion.Euler(0f, p.yaw, 0f));
        go.transform.localScale = Vector3.one * p.scale;
        if (!p.baseAtPivot) RestOn(go, p.y);
        if (p.prefab.StartsWith(Models)) DressOwnModel(go);
        if (p.pirateSails) RaisePirateSails(go);
        if (p.sways) AddSway(go, isShip: p.pirateSails);
        foreach (var c in go.GetComponentsInChildren<Collider>()) Object.DestroyImmediate(c); // nunca robar clicks del drag
        return true;
    }

    // El barco CatBorg trae tres juegos de velas (Brits, Clean, Pirates): quedan solo las de calavera.
    static void RaisePirateSails(GameObject ship)
    {
        PrefabUtility.UnpackPrefabInstance(ship, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction); // si no, no deja borrar hijos
        foreach (var t in ship.GetComponentsInChildren<Transform>(true))
        {
            if (t == null || !t.name.StartsWith("Seal_")) continue;
            if (t.name.Contains("Pirates")) t.gameObject.SetActive(true);
            else Object.DestroyImmediate(t.gameObject);
        }
    }

    static void AddSway(GameObject go, bool isShip)
    {
        var sway = go.AddComponent<DecorSway>();
        if (!isShip) return;
        // un barco grande se mece más lento y menos que un bote
        var so = new SerializedObject(sway);
        so.FindProperty("period").floatValue = 7.5f;
        so.FindProperty("rollDegrees").floatValue = 1.3f;
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    static void EnsureModelImport(string path)
    {
        if (!(AssetImporter.GetAtPath(path) is ModelImporter importer)) return; // el LoadAsset de después reporta el faltante
        if (importer.materialImportMode == ModelImporterMaterialImportMode.None) return;
        importer.materialImportMode = ModelImporterMaterialImportMode.None;
        importer.meshCompression = ModelImporterMeshCompression.Medium; // como WebSizeOptimizer
        importer.SaveAndReimport();
    }

    // Paleta para todo; las partes "Glow" (vidrio de farol) van con material brillante y una luz cálida chica.
    static void DressOwnModel(GameObject go)
    {
        var palette = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterialPath);
        foreach (var r in go.GetComponentsInChildren<MeshRenderer>())
        {
            bool glow = r.name.StartsWith("Glow");
            bool molten = r.name.StartsWith("GlowMolten"); // hierro fundido y brasas: más naranja que un farol
            r.sharedMaterial = !glow ? palette : molten
                ? GlowMaterial(MoltenMaterialPath, new Color(1f, 0.5f, 0.12f))
                : GlowMaterial(GlowMaterialPath, new Color(1f, 0.8f, 0.42f));
            if (!glow) continue;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var lightGo = new GameObject("LanternLight");
            lightGo.transform.SetParent(go.transform, false);
            lightGo.transform.position = r.bounds.center;
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = molten ? new Color(1f, 0.45f, 0.15f) : new Color(1f, 0.66f, 0.3f);
            light.range = 2.6f;
            light.intensity = 1.6f;
        }
    }

    static Material GlowMaterial(string path, Color color)
    {
        var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (mat != null) return mat;
        mat = new Material(Shader.Find("Unlit/Color")) { color = color };
        AssetDatabase.CreateAsset(mat, path);
        return mat;
    }

    // El pivote de varios modelos CatBorg no está en la base: sin esto flotan o se hunden.
    static void RestOn(GameObject go, float y)
    {
        var renderers = go.GetComponentsInChildren<Renderer>();
        if (renderers.Length == 0) return;
        float bottom = float.MaxValue;
        foreach (var r in renderers) bottom = Mathf.Min(bottom, r.bounds.min.y);
        go.transform.position += Vector3.up * (y - bottom);
    }

    // Punto de la pantalla (viewport) proyectado al plano horizontal y. La cámara de Game mira hacia abajo, así que siempre corta.
    static Vector3 ScreenToGround(Camera cam, float u, float v, float y)
    {
        var ray = cam.ViewportPointToRay(new Vector3(u, v, 0f));
        new Plane(Vector3.up, new Vector3(0f, y, 0f)).Raycast(ray, out float dist);
        return ray.GetPoint(dist);
    }

    static string ArgValue(string flag)
    {
        var args = System.Environment.GetCommandLineArgs();
        int i = System.Array.IndexOf(args, flag);
        return i >= 0 && i + 1 < args.Length ? args[i + 1] : null;
    }

    /// <summary>Capturas de cada escenario en todos los ambientes que le tocan + el pico. -scenario X = solo ese.</summary>
    static bool RenderPreviews()
    {
        if (!Run(rebuild: false)) return false;
        var set = AssetDatabase.LoadAssetAtPath<ScenarioSet>(SetPath);
        var atmospheres = AssetDatabase.LoadAssetAtPath<AtmosphereSet>("Assets/Resources/AtmosphereSet.asset");
        int perChapter = atmospheres != null ? atmospheres.levelsPerChapter : 25;
        string only = ArgValue("-scenario");
        Directory.CreateDirectory(PreviewDir);

        for (int chapter = 0; chapter < set.chapterScenario.Count; chapter++)
        {
            int s = set.chapterScenario[chapter];
            string name = set.scenarios[s].name;
            if (only != null ? only != name : s == 0 && chapter > 0) continue; // Playa: alcanza con una
            Shoot(false, chapter * perChapter + 1, $"{PreviewDir}/{s}_{name}_cap{chapter + 1}.png");
            if (set.chapterScenario.IndexOf(s) == chapter)
                Shoot(true, chapter * perChapter + 1, $"{PreviewDir}/{s}_{name}_pico.png");
        }
        EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single); // reabrir sin guardar
        Debug.Log($"[ScenarioSetup] Previews en {Path.GetFullPath(PreviewDir)}");
        return true;
    }

    static void Shoot(bool isPeak, int position, string path)
    {
        EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single);
        // crear el Level DESPUÉS de abrir la escena: OpenScene destruye los objetos sin guardar
        var level = ScriptableObject.CreateInstance<Level>();
        level.isHard = isPeak;
        AtmosphereDirector.Apply(level, position);
        ScenarioDirector.Apply(position);
        AtmosphereSetup.Capture(Camera.main, path);
    }

    /// <summary>Rearmar y capturar en un solo arranque de Unity: -executeMethod ScenarioSetup.RebuildAndRenderHeadless -scenario Puerto</summary>
    public static void RebuildAndRenderHeadless() => EditorApplication.Exit(Run(rebuild: true) && RenderPreviews() ? 0 : 1);
}
