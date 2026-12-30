# Twin Spirit

One warrior, two spirits: a samurai in a 16-bit sunset, a ninja in an 8-bit night. Tab changes who you are at any time (2.5 s between changes).

    pip install -r requirements.txt
    python main.py

| Action | Keyboard | Gamepad (Xbox layout) |
| --- | --- | --- |
| Move, climb, crouch | Arrows / WASD (ZQSD works too) | Left stick / D-pad |
| Jump | Space | A |
| Attack: shuriken, stab / katana | J or X | X |
| Defend: smoke bomb / guard, parry | K or C | RB / LB |
| Tech: hook / dash | L, V or Shift | B |
| Change spirit | Tab | Y |
| Pause, sound, fullscreen | P or Esc, M, F11 | Start |

Pick a level on the title screen with left and right; all four are open.

| Level | What is new | Boss |
| --- | --- | --- |
| Castle of the Gate | Duels, archers, lanterns | Lord Kurogane |
| Harbour of Shields | Shield bearers (dash breaks them), ropes to cut, pockets to pick | Oyuki the Heron |
| Monastery of Snow | Ice too thin for armour, wind too strong for a ninja | The Blind Abbot |
| The Shogun's Tower | Fire, and everything before it | The Twin Shogun |

## Code

- `twin/level.py`: the four levels: maps, enemies, hints and goals. `twin/game.py`: simulation and tuning, no drawing.
- `twin/art.py`, `twin/pixel.py`: art. `twin/sound.py`: effects and music. `twin/app.py`: window, input, screens.
- `check.py`: bots that finish every level as only one class (`python check.py ninja 3` for one), plus `rules` and `fuzz`. Run it after changing the level or tuning.

Best times are kept in `save.json`.

## Build the exe

    pip install pyinstaller
    python -m PyInstaller --onefile --windowed --name TwinSpirit --icon icon.ico --distpath . main.py
