# Cannons — página de itch.io (preparada 2026-12-23, la sube Alejandro)

Build: zip `E:\Users\Alejandro\Opal\Builds\Cannons_itch.zip` (`index.html` en la raíz). Sale de
`Dev > Build WebGL (itch.io)` (headless `-executeMethod WebGLBuildScript.BuildItchHeadless`) → carpeta
`Builds\Cannons_itch`, + `python scripts/zip_itch.py`. En itch.io el juego no tiene anuncios ni SDK de CrazyGames (SiteLock
deja pasar `itch.zone`/`itch.io`, `PortalSetup.OtherHosts`). Guarda el progreso en el navegador.
Probar en local con `localhost` (no `127.0.0.1`: SiteLock congela el juego en hosts no listados). Sin pagos: HTML5 en itch solo admite donaciones, y se dejan apagadas (decisión 12-23: cero gastos/papeleo).

## Crear proyecto (https://itch.io/game/new)
| Campo | Valor |
|---|---|
| Title | Cannons: Pirate Defense |
| Project URL | `cannons` (→ `https://<usuario>.itch.io/cannons`) |
| Short description or tagline | Drag, merge and fire: stop the pirates across 500 strategy levels. |
| Classification | Games |
| Kind of project | HTML |
| Release status | Released |
| Pricing | **No payments** |
| Uploads | `Cannons_itch.zip` → marcar **"This file will be played in the browser"** |
| Embed options | Viewport **1280 x 720**; marcar **Mobile friendly** (orientación **Landscape**), **Automatically start on page load** NO (el clic inicial desbloquea el sonido), **Fullscreen button** sí, **Enable scrollbars** no |
| Frame options | "SharedArrayBuffer support" NO (el build no usa hilos) |
| Genre | Strategy |
| Tags | `tower-defense`, `merge`, `pirates`, `strategy`, `puzzle`, `casual`, `2d`... (máx. 10): `tower-defense, merge, pirates, strategy, puzzle, casual, cannon, singleplayer, mouse, touch` |
| AI generation disclosure | Responder según el arte (icono/menú hechos con IA: **Yes**, "Graphics"). Decide Alejandro |
| App store links | Google Play cuando esté publicado |
| Custom noun | (vacío) |
| Community | Comments |
| Visibility | **Draft** para probar; luego **Public** |
| Cover image | `docs/store/graphics/itch/cover_630x500.png` |
| Screenshots | `docs/store/graphics/itch/shot_1..5_*.png` (1280x720, UI en inglés: niveles 480/130/280, tutorial del nivel 1, victoria) |
| Languages | English, Spanish |
| Inputs | Mouse, Touchscreen |
| Accessibility | (ninguna marcada) |
| Average session | A few minutes |

## Description (pegar en "Description")
Pirates march up five columns and only your cannons stand between them and the shore.

Every round you get a new cannon. Place it in the right column, move it when the threat switches sides, or merge it with another to stack their power. The toughest pirates only fall if you prepared the merge in time.

- 500 play-tested levels with a difficulty curve in arcs: breather, climb and a final peak.
- 20 chapters from sunrise to stormy nights: harbour, market, cannon foundry, rum distillery, tavern, the pirate fleet, the armory and treasure island.
- Short sessions: a level takes a couple of minutes.
- Easy to learn, hard to master: drag and drop with the mouse or one finger.
- Passwords to jump to any unlocked level.
- No ads, no sign-up. Your progress is saved in your browser.
- English and Spanish.

**Controls:** drag the new cannon from the barrel onto a column. Drop it on another cannon to merge (damage adds up). Drag a placed cannon to move it to another column. Esc = pause.

Made by Drixwave.

## Qué le toca a Alejandro
1. Cuenta itch.io (gratis) si no existe: https://itch.io/register
2. https://itch.io/game/new → llenar con la tabla de arriba, subir el zip, la portada y las capturas.
3. Guardar como **Draft**, abrir la página y probar: carga, jugar un nivel, ganar/perder, recargar y ver que sigue el progreso.
4. Pasar a **Public**. No hace falta perfil de pagos ni entrevista fiscal (No payments).
