# Worlds Collide

A 16-bit one-on-one fighting game. The pilot from *Chopper Rescue*, the 8-bit ninja and the 16-bit samurai from *Twin Spirit*, ten more fighters, and the thing that glued their worlds together.

    pip install -r requirements.txt
    python main.py

## Ways to play

| | |
|---|---|
| Story | Fourteen chapters with dialogue and special rules. In the last one, down + throw changes between Ren and Kage |
| Arcade | Six fighters, then Glitch. Score points; a continue costs your score. Each fighter has an ending |
| Survival | One health bar against an endless line. You recover 35% after each win |
| Time attack | Six opponents, one round each, on the clock. Best time kept per fighter |
| Team battle | Three against three; the winner stays on and recovers 20% |
| Combo trials | Fifteen for each fighter except Glitch, on three levels. Basic: the signature strings, one from the air, one showpiece. Advanced: longer routes into specials and supers. Expert: links, juggles and jumps in the middle of a combo, with strict timing. Tab changes level on the select screen and plays a demonstration in a trial; Esc changes trial or level |
| Two players, Practice, Watch | |

Progress and records are kept in `save.json`, next to the exe (or next to `main.py`).

## Controls

| | One player | Two players: 1P | Two players: 2P |
|---|---|---|---|
| Move | WASD or arrows | WASD | arrows |
| Light, Heavy, Special | J, K, L | F, G, H | J, K, L |
| Super (needs a full bar) | I | T | I |
| Throw | U | R | U |

On an AZERTY keyboard WASD is ZQSD (same places). Gamepads: A light, B heavy, Y special, RB super, LB throw.

- **Guard**: hold back. Low attacks need down-back, jumping attacks need standing guard.
- **Special** changes with the direction held: none, forward or down. The classic motions work too, with a light or heavy attack, and hit 15% harder.
- **Combos**: every fighter has three signature strings of their own (list below, and in the pause menu under Combos). Press the next button as each blow lands. Specials and the super can follow any step except a throw or a launcher. Away from the strings, light goes into heavy into special into super.
- **Throw** beats guard. Press throw as you are grabbed to escape.
- Tap forward or back twice to dash. Esc pauses and shows your fighter's specials. M mutes, F11 is full screen. In Practice, Tab changes what the opponent does.

## Fighters

| | Neutral | Forward | Down | Super |
|---|---|---|---|---|
| Ace, rescue pilot | Signal Flare | Rotor Kick | Winch Line (reels you in) | Air Support |
| Kage, 8-bit ninja | Shuriken (also in the air) | Shadow Dash | Smoke Step | Six Shadows |
| Ren, samurai | Crescent | Iai Step | Still Water (counter) | Moonlight |
| Oyuki, the Heron | Feather Fan | Heron Dive (also in the air) | Rising Wing | White Night |
| Tetsu, swordsmith | Anvil Quake (low) | Bull Rush (absorbs a hit) | Furnace Drop (throw) | Meltdown |
| Volk, the Commander | Grenade | Tank Charge | Land Mine (stays on the floor) | Barrage |
| Shogun | Marching Fire | Impale | Tower Wind (hits upwards) | Last Command |
| Zuri, street dancer | Cartwheel (through attacks) | Half Moon (guard standing) | Handstand Spin | Carnival |
| Coin-Op, arcade cabinet | Cathode Ray | Pinball | Falling Block (guard standing) | Insert Coin |
| Duke, heavyweight boxer | Gazelle Hook | Slip and Rip (through attacks) | Rising Bell (hits upwards) | Ten Count |
| Corvo, plague doctor | Vial (leaves a cloud) | Crow Call | Miasma Step (retreats behind a cloud) | Murder of Crows |
| Safira, djinn | Dust Devil | Mirage (through attacks) | Grasping Smoke (rises under you) | Three Wishes |
| Brine, deep-sea diver | Riptide | Keelhaul (absorbs a hit) | Bubble Trap (holds you) | The Big One |
| Glitch | changes into the others | | | |

