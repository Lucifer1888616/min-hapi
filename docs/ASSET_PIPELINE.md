# Asset pipeline

`python3 tools/build_assets.py` rebuilds everything (about a minute on four cores).

## Sprites
1. `poses.py` defines ~60 poses as joint angles. All fighters share them, so throws work on anyone.
2. `rig.py` builds a skeleton from a fighter's proportions and hangs capsules and ellipsoids on it
   (body, clothing, hair, headgear, weapon, wings, tail, extra arms).
3. `render.py` renders that 3D figure orthographically at 2x, lights it, adds material texture and grain,
   and reduces it to 15 colours (9-bit, like the console) with ordered dithering.
4. `chargen.py` writes the SFF sprites, AIR animations with hitboxes taken from the joints, CNS states,
   CMD inputs and AI, and the SND file.

To add a fighter, add a `fighter(...)` entry to `fighters.py`. To redraw one with hand-made or
photographed art, replace the output of `render_pose`, keeping the pose names and sprite numbers.

## Fighters with their own model
Setting `hero` in a fighter's spec sends it to a dedicated module. `hero_minhapi.py` draws Min-Hapi with
her own body, crown, linen, collar and hand-placed pixel face, and moves her four extra arms per action.
It keeps the shared joints, so hitboxes still match. `poses`, `extra_poses` and `anims` in a spec give any
fighter its own stance, extra frames and replay order.

## Arenas, audio, menus
`stagegen.py` paints four parallax layers plus animated overlays per arena. `synth.py` is a two-operator
FM synthesiser and formant voice generator. `motifgen.py` and `font.py` build the menus, lifebars and fonts.

## Previewing
`python3 tools/build_assets.py --only kheper` rebuilds one fighter.
