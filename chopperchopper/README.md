# Chopper Rescue

A side-scrolling helicopter rescue game in pygame, with switchable 8-bit and 16-bit graphics and sound.

    pip install -r requirements.txt
    python main.py

Shoot a prison open, land beside the hostages, fly them to a pad with a red cross tent. Meeting the quota brings out the boss; destroy it to win.

| Action | Keyboard | Gamepad (Xbox layout) |
| --- | --- | --- |
| Fly | Arrows / WASD (ZQSD works too) | Left stick / D-pad |
| Gun (auto-aims, holds your facing) | Space / J | A |
| Missile or rocket salvo | X / K | X / RB |
| Bomb | C / L | B / LB |
| 8-bit / 16-bit | Tab, any time | Back, in menus |
| Pause, sound, fullscreen | P or Esc, M, F11 | Start |

## Code

- `chopper/data.py`: choppers, threats, missions, difficulty. Start here to tune the game.
- `chopper/game.py`: simulation, no drawing. `chopper/world.py`: terrain.
- `chopper/pixel.py`: palettes, dithering, font, sprite finishing. `chopper/sprites.py`, `chopper/scenery.py`: art.
- `chopper/sound.py`: synthesised effects and music. `chopper/app.py`: window, input, menus, rendering.

Progress is kept in `save.json`; delete it to start over.

The earlier browser version is still here: open `index.html` (code in `js/`).