## Code

`styles.py` archetypes, the points budget and the signature strings. `roster.py` poses, frame data, specials. `fight.py` the rules, no drawing. `modes.py` the story and the basic trials. `combos.py` the advanced and expert trials. `cpu.py` the opponent, which plays through the same inputs as you, and the combo demonstrator. `rig.py` skeletons to sprites. `ninja.py` Kage, drawn as chunky pixel art. `faces.py` front views for the select screen. `stage.py` arenas and the perspective floor. `light.py` glows, rim light, shadows, water and reflections. `view.py` fight drawing. `app.py` window and menus. `sound.py` synthesised sound. All art and sound is made in code; there are no asset files.

    python check.py                  rules, combo trials, random play, and computer-against-computer balance
    python shots.py sheet.png        every fighter's key poses on one image

Build the exe (needs `pip install pyinstaller`):

    python -m PyInstaller --onefile --windowed --name WorldsCollide --icon icon.ico --distpath . main.py

Before each fight in Story, Arcade, Survival, Time attack and Team battle (and from the second match with two players) a screen announces the opponent and how far you are. It moves on by itself after four seconds; Enter skips it, Esc leaves.

## Fighting styles

Everybody spends the same 22 points on health, strength, mobility and range. J is light, K heavy, U throw.

| Fighter | Archetype | Health | Strength | Mobility | Range | Signature strings |
|---|---|---|---|---|---|---|
| Ace | All-rounder | 6 | 5 | 6 | 5 | Pre-flight check: J, J, K<br>Low pass: down + J, K, forward + K<br>Hoist away: K, forward + K |
| Kage | Assassin | 3 | 5 | 9 | 5 | Five squares: J, J, J, J, K<br>Through and behind: J, forward + J, K<br>Under the floor: down + J, J, down + K |
| Ren | Duelist | 4 | 7 | 4 | 7 | Three moons: J, K, K<br>Reed cutter: down + J, forward + K<br>Falling leaf: K, down + K, forward + K |
| Oyuki | Aerialist | 5 | 4 | 8 | 5 | Take wing: J, up + K<br>Twin fans: K, J, J, up + K<br>Skimming the ice: down + J, down + J, forward + J, K |
| Tetsu | Grappler | 9 | 9 | 2 | 2 | Tongs: J, U<br>Hammer and anvil: J, K, U<br>Bellows: down + J, forward + J, forward + U |
| Volk | Trapper | 6 | 5 | 4 | 7 | Fall back: J, back + K<br>Boot drill: K, K, back + K<br>Left a present: down + J, back + J, down + K |
| Shogun | Spacer | 7 | 6 | 1 | 8 | Keep your distance: J, forward + J, forward + K<br>Harvest: down + J, down + K, K<br>Raise the banner: K, back + K |
| Zuri | Mix-up | 5 | 5 | 8 | 4 | Guess high: J, K, J<br>Guess low: J, K, down + J<br>Samba step: K, forward + K, forward + K |
| Coin-Op | Zoner | 5 | 5 | 3 | 9 | High score: J, J, J, forward + K<br>Two credits: K, K<br>Tilt: down + J, K, J |
| Duke | Rushdown | 6 | 7 | 7 | 2 | Combination one: J, K, J, K<br>To the body: down + J, forward + J, forward + J, K<br>Off the ropes: K, J, J, forward + K |
| Corvo | Poisoner | 4 | 5 | 4 | 9 | Prescription: J, J, down + K<br>Bleed the patient: down + J, forward + J, K<br>Keep them in bed: K, back + J |
| Safira | Trickster | 3 | 3 | 8 | 8 | Now behind you: J, back + J, K<br>Handful of smoke: K, down + K<br>Seven veils: down + J, back + J, forward + J, back + K |
| Brine | Juggernaut | 10 | 6 | 2 | 4 | Man overboard: J, J, back + U<br>Heave, ho: K, up + K<br>Low tide: down + J, K, down + K |
