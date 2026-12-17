# Cannons — checklist Google Play (revisado 2026-12-16)

Package `com.drixwave.cannons`. Textos de ficha: `docs/store/listing.md`. ✅ listo · ❌ falta · ❓ decide/verifica Alejandro.

## Ficha
- ✅ Icono 512: `docs/store/graphics/icon_512.png` 512x512, opaco (alfa mínimo 255). Es PNG 24-bit (RGB); Play pide 32-bit → subir `icon_512_32bit.png` (mismo dibujo, RGBA opaco, creado 2026-12-16).
- ✅ Feature graphic: `docs/store/graphics/feature_1024x500.png` 1024x500, opaco.
- ❌ Capturas teléfono (≥2, horizontal 16:9, 1920x1080 sirve): no hay ninguna en `docs/store/graphics/`.
- ✅ Descripción corta ≤80 y larga, EN + ES: `listing.md`.
- ✅ Título ≤30: "Cannons: Pirate Defense" / "Cannons: Defensa Pirata".
- ❓ Categoría: Strategy (o Puzzle), según `listing.md`.

## Icono en el APK/AAB
- ✅ Icono por defecto: `Assets/UI/iconApp.png` 1024x1024 (Player Settings, Default Icon).
- ❌ Adaptive icon Android (foreground/background 432): slots vacíos en `ProjectSettings.asset` (`m_BuildTargetPlatformIcons` Android, kind 2). Sin él, Android 8+ muestra el icono legacy achicado dentro de un círculo blanco. No hecho: espera el sí de Alejandro (sale de `iconApp.png`).
- ❌ Iconos legacy/round Android: también vacíos (cae al Default Icon; funciona, pero sin control por densidad).

## Políticas
- ❌ Política de privacidad pública: `docs/store/privacy.html` existe, pero `https://alejandrozumbado.github.io/cannons-build/privacy.html` da 404 (2026-12-16). Copiarla al repo `cannons-build` y pushear.
- ❓ Data safety: build Android no recoge datos (sin anuncios, sin cuentas, Unity Analytics/Connect apagado en `UnityConnectSettings.asset`; el SDK CrazyGames solo existe en WebGL). Respuesta esperada: "no recopila ni comparte datos". Llenar en Play Console.
- ❓ Clasificación IARC: cuestionario en Play Console (violencia caricaturesca leve: piratas caen; sin chat, sin compras).
- ❓ Público objetivo/familias: decidir rango de edad (si incluye <13, aplica la política de familias).

## Build y firma
- ✅ Package definitivo `com.drixwave.cannons` (ProjectSettings `applicationIdentifier`). No cambiar nunca tras publicar.
- ✅ Target SDK 36, min 25, IL2CPP ARM64 (`ProjectSettings.asset`).
- ✅ versionCode 1 / versionName 1.0.0. Subir `AndroidBundleVersionCode` en cada subida.
- ❌ Keystore/upload key: no existe (no hay `*.keystore`/`*.jks` de Cannons; variables `CANNONS_KEYSTORE_*` sin definir). Crearla Alejandro, fuera del repo, con backup.
- ❌ AAB firmado: nunca generado (`Builds/Cannons Android/` solo tiene el APK debug). Comando: `Dev > Build Android AAB (Play Store)` o `-executeMethod PlatformBuilds.BuildAndroidAab` con las 4 variables puestas.
- ❓ Play App Signing: recomendado (Google guarda la clave de firma; la tuya es solo upload key).
- ❓ `Assets/Resources/TestLevels.asset` vacío antes del build de tienda (Resources siempre viaja).

## Monetización / cuenta
- ✅ Sin anuncios ni IAP (ninguna referencia en `Assets/Scripts` ni paquetes). En Play: "No contiene anuncios", app gratuita.
- ❓ Cuenta de desarrollador Play (Drixwave): ¿existe? ¿personal u organización?
- ❌ Prueba cerrada: si la cuenta es personal (creada después de 2023-11), 12 testers × 14 días seguidos antes de pedir producción. Ya decidido en CLAUDE.md (2026-10-01).

## Cerca de publicar
Falta: capturas, privacy online, keystore + AAB, adaptive icon (recomendado), y en Play Console: cuenta, Data safety, IARC, prueba cerrada 14 días.
