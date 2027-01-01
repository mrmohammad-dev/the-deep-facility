# Architecture

Godot 4.7, typed GDScript, GL Compatibility renderer (chosen for mid-range Android). Scripts refer
to each other through `const X = preload(...)`; there are no global `class_name` declarations.

## Autoloads

Listed in load order.

| Name | Job |
|---|---|
| `Events` | Signal bus. Systems talk through it and do not hold each other. |
| `Settings` | Player preferences in `user://settings.cfg` |
| `Loc` | Loads the JSON string tables into Godot's translation server |
| `InputSetup` | Creates the input actions in code (physical keys, so WASD works on any layout) |
| `Narrative` | Read-only dialogue, documents, recordings, items, events and endings |
| `GameState` | Everything that belongs to one playthrough and is saved |
| `SaveSystem` | Autosave (also the checkpoint) and 3 manual slots, as versioned JSON |
| `AudioDirector` | Music and ambience cross-fades, sound effects, voices |
| `SceneRouter` | Fades between scenes and rooms |

## How a moment of play flows

1. The player uses an `Interactable` (door, pickup, paper, terminal, hiding place, lever) or walks
   into a `TriggerZone`.
2. It emits a signal on `Events`.
3. `StoryDirector` looks in `data/chapters/story.json` for events that match and whose conditions
   hold, and runs their steps one at a time: dialogue, objective, sound, encounter, ending and so on.
4. `scripts/main/game.gd` carries out what needs the screen: rooms, menus, puzzles, encounters.

A story event looks like this:

```json
{"id": "card_used", "on": "interacted", "ref": "entrance_reader", "once": true,
 "if": {"items": ["card_jonah"]},
 "do": [{"flag": "gate_opened"}, {"say": "card_accepted"}]}
```

`on` is the kind of happening, `ref` what it happened to, and `if` may list `flags`, `not_flags`,
`items` and `documents`.

Puzzle answers and the creature's senses are pure functions (`scripts/puzzles/puzzle_logic.gd`,
`scripts/ai/creature_brain.gd`), so they can be tested without a scene.

## Changing content

| To change | Edit | Then run |
|---|---|---|
| Room layout, doors, things in rooms | `tools/build_levels.py` (it overwrites the room scenes) | `python3 tools/build_levels.py` |
| Story order | `data/chapters/story.json` | `python3 tools/simulate.py` |
| Words | `data/dialogue/`, `data/documents/`, `data/localization/` | `python3 tools/make_script_doc.py` |
| Art | `tools/art/*.py` (needs numpy, SciPy, Pillow) | the script you changed |
| Walls, openings, backdrops, foregrounds, glows | `tools/art/atmosphere.py` | the same, then the level builder |
| Sound | `tools/audio/make_audio.py` (needs numpy, SciPy, ffmpeg) | the same |

Finish with `python3 tools/check_project.py`.

## How a room is layered

From far to near: a painted distance seen through openings in the wall, the wall, things and
figures, then mist, drifting motes and a dark foreground that scrolls a little faster. Figures and
props catch a line of coloured light on their edges (`shaders/rim.gdshader`). Godot lights one item
with at most 16 lamps, so keep a room's lamps, glints, torch and creature within that.

## Testing

Three layers, from cheapest to most real:

1. **`tools/check_project.py`** reads scripts, scenes and data without Godot and looks for broken
   paths, unknown names, missing strings and story references. It is not a compiler.
2. **`tools/simulate.py`** plays the story rules on paper to find unreachable content and dead ends.
3. **`tests/`** runs inside Godot:
   `godot --headless --path . res://tests/test_runner.tscn` (add `-- --only=movement` for one suite).

| Suite | Covers |
|---|---|
| `test_project` | Every script compiles, scenes and assets load, data and translations line up |
| `test_rules` | Inventory, locks, story events, puzzle answers, creature senses |
| `test_movement` | Walking, running, crouching and the collision shapes of the rooms |
| `test_interactions` | Doors, pickups, papers, terminals, hiding, triggers |
| `test_input` | Keyboard, gamepad and touch reach the same actions |
| `test_save` | Slots, damaged files, settings |
| `test_ui` | Menus, journal, documents, dialogue, recordings, epilogues |
| `test_playthrough` | From the first line to all three endings in the real game scene |

The playthrough moves Elias straight to each thing, so it checks logic and wiring, not whether the
game is pleasant to play. That needs a person.

## Known limits

- Story text is written in English in `data/dialogue/` and `data/documents/`; the Persian is in `data/localization/story_fa.json`, and `tools/check_project.py` checks that no line is missing.
- Voices are synthetic murmur, not recorded speech.
- Nothing has been profiled on a real device. The Quality setting (Low) turns off post-processing,
  particles, the foreground, mist and lamp glows.
