#!/usr/bin/env python3
"""Writes the fourteen room scenes and data/rooms.json from one layout table.

Run after changing a layout:  python3 tools/build_levels.py
The .tscn files are ordinary Godot scenes and can also be edited in the editor,
but re-running this script overwrites them.
"""
from __future__ import annotations

import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROPS = json.load(open(os.path.join(ROOT, "assets", "props", "props.json"), encoding="utf-8"))

FLOOR = 648   # where feet are
STAND = 626   # bottom of things standing against the wall
WALL_H = 616

DEEP = "res://assets/environments/deep/"
FX = "res://assets/fx/"

# Half widths of the openings the art is painted for, and the wall kept beside each one.
BAY_HALF = {"s": 70, "m": 130, "l": 180}
BAY_EDGE = 100

# Where each wall opens onto the halls behind it: (wall art, [(centre x, size)]).
# tools/art/atmosphere.py paints a wall piece for every size used here, so after adding a size
# run that script again.
OPENINGS = {
    "security": ("security", [(1240, "m"), (1555, "s")]),
    "reception": ("reception", [(590, "m"), (965, "m")]),
    "offices": ("offices", [(380, "s"), (1060, "m"), (1500, "m"), (2470, "s")]),
    "labs": ("labs", [(760, "l"), (1420, "l"), (1985, "m"), (2500, "m")]),
    "archives": ("archive", [(560, "l"), (1200, "l"), (1800, "m")]),
    "medical": ("medical", [(720, "l"), (1640, "m"), (2060, "s")]),
    "storage": ("storage", [(660, "m"), (1460, "l"), (2070, "m"), (2660, "m")]),
    "tunnels": ("tunnel", [(700, "m"), (1650, "l"), (2420, "m"), (2900, "m")]),
    "power": ("power", [(400, "s"), (800, "l"), (1340, "m"), (2260, "s")]),
    "restricted": ("restricted", [(620, "s"), (1520, "s"), (2000, "s")]),
    "observation": ("observation", [(450, "l"), (1730, "l")]),
}

# The hall seen through those openings.
BEYOND = {"security": "vault", "reception": "atrium", "offices": "atrium", "labs": "tanks",
          "archives": "stacks", "medical": "ward", "storage": "warehouse", "tunnels": "cave",
          "power": "turbines", "restricted": "violet", "observation": "cavern"}

# The dark shapes that slide past in front of the player.
FRONT = {"entrance": "snow", "security": "tech", "reception": "hall", "offices": "hall",
         "study": "dusty", "labs": "tech", "archives": "dusty", "medical": "clinic",
         "storage": "heavy", "tunnels": "cave", "power": "heavy", "restricted": "tech",
         "observation": "tech", "containment": "cave"}

# The colour of the light from further in: edges of figures, glow round openings, mist, motes.
MOOD = {"entrance": (0.62, 0.78, 1.0), "security": (0.55, 0.76, 0.92), "reception": (1.0, 0.8, 0.56),
        "offices": (0.96, 0.8, 0.58), "study": (1.0, 0.76, 0.52), "labs": (0.5, 0.86, 0.84),
        "archives": (0.96, 0.74, 0.46), "medical": (0.62, 0.98, 0.86), "storage": (1.0, 0.7, 0.42),
        "tunnels": (0.46, 0.78, 0.9), "power": (1.0, 0.62, 0.36), "restricted": (0.74, 0.56, 1.0),
        "observation": (0.56, 0.86, 1.0), "containment": (0.66, 0.6, 1.0)}

# Things that lie flat, hang, or are too big to need a shadow at their feet.
NO_SHADOW = {"papers", "rubble", "cables", "pipes_low", "pipe_hanger", "snow_drift", "vent", "portal",
             "crystal_hang", "alcove_window", "alcove_door", "alcove_sun"}


class Raw(str):
    """Text to be written into the scene file as it is."""


def num(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return f"{v:g}" if isinstance(v, float) else str(v)


def value(v):
    if isinstance(v, Raw):
        return str(v)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return num(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(v, (list,)):
        return "PackedStringArray(" + ", ".join(value(x) for x in v) + ")"
    raise TypeError(v)


def v2(x, y):
    return Raw(f"Vector2({num(x)}, {num(y)})")


def color(rgb, a=1.0):
    return Raw("Color(%s, %s, %s, %s)" % (num(rgb[0]), num(rgb[1]), num(rgb[2]), num(a)))


def rect(x, y, w, h):
    return Raw(f"Rect2({num(x)}, {num(y)}, {num(w)}, {num(h)})")


class Room:
    def __init__(self, room_id, width, *, ambience, floor_kind, ambient, powered=None, music="",
                 low_zones=()):
        self.id = room_id
        self.width = width
        self.ext: dict[str, tuple[str, int]] = {}
        self.sub: dict[str, str] = {}
        self.lit_ambient = powered or ambient
        self.nodes: list[str] = []
        self.parents: set[str] = set()
        self.names: set[str] = set()
        self.data = {"width": width, "doors": [], "interactables": [], "zones": [], "spawns": {},
                     "anchors": {}, "blockers": []}
        props = {
            "script": self.res("Script", "res://scripts/environments/room.gd"),
            "room_id": room_id,
            "width": float(width),
            "ambience": ambience,
            "music": music,
            "floor_kind": floor_kind,
            "ambient_color": color(ambient),
            "powered_color": color(powered or ambient),
            "rim_color": color(MOOD[room_id]),
        }
        if low_zones:
            flat = ", ".join(f"{num(a)}, {num(b)}" for a, b in low_zones)
            props["low_zones"] = Raw(f"PackedVector2Array({flat})")
        self.nodes.append(self._block(f'[node name="{room_id}" type="Node2D"]', props))
        self.node("Ambient", "CanvasModulate", ".", {"color": color(ambient)})
        # solid ends of the room
        self.blocker("WallLeft", -30, 700, (60, 1000))
        self.blocker("WallRight", width + 30, 700, (60, 1000))

    # ------------------------------------------------------------ plumbing
    def res(self, kind, path):
        if path not in self.ext:
            full = os.path.join(ROOT, path.replace("res://", ""))
            if not os.path.exists(full):
                raise FileNotFoundError(path)
            self.ext[path] = (kind, len(self.ext) + 1)
        return Raw(f'ExtResource("{self.ext[path][1]}")')

    def tex(self, path):
        return self.res("Texture2D", path)

    def prop_tex(self, name):
        return self.tex(f"res://assets/props/{name}.png")

    def sub_resource(self, kind, key, props):
        """Declare a resource inside the scene once and return the reference to it."""
        if key not in self.sub:
            self.sub[key] = self._block(f'[sub_resource type="{kind}" id="{key}"]', props)
        return Raw(f'SubResource("{key}")')

    def shader(self, name):
        return self.res("Shader", f"res://shaders/{name}.gdshader")

    def material(self, name):
        """additive, additive_unshaded or unshaded."""
        return self.res("CanvasItemMaterial", f"{FX}{name}.tres")

    def rim(self):
        """A thin edge of the area's colour on whatever stands in it."""
        return self.sub_resource("ShaderMaterial", "rim", {
            "shader": self.shader("rim"), "shader_parameter/cool": color(MOOD[self.id], 0.8)})

    def boost(self):
        """Keeps painted distances at their own brightness under the room's dim light."""
        x, y, z = (round(1.0 / max(0.25, channel), 3) for channel in self.lit_ambient)
        return self.sub_resource("ShaderMaterial", "boost", {
            "shader": self.shader("unlit_boost"),
            "shader_parameter/boost": Raw(f"Vector3({num(x)}, {num(y)}, {num(z)})")})

    @staticmethod
    def _block(header, props):
        return "\n".join([header] + [f"{k} = {value(v)}" for k, v in props.items()])

    def unique(self, name):
        base = "".join(part.capitalize() for part in re.split(r"[^A-Za-z0-9]+", name) if part)
        candidate, n = base, 2
        while candidate in self.names:
            candidate, n = f"{base}{n}", n + 1
        self.names.add(candidate)
        return candidate

    def group(self, name):
        if name not in self.parents:
            self.parents.add(name)
            self.nodes.append(f'[node name="{name}" type="Node2D" parent="."]')
        return name

    def node(self, name, kind, parent, props, groups=None, unique=True):
        if unique:
            name = self.unique(name)
        extra = ""
        if groups:
            extra = " groups=[" + ", ".join(f'"{g}"' for g in groups) + "]"
        self.nodes.append(self._block(f'[node name="{name}" type="{kind}" parent="{parent}"{extra}]', props))
        return name

    def instance(self, scene, name, parent, props):
        ref = self.res("PackedScene", f"res://scenes/interactions/{scene}.tscn")
        name = self.unique(name)
        header = f'[node name="{name}" parent="{parent}" instance={ref}]'
        self.nodes.append(self._block(header, props))

    # ------------------------------------------------------------- scenery
    def tiled(self, name, path, x, y, w, h, z, parent=".", phase=0):
        self.node(name, "Sprite2D", parent, {
            "z_index": z, "texture_repeat": 2, "position": v2(x, y), "texture": self.tex(path),
            "centered": False, "region_enabled": True, "region_rect": rect(phase, 0, w, h)})

    def shell(self, wall, floor):
        """Wall with its openings, ceiling shadow above it and the floor."""
        if wall:
            theme, openings = OPENINGS.get(self.id, (wall, []))
            assert theme == wall, f"{self.id}: OPENINGS says {theme}, the room says {wall}"
            art = f"{DEEP}wall_{wall}.png"
            start = 0
            for x, size in openings + [(self.width + 1000, "s")]:
                end = min(self.width, x - BAY_HALF[size] - BAY_EDGE)
                if end > start:
                    self.tiled("Wall", art, start, 0, end - start, WALL_H, -20, phase=start)
                start = x + BAY_HALF[size] + BAY_EDGE
            for x, size in openings:
                self.opening(wall, x, size)
            self.tiled("Ceiling", "res://assets/environments/ceiling.png", 0, -260, self.width, 260, -15)
        self.tiled("Floor", f"res://assets/environments/floor_{floor}.png", 0, WALL_H, self.width, 104, -10)

    def opening(self, theme, x, size):
        half = BAY_HALF[size]
        self.node("Bay", "Sprite2D", ".", {
            "z_index": -20, "position": v2(x - half - BAY_EDGE, 0),
            "texture": self.tex(f"{DEEP}bay_{theme}_{size}.png"), "centered": False})
        # light from the hall behind spills over the frame
        self.node("Spill", "Sprite2D", ".", {
            "z_index": -18, "light_mask": 0, "material": self.material("additive"),
            "modulate": color(MOOD[self.id], 0.13), "position": v2(x, 330),
            "scale": v2(round(half * 3.4 / 256, 2), 1.7), "texture": self.tex(f"{FX}glow.png")},
            groups=["fx"])

    def parallax(self, name, path, scroll, y, repeat, z, scale=(1.0, 1.0), painted=False):
        """A layer with its own scrolling speed. `painted` ignores the room's lights."""
        name = self.node(name, "Parallax2D", ".", {
            "z_index": z, "scroll_scale": v2(scroll, 1), "repeat_size": v2(repeat, 0), "repeat_times": 4})
        art = {"position": v2(0, y), "scale": v2(*scale), "texture": self.tex(path), "centered": False}
        if painted:
            art["light_mask"] = 0
            art["material"] = self.boost()
        self.node("Art", "Sprite2D", name, art, unique=False)

    def beyond(self):
        if self.id in BEYOND:
            self.parallax("Beyond", f"{DEEP}far_{BEYOND[self.id]}.png", 0.35, 0, 1536, -30,
                          scale=(2.0, 2.0), painted=True)

    def foreground(self):
        kind = FRONT[self.id]
        name = self.node("Front", "Parallax2D", ".", {
            "z_index": 10, "scroll_scale": v2(1.22, 1), "repeat_size": v2(1536, 0), "repeat_times": 4},
            groups=["fx"])
        for part, y in (("top", -240), ("bottom", 604)):
            self.node(part.capitalize(), "Sprite2D", name, {
                "light_mask": 0, "position": v2(0, y), "texture": self.tex(f"{DEEP}{part}_{kind}.png"),
                "centered": False}, unique=False)

    def mist(self, y=500, alpha=0.3):
        name = self.node("Mist", "Parallax2D", ".", {
            "z_index": 6, "scroll_scale": v2(1, 1), "autoscroll": v2(12, 0), "repeat_size": v2(1024, 0),
            "repeat_times": 4}, groups=["fx"])
        self.node("Art", "Sprite2D", name, {
            "modulate": color(MOOD[self.id], alpha), "position": v2(0, y),
            "texture": self.tex(f"{FX}mist.png"), "centered": False}, unique=False)

    def motes(self, alpha=0.6):
        self.node("Motes", "CPUParticles2D", ".", {
            "z_index": 5, "material": self.material("additive"), "position": v2(self.width / 2, 390),
            "amount": int(self.width / 45), "texture": self.tex(f"{FX}mote.png"), "lifetime": 12.0,
            "preprocess": 12.0, "emission_shape": 3, "emission_rect_extents": v2(self.width / 2, 240),
            "direction": v2(0.3, -1), "spread": 40.0, "gravity": v2(0, -1.0), "initial_velocity_min": 4.0,
            "initial_velocity_max": 12.0, "scale_amount_min": 0.2, "scale_amount_max": 0.6,
            "color": color(MOOD[self.id], alpha)}, groups=["dust"])

    def atmosphere(self, mist=0.3):
        """Everything in front of and behind the room that gives it depth."""
        self.beyond()
        self.foreground()
        self.mist(alpha=mist)
        if self.id != "entrance":
            self.motes()

    def shadow(self, x, y, w):
        self.node("Shadow", "Sprite2D", self.group("Shadows"), {
            "z_index": -7, "modulate": color((1, 1, 1), 0.85), "position": v2(x, y),
            "scale": v2(round(w * 1.2 / 256, 3), round(min(1.1, max(0.5, w / 230)), 2)),
            "texture": self.tex(f"{FX}shadow.png")})

    def prop(self, name, x, y=STAND, z=-5, flip=False, tint=None):
        w, h = PROPS[name]
        props = {"z_index": z, "material": self.rim(), "position": v2(x, y), "texture": self.prop_tex(name),
                 "centered": False, "offset": v2(-w / 2, -h)}
        if flip:
            props["flip_h"] = True
        if tint:
            props["modulate"] = color(tint)
        self.node(name, "Sprite2D", self.group("Scenery"), props)
        if y >= STAND and z < 0 and name not in NO_SHADOW:
            self.shadow(x, y - 2, w)

    def flag_sprite(self, name, off, on, flag, x, y=STAND, z=-5):
        w, h = PROPS[off]
        self.node(name, "Sprite2D", self.group("Scenery"), {
            "z_index": z, "material": self.rim(), "position": v2(x, y), "texture": self.prop_tex(off),
            "centered": False, "offset": v2(-w / 2, -h),
            "script": self.res("Script", "res://scripts/environments/flag_sprite.gd"),
            "flag": flag, "texture_on": self.prop_tex(on)})

    def crystals(self, x, index, size=1.0, flip=False):
        """A glowing cluster on the floor that lights the ground around it."""
        w, h = 190, 160
        self.node("Crystals", "Sprite2D", self.group("Scenery"), {
            "z_index": -6, "material": self.material("unshaded"),
            "position": v2(round(x - w * size / 2), round(636 - h * size)), "scale": v2(size, size),
            "texture": self.tex(f"{DEEP}crystals_{index}.png"), "centered": False, "flip_h": flip})
        self.node("CrystalGlow", "Sprite2D", self.group("Scenery"), {
            "z_index": -6, "material": self.material("additive_unshaded"), "modulate": color(VIOLET, 0.2),
            "position": v2(x, round(636 - h * size * 0.42)), "scale": v2(round(size * 1.3, 2), size),
            "texture": self.tex(f"{FX}glow.png")}, groups=["fx"])
        # Godot lights one item with at most 16 lamps, so the small clusters only glow.
        if size >= 0.65:
            self.light(x, 590, VIOLET, 0.65, round(0.8 * size, 2), flicker=0.05)

    def light(self, x, y, rgb, energy=0.9, scale=2.0, flicker=0.0, powered_only=False):
        props = {"position": v2(x, y), "color": color(rgb), "energy": float(energy),
                 "texture": self.tex("res://assets/fx/light_radial.png"), "texture_scale": float(scale),
                 "script": self.res("Script", "res://scripts/environments/room_light.gd")}
        if flicker:
            props["flicker"] = float(flicker)
        if powered_only:
            props["powered_only"] = True
        return self.node("Light", "PointLight2D", self.group("Lights"), props)

    def glow(self, light, name, image, rgb, alpha, position, scale=(1.0, 1.0), z=0, groups=None):
        """Visible light that belongs to a lamp: it flickers and dies with it."""
        props = {"z_index": z, "material": self.material("additive_unshaded"), "modulate": color(rgb, alpha),
                 "position": v2(*position), "scale": v2(*scale), "texture": self.tex(f"{FX}{image}.png")}
        if image == "shaft":
            props["centered"] = False
        self.node(name, "Sprite2D", f"Lights/{light}", props, groups=groups, unique=False)

    def lamp(self, x, rgb=(1.0, 0.86, 0.62), energy=0.9, scale=2.1, flicker=0.0, powered_only=False,
             dead=False):
        self.prop("lamp_dead" if dead else "lamp_ceiling", x, 70 if dead else 36, z=-6)
        light = self.light(x, 130, rgb, energy, scale, flicker, powered_only)
        if not dead:
            self.glow(light, "Shaft", "shaft", rgb, 0.2, (-180, -94), z=1, groups=["fx"])
            self.glow(light, "Halo", "glow", rgb, 0.3, (0, -94), (1.2, 0.8), z=1, groups=["fx"])
            self.glow(light, "Core", "core", rgb, 0.9, (0, -95), (0.8, 0.8))

    def dust(self):
        self.node("Dust", "CPUParticles2D", ".", {
            "z_index": 3, "position": v2(self.width / 2, 300), "amount": int(self.width / 30),
            "texture": self.tex("res://assets/fx/dust.png"), "lifetime": 14.0, "preprocess": 14.0,
            "emission_shape": 3, "emission_rect_extents": v2(self.width / 2, 300), "spread": 180.0,
            "gravity": v2(0, 1.5), "initial_velocity_min": 3.0, "initial_velocity_max": 9.0,
            "scale_amount_min": 0.25, "scale_amount_max": 0.6, "color": color((1, 1, 1), 0.4)},
            groups=["dust"])

    def snow(self):
        self.node("Snow", "CPUParticles2D", ".", {
            "z_index": 6, "position": v2(self.width / 2, -120), "amount": 320,
            "texture": self.tex("res://assets/fx/dust.png"), "lifetime": 11.0, "preprocess": 11.0,
            "emission_shape": 3, "emission_rect_extents": v2(self.width / 2 + 200, 20), "direction": v2(-0.3, 1),
            "spread": 12.0, "gravity": v2(-4, 9), "initial_velocity_min": 45.0, "initial_velocity_max": 90.0,
            "scale_amount_min": 0.25, "scale_amount_max": 0.75, "color": color((0.9, 0.93, 1), 0.85)},
            groups=["dust"])

    def blocker(self, name, x, y, size, until=""):
        props = {"position": v2(x, y), "script": self.res("Script", "res://scripts/environments/blocker.gd"),
                 "size": v2(*size)}
        if until:
            props["until_flag"] = until
            self.data["blockers"].append({"x": x, "width": size[0], "until": until})
        self.node(name, "StaticBody2D", self.group("Solid"), props)

    def spawn(self, name, x):
        self.data["spawns"][name] = x
        self.node(name, "Marker2D", self.group("Spawns"), {"position": v2(x, FLOOR)}, unique=False)

    def anchor(self, name, x, y=FLOOR):
        self.data["anchors"][name] = x
        self.node(name, "Marker2D", self.group("Anchors"), {"position": v2(x, y)}, unique=False)

    # ------------------------------------------------------- interactables
    def _thing(self, scene, interact_id, x, *, prompt, box, art=None, lift=22, scale=1.0, glint=False,
               priority=0, requires=(), visible_if=(), hidden_if=(), disabled_if=(), extra=None, name=None):
        props = {"position": v2(x, FLOOR), "interact_id": interact_id, "prompt_key": prompt, "box": v2(*box)}
        if art is not None:
            props["art"] = art
            props["art_lift"] = float(lift)
            props["art_material"] = self.rim()
            if lift <= 30 and scene in ("examine_point", "hiding_spot", "puzzle_terminal", "use_point"):
                path = next(p for p, (_, i) in self.ext.items() if str(art) == f'ExtResource("{i}")')
                name_of_art = os.path.splitext(os.path.basename(path))[0]
                if name_of_art not in NO_SHADOW:
                    self.shadow(x, FLOOR - lift - 2, PROPS[name_of_art][0] * scale)
        elif glint:
            props["art_lift"] = float(lift)
        if scale != 1.0:
            props["art_scale"] = float(scale)
        if glint:
            props["glint"] = True
        if priority:
            props["use_priority"] = float(priority)
        for key, val in (("requires", requires), ("visible_if_flags", visible_if),
                         ("hidden_if_flags", hidden_if), ("disabled_if_flags", disabled_if)):
            if val:
                props[key] = list(val)
        props.update(extra or {})
        parent = self.group("Interactables")
        self.instance(scene, name or interact_id, parent, props)
        entry = {"type": scene, "id": interact_id, "x": x, "box": box[0], "requires": list(requires),
                 "visible_if": list(visible_if), "hidden_if": list(hidden_if),
                 "disabled_if": list(disabled_if)}
        for key in ("target_room", "target_spawn", "item_id", "doc_id", "log_id", "puzzle_id",
                    "dialogue_key", "intro_key", "confirm_key"):
            if extra and key in extra:
                entry[key] = extra[key]
        self.data["doors" if scene == "door" else "interactables"].append(entry)

    def door(self, to, x, art, *, spawn=None, requires=(), sign=None, open_art=None, open_flag="",
             visible_if=(), box=(120, 260), prompt="PROMPT_ENTER", lift=22, sound=None):
        extra = {"target_room": to, "target_spawn": spawn or f"from_{self.id}"}
        if open_art:
            extra["open_art"] = self.prop_tex(open_art)
            extra["open_flag"] = open_flag
        if sound:
            extra["open_sound"] = sound
        self._thing("door", f"door_{self.id}_{to}", x, prompt=prompt, box=box,
                    art=self.prop_tex(art) if art else None, lift=lift, priority=8, requires=requires,
                    visible_if=visible_if, extra=extra)
        if sign:
            top = FLOOR - lift - PROPS[art][1]
            self.prop(f"sign_{sign}", x, top - 8, z=-6)

    def examine(self, interact_id, x, *, key=None, art=None, lift=22, box=(110, 230), requires=(),
                disabled_if=(), hidden_if=(), priority=0, prompt="PROMPT_EXAMINE"):
        dialogue = interact_id if key is None else key
        self._thing("examine_point", interact_id, x, prompt=prompt, box=box,
                    art=self.prop_tex(art) if art else None, lift=lift, priority=priority, requires=requires,
                    disabled_if=disabled_if, hidden_if=hidden_if, extra={"dialogue_key": dialogue})

    def pickup(self, item_id, x, lift=40, requires=()):
        icon = "drawing" if item_id.startswith("drawing_") else item_id
        self._thing("pickup", item_id, x, prompt="PROMPT_TAKE", box=(70, 220),
                    art=self.tex(f"res://assets/ui/icons/{icon}.png"), lift=lift, scale=0.36, glint=True,
                    priority=30, requires=requires, extra={"item_id": item_id})

    def battery(self, x, lift=30):
        self._thing("battery_pickup", f"battery_{self.id}", x, prompt="PROMPT_TAKE", box=(70, 220),
                    art=self.prop_tex("batteries"), lift=lift, glint=True, priority=28)

    def document(self, doc_id, x, lift=138, art="paper_doc"):
        self._thing("document_pickup", f"read_{doc_id}", x, prompt="PROMPT_READ", box=(70, 220),
                    art=self.prop_tex(art), lift=lift, glint=True, priority=25, extra={"doc_id": doc_id})

    def recording(self, log_id, x, lift=138):
        self._thing("audio_pickup", f"play_{log_id}", x, prompt="PROMPT_LISTEN", box=(70, 220),
                    art=self.prop_tex("tape_log"), lift=lift, glint=True, priority=25, extra={"log_id": log_id})

    def hide(self, x, art="cupboard"):
        self._thing("hiding_spot", f"hide_{self.id}_{int(x)}", x, prompt="PROMPT_HIDE", box=(110, 240),
                    art=self.prop_tex(art), lift=22, priority=5)

    def terminal(self, puzzle_id, x, *, art=None, lift=22, box=(110, 250), requires=(), disabled_if=(),
                 prompt="PROMPT_USE", intro=""):
        extra = {"puzzle_id": puzzle_id}
        if intro:
            extra["intro_key"] = intro
        self._thing("puzzle_terminal", f"puzzle_{puzzle_id}", x, prompt=prompt, box=box,
                    art=self.prop_tex(art) if art else None, lift=lift, priority=10, requires=requires,
                    disabled_if=disabled_if, extra=extra)

    def use(self, interact_id, x, confirm, art, prompt, box=(150, 220)):
        self._thing("use_point", interact_id, x, prompt=prompt, box=box, art=self.prop_tex(art), priority=6,
                    extra={"confirm_key": confirm})

    def zone(self, zone_id, x, width=100):
        self.data["zones"].append({"id": zone_id, "x": x, "width": width})
        ref = self.res("PackedScene", "res://scenes/interactions/trigger_zone.tscn")
        parent = self.group("Zones")
        name = self.unique(zone_id)
        self.nodes.append(self._block(f'[node name="{name}" parent="{parent}" instance={ref}]',
                                      {"position": v2(x, FLOOR), "zone_id": zone_id, "width": float(width)}))

    # -------------------------------------------------------------- output
    def save(self):
        lines = [f"[gd_scene load_steps={len(self.ext) + len(self.sub) + 1} format=3]", ""]
        for path, (kind, index) in self.ext.items():
            lines.append(f'[ext_resource type="{kind}" path="{path}" id="{index}"]')
        lines.append("")
        if self.sub:
            lines.append("\n\n".join(self.sub.values()))
            lines.append("")
        lines.append("\n\n".join(self.nodes))
        out = os.path.join(ROOT, "scenes", "environments", "rooms", f"{self.id}.tscn")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


WARM = (1.0, 0.84, 0.58)
COOL = (0.66, 0.8, 1.0)
WHITE = (0.9, 0.94, 1.0)
RED = (1.0, 0.36, 0.3)
AMBER = (1.0, 0.66, 0.3)
CYAN = (0.45, 0.82, 1.0)
VIOLET = (0.66, 0.55, 1.0)


# ---------------------------------------------------------------- the rooms
def entrance():
    r = Room("entrance", 2400, ambience="exterior", floor_kind="snow", ambient=(0.68, 0.74, 0.92))
    env = "res://assets/environments/"
    r.parallax("Sky", env + "sky.png", 0.04, -260, 1280, -40, (1.0, 1.37), painted=True)
    r.parallax("Mountains", env + "mountains.png", 0.14, 118, 1536, -36, painted=True)
    r.parallax("Pines", env + "pines.png", 0.34, 232, 1536, -32, painted=True)
    r.shell(None, "snow")
    r.prop("portal", 1900, 642, z=-9)
    r.prop("fence", 940)
    r.prop("fence", 1196)
    r.prop("lamp_post", 1330, z=-6)
    r.light(1330, 330, WARM, 1.25, 2.1, flicker=0.25)
    r.light(1900, 300, COOL, 0.55, 1.8)
    r.light(2092, 470, (0.5, 1.0, 0.6), 0.8, 0.45)
    r.light(330, 470, WARM, 0.5, 1.2)
    for x in (560, 1420, 2300):
        r.prop("snow_drift", x, 652, z=4)
    r.examine("ex_car", 360, art="car", box=(300, 180))
    r.examine("ex_sign", 760, art="sign_condemned", box=(170, 220))
    r.examine("ex_blastdoor", 1600, box=(90, 230))
    r.door("security", 1900, "blast_door", requires=["flag:gate_opened=door_needs_card"],
           open_art="blast_door_open", open_flag="gate_opened", box=(230, 300))
    r.examine("entrance_reader", 2096, key="", art="card_reader", lift=150, box=(70, 230),
              requires=["item:card_jonah=door_needs_card"], disabled_if=["gate_opened"], priority=20,
              prompt="PROMPT_USE")
    r.snow()
    r.atmosphere(mist=0.22)
    r.spawn("start", 190)
    r.spawn("from_security", 1860)
    return r


def security():
    r = Room("security", 2200, ambience="facility", floor_kind="concrete", ambient=(0.5, 0.56, 0.7))
    r.shell("security", "concrete")
    r.lamp(420, WARM, 0.85)
    r.lamp(1120, WARM, 0.8, flicker=0.35)
    r.lamp(1850, WHITE, 0.75)
    r.light(760, 430, CYAN, 0.8, 0.9, flicker=0.15)
    r.prop("sign_security", 330, 330)
    r.prop("plant_dead", 250)
    r.prop("desk_security", 760)
    r.prop("board", 1000, 390)
    r.prop("coat_rack", 1110)
    r.prop("chair", 1270)
    r.prop("clock", 1430, 270)
    r.door("entrance", 95, "door_metal")
    r.examine("ex_clock", 520, art="clock", lift=378, box=(80, 230))
    r.examine("ex_monitors", 800, art="monitors", lift=162, box=(120, 230))
    r.document("doc_ortiz_log", 690, lift=164)
    r.recording("log_ortiz", 905, lift=164)
    r.examine("ex_booth", 1130, box=(100, 230))
    r.pickup("drawing_1", 1270, lift=90)
    r.battery(1420)
    r.flag_sprite("Gate", "gate", "gate_open", "gate_unlocked", 1830, z=-4)
    r.blocker("GateBar", 1830, 700, (50, 900), until="gate_unlocked")
    r.terminal("gate", 1660, art="keypad", lift=160, box=(90, 240), disabled_if=["gate_unlocked"])
    r.door("reception", 2070, "door_security", requires=["flag:gate_unlocked=gate_locked"])
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_entrance", 200)
    r.spawn("from_reception", 1970)
    return r


def reception():
    r = Room("reception", 2900, ambience="facility", floor_kind="concrete", ambient=(0.52, 0.53, 0.66))
    r.shell("reception", "checker")
    for x, flick in ((300, 0.0), (850, 0.3), (1500, 0.0), (2140, 0.0), (2740, 0.7)):
        r.lamp(x, WARM, 0.82, flicker=flick)
    r.door("security", 95, "door_security")
    r.door("offices", 340, "door_wood", sign="offices")
    r.prop("desk_reception", 720)
    r.examine("ex_desk", 780, box=(170, 230))
    r.document("doc_visitor_book", 620, lift=172, art="notebook")
    r.battery(880, lift=172)
    r.prop("chair", 990)
    r.examine("ex_chairs", 1070, art="chair_child", box=(70, 230))
    r.door("restricted", 1270, "elevator", spawn="from_lift",
           requires=["flag:power_on=ex_elevator_dead", "item:victor_badge=ex_elevator_nobadge"],
           sign="lift", open_art="elevator_lit", open_flag="power_on", box=(150, 300))
    r.prop("mural", 1750, 430, z=-7)
    r.examine("ex_mural", 1700, box=(260, 230))
    r.prop("bench", 1760)
    r.document("doc_brochure", 1830, lift=118)
    r.prop("plant_dead", 2010)
    r.door("labs", 2150, "door_lab", requires=["item:keycard_l2=labs_locked"], sign="labs")
    r.door("medical", 2380, "door_medical", requires=["item:medical_key=medical_locked"], sign="medical")
    r.door("storage", 2580, "door_metal", requires=["flag:lullaby_heard=storage_jammed"], sign="storage")
    r.door("power", 2790, "door_stairs", requires=["flag:power_on=ex_service_door"], sign="stairs")
    r.document("doc_news", 1510, lift=40)
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_security", 200)
    r.spawn("from_offices", 340)
    r.spawn("from_lift", 1270)
    r.spawn("from_restricted", 1270)
    r.spawn("from_labs", 2150)
    r.spawn("from_medical", 2380)
    r.spawn("from_storage", 2580)
    r.spawn("from_power", 2760)
    return r


def offices():
    r = Room("offices", 2600, ambience="facility", floor_kind="wood", ambient=(0.52, 0.5, 0.6))
    r.shell("offices", "wood")
    r.lamp(560, WARM, 0.85)
    r.lamp(1300, WARM, 0.8, flicker=0.2)
    r.lamp(2150, WARM, 0.7)
    r.prop("lamp_standing", 830)
    standing = r.light(830, 500, WARM, 0.7, 0.9)
    r.glow(standing, "Halo", "glow", WARM, 0.3, (0, -6), (0.9, 0.8), z=1, groups=["fx"])
    r.door("reception", 95, "door_wood", spawn="from_offices")
    r.prop("coat_rack", 260)
    r.prop("desk", 560)
    r.document("doc_jonah_letter", 470, lift=138)
    r.examine("ex_jonah_desk", 540, box=(80, 230))
    r.examine("offices_photo", 640, key="ex_family_photo", art="photo_family", lift=136, box=(70, 230),
              priority=20)
    r.prop("cabinet", 960)
    r.prop("desk", 1300)
    r.pickup("keycard_l2", 1210, lift=138)
    r.document("doc_incident_report", 1320, lift=138)
    r.recording("log_sayle", 1400, lift=138)
    r.examine("ex_sayle_desk", 1520, box=(80, 230))
    r.examine("ex_whiteboard", 1800, art="whiteboard", lift=220, box=(220, 230))
    r.prop("papers", 1900, 646)
    r.flag_sprite("Bookshelf", "bookshelf", "bookshelf_open", "bookshelf_open", 2220, z=-6)
    r.examine("offices_bookshelf", 2220, key="", box=(170, 250), requires=["flag:photo_seen=ex_bookshelf"],
              disabled_if=["bookshelf_open"])
    r.door("study", 2220, None, visible_if=["bookshelf_open"], box=(150, 260))
    r.prop("plant_dead", 2440)
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_reception", 200)
    r.spawn("from_study", 2120)
    return r


def study():
    r = Room("study", 1800, ambience="facility", floor_kind="wood", ambient=(0.52, 0.45, 0.46))
    r.shell("study", "wood")
    r.lamp(520, WARM, 0.55, flicker=0.3)
    r.prop("lamp_standing", 1490)
    standing = r.light(1490, 490, WARM, 1.0, 1.5)
    r.glow(standing, "Halo", "glow", WARM, 0.32, (0, 0), (1.0, 0.9), z=1, groups=["fx"])
    r.door("offices", 95, "door_wood")
    r.examine("ex_cot", 500, art="cot", box=(200, 200))
    r.prop("table_small", 860)
    r.prop("kettle", 830, STAND - 96)
    r.document("doc_jonah_journal", 890, lift=118, art="notebook")
    r.examine("ex_wall_photos", 1170, art="board", lift=220, box=(150, 230))
    r.prop("tins", 1330)
    r.pickup("drawing_2", 1350, lift=70)
    r.prop("papers", 1050, 646)
    r.atmosphere(mist=0.2)
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_offices", 200)
    return r


def labs():
    r = Room("labs", 2850, ambience="facility", floor_kind="concrete", ambient=(0.46, 0.56, 0.72))
    r.shell("labs", "tile")
    r.lamp(420, COOL, 0.85)
    r.lamp(1080, COOL, 0.8, flicker=0.8)
    r.lamp(1760, COOL, 0.8)
    r.lamp(2460, COOL, 0.75, flicker=0.25)
    r.light(700, 500, (0.5, 1.0, 0.75), 0.6, 0.9)
    r.door("reception", 95, "door_lab", spawn="from_labs")
    r.prop("sign_labs", 330, 330)
    r.examine("ex_jars", 700, art="jars", box=(230, 230))
    r.examine("ex_cages", 1150, art="cages", box=(170, 230))
    r.prop("chair_broken", 1440)
    r.prop("desk", 1720)
    r.document("doc_memo_mimicry", 1660, lift=138)
    r.recording("log_okafor_1", 1780, lift=138)
    r.prop("table_small", 2060)
    r.pickup("splicing_kit", 2060, lift=118)
    r.prop("vent", 2200, 250)
    r.prop("desk", 2330)
    r.document("doc_animal_trials", 2330, lift=138)
    r.pickup("drawing_5", 2510, lift=50)
    r.prop("papers", 1540, 646)
    r.prop("papers", 2180, 646)
    r.door("archives", 2720, "door_metal", sign="archives")
    r.zone("labs_glimpse", 1400)
    for x, index, size, flip in ((940, 1, 0.75, False), (1300, 2, 0.6, False), (1915, 3, 0.65, False),
                                 (2615, 2, 0.8, True)):
        r.crystals(x, index, size, flip)
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_reception", 200)
    r.spawn("from_archives", 2640)
    return r


def archives():
    r = Room("archives", 2000, ambience="facility", floor_kind="wood", ambient=(0.5, 0.45, 0.52))
    r.shell("archive", "wood")
    r.lamp(420, WARM, 0.8)
    r.lamp(1050, WARM, 0.6, flicker=0.6)
    r.lamp(1660, WARM, 0.85)
    r.door("labs", 95, "door_metal")
    r.examine("ex_burned", 480, art="shelves_burned", box=(200, 240))
    r.prop("shelves_burned", 760, flip=True)
    r.prop("shelves_burned", 1060)
    r.prop("rubble", 880, 646, z=3)
    r.document("doc_clara_card", 1240, lift=40)
    r.prop("papers", 620, 646)
    r.prop("papers", 1420, 646)
    r.prop("cabinet", 1420)
    r.terminal("timeline", 1660, art="safe", box=(120, 240), requires=["doc:doc_incident_report=timeline_need_more"],
               disabled_if=["timeline_done"], intro="ex_cabinet_locked")
    r.battery(1860)
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_labs", 200)
    return r


def medical():
    r = Room("medical", 2200, ambience="medical", floor_kind="concrete", ambient=(0.54, 0.62, 0.72))
    r.shell("medical", "checker")
    r.lamp(400, WHITE, 0.7)
    r.lamp(930, WHITE, 0.85, flicker=0.3)
    r.lamp(1660, WHITE, 0.75)
    r.door("reception", 95, "door_medical", spawn="from_medical")
    r.prop("sign_medical", 300, 330)
    r.prop("cabinet", 520)
    r.pickup("tape_damaged", 520, lift=208)
    r.pickup("drawing_3", 690, lift=130)
    r.examine("ex_bed", 920, art="bed_child", box=(200, 200))
    r.prop("chair_child", 1100)
    r.document("doc_petra_notes", 1180, lift=80)
    r.prop("scans", 1150, 380)
    r.examine("ex_mirror", 1360, art="mirror", lift=228, box=(90, 230))
    r.prop("table_small", 1660)
    r.examine("med_recorder", 1660, key="", art="recorder", lift=118, box=(100, 230), priority=20,
              requires=["!flag:lullaby_heard=ex_recorder_done", "!item:tape_damaged=ex_recorder_broken_tape",
                        "item:tape_lullaby=ex_recorder_empty"], prompt="PROMPT_USE")
    r.prop("chair", 1890)
    r.recording("log_okafor_2", 1890, lift=70)
    r.anchor("memory", 900)
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_reception", 200)
    return r


def storage():
    r = Room("storage", 3000, ambience="facility", floor_kind="concrete", ambient=(0.42, 0.44, 0.56))
    r.shell("storage", "concrete")
    r.lamp(320, WARM, 0.85)
    r.lamp(1240, WARM, 0.75, flicker=0.55)
    r.lamp(1900, WARM, 0.45, dead=True)
    r.lamp(2300, WARM, 0.7, flicker=0.2)
    r.lamp(2860, AMBER, 0.75)
    r.door("reception", 95, "door_metal", spawn="from_storage")
    r.prop("crate_big", 360)
    r.prop("crate", 470)
    r.prop("barrel", 580)
    r.hide(900, "cupboard")
    r.prop("crate", 1130)
    r.prop("crate_big", 1270)
    r.prop("crate", 1270, STAND - 118)
    r.hide(1720, "locker")
    r.prop("barrel", 1900)
    r.prop("crate_big", 2090)
    r.pickup("fuse", 2090, lift=140)
    r.hide(2360, "cupboard")
    r.prop("table_small", 2540)
    r.document("doc_maintenance", 2540, lift=118)
    r.pickup("drawing_4", 2690, lift=50)
    r.door("tunnels", 2890, "door_grate",
           requires=["flag:storage_hunt_done=tunnels_locked", "item:fuse|flag:fuse_in=tunnels_need_fuse"],
           sign="tunnels")
    r.zone("storage_hunt", 1500)
    r.anchor("hunt_entry", 200)
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_reception", 200)
    r.spawn("from_tunnels", 2800)
    return r


def tunnels():
    pipes = (1320, 2040, 2720)
    r = Room("tunnels", 3600, ambience="tunnels", floor_kind="metal", ambient=(0.4, 0.48, 0.62),
             low_zones=[(x - 110, x + 110) for x in pipes])
    r.shell("tunnel", "grate")
    for x, flick in ((400, 0.0), (1130, 0.5), (1840, 0.2), (2540, 0.8), (3300, 0.0)):
        r.light(x, 160, AMBER, 0.85, 1.5, flicker=flick)
    r.door("storage", 95, "door_grate")
    r.prop("sign_tunnels", 330, 300)
    for x in (560, 1700, 3050):
        r.prop("cables", x, 250, z=-6)
    r.prop("vent", 1000, 260)
    r.prop("crystal_small", 2400, z=-6)
    r.prop("crystal_small", 3120, flip=True, z=-6)
    r.light(2400, 590, CYAN, 0.6, 0.6)
    r.prop("papers", 1560, 646)
    for x in pipes:
        r.prop("pipes_low", x, 502, z=4)
        for side in (-89, 89):
            r.prop("pipe_hanger", x + side, 356, z=4)
        r.blocker("LowPipe", x, 498, (150, 1200))
    r.door("power", 3450, "hatch_round", spawn="from_tunnels", prompt="PROMPT_OPEN", box=(140, 240))
    r.zone("tunnels_chase", 800)
    r.anchor("chase_finish", 3240)
    for x, index, size, flip in ((520, 2, 0.7, False), (1500, 1, 0.6, True), (2180, 3, 0.75, False),
                                 (3250, 1, 0.65, False)):
        r.crystals(x, index, size, flip)
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_storage", 200)
    r.spawn("from_power", 3340)
    return r


def power():
    r = Room("power", 2600, ambience="power", floor_kind="metal", ambient=(0.38, 0.4, 0.52),
             powered=(0.7, 0.68, 0.7))
    r.shell("power", "grate")
    for x in (420, 1200, 2000):
        r.lamp(x, WARM, 0.95, powered_only=True)
    r.light(760, 200, RED, 0.85, 1.4, flicker=0.2)
    r.light(1750, 200, RED, 0.8, 1.4, flicker=0.5)
    r.door("tunnels", 95, "hatch_round", spawn="from_power", prompt="PROMPT_OPEN", box=(140, 240))
    r.battery(310)
    r.prop("table_small", 450)
    r.document("doc_fuel_log", 450, lift=118, art="notebook")
    r.examine("ex_generator", 800, art="generator", box=(330, 230))
    r.prop("locker_row", 1270)
    r.pickup("victor_badge", 1270, lift=130, requires=["flag:power_on=ex_locker_locked"])
    r.flag_sprite("Fusebox", "fusebox", "fusebox_full", "fuse_in", 1630, 470)
    r.examine("power_fusebox", 1630, key="", box=(100, 250), requires=["item:fuse=fuse_missing"],
              disabled_if=["fuse_in"], priority=12, prompt="PROMPT_USE")
    r.terminal("breaker", 1940, art="breaker_panel", lift=178, box=(150, 250),
               requires=["flag:fuse_in=fuse_missing"], disabled_if=["power_on"])
    r.document("doc_breaker_card", 2100, lift=230)
    r.pickup("drawing_6", 2300, lift=50)
    r.prop("cables", 2240, 240, z=-6)
    r.door("reception", 2500, "door_stairs", spawn="from_power",
           requires=["flag:power_on=ex_service_door"], sign="stairs")
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_tunnels", 200)
    r.spawn("from_reception", 2420)
    return r


def restricted():
    r = Room("restricted", 2600, ambience="facility", floor_kind="concrete", ambient=(0.48, 0.42, 0.58))
    r.shell("restricted", "concrete")
    r.lamp(420, RED, 0.8)
    r.lamp(1050, RED, 0.75, flicker=0.5)
    r.lamp(1780, WHITE, 0.6, flicker=0.3)
    r.lamp(2380, WHITE, 0.75)
    r.door("reception", 100, "elevator_lit", spawn="from_restricted", box=(150, 300))
    r.prop("sign_restricted", 340, 300)
    r.battery(330)
    r.document("doc_jonah_scrap", 470, lift=40)
    r.examine("ex_chair", 640, art="chair_procedure", box=(150, 240))
    r.examine("ex_res_window", 980, art="window_obs", lift=200, box=(200, 230))
    r.hide(1330, "cupboard")
    r.hide(1760, "cupboard")
    r.prop("desk", 2220)
    r.document("doc_trial7_log", 2170, lift=138)
    r.recording("log_jonah_day40", 2280, lift=138)
    r.door("observation", 2500, "door_security", sign="observation")
    r.zone("restricted_patrol", 750)
    r.anchor("patrol_min", 900)
    r.anchor("patrol_max", 1950)
    r.anchor("patrol_finish", 2080)
    for x, index, size, flip in ((820, 3, 0.7, False), (1545, 1, 0.65, False), (2390, 2, 0.6, True)):
        r.crystals(x, index, size, flip)
    r.atmosphere()
    r.dust()
    r.spawn("start", 210)
    r.spawn("from_lift", 210)
    r.spawn("from_observation", 2420)
    return r


def observation():
    r = Room("observation", 2000, ambience="deep", floor_kind="metal", ambient=(0.42, 0.5, 0.68))
    r.shell("observation", "grate")
    r.prop("lamp_standing", 590)
    standing = r.light(590, 490, WARM, 0.9, 1.2, flicker=0.12)
    r.glow(standing, "Halo", "glow", WARM, 0.3, (0, 0), (0.9, 0.8), z=1, groups=["fx"])
    r.light(1040, 330, CYAN, 0.85, 1.7)
    r.light(1420, 390, RED, 0.5, 0.5, flicker=0.9)
    r.light(1780, 560, COOL, 0.55, 0.9)
    r.door("restricted", 95, "door_security", spawn="from_observation")
    r.pickup("drawing_7", 260, lift=50)
    r.examine("ex_camp", 420, art="sleeping_bag", box=(150, 200))
    r.document("doc_jonah_camp", 520, lift=40, art="notebook")
    r.prop("tins", 660)
    r.prop("table_small", 800)
    r.recording("log_jonah_final", 800, lift=118)
    r.examine("ex_glass", 1100, art="window_obs", lift=200, box=(230, 230))
    r.terminal("voices", 1430, art="intercom", lift=200, box=(100, 250),
               requires=["flag:jonah_final_heard=intercom_wait"], disabled_if=["victor_confessed"])
    r.flag_sprite("Hatch", "stair_hatch", "stair_hatch_open", "victor_confessed", 1780, 646, z=-4)
    r.door("containment", 1780, None, requires=["flag:victor_confessed=stairs_locked"], box=(190, 220))
    for x, index, size, flip in ((940, 2, 0.7, False), (1290, 1, 0.6, True), (1930, 3, 0.75, False)):
        r.crystals(x, index, size, flip)
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_restricted", 200)
    r.spawn("from_containment", 1690)
    return r


def containment():
    r = Room("containment", 2700, ambience="deep", music="deep_theme", floor_kind="rock",
             ambient=(0.48, 0.56, 0.76))
    r.parallax("Cavern", "res://assets/environments/cavern_far.png", 0.35, -40, 1536, -30,
               (1.0, 1.06), painted=True)
    r.tiled("Above", "res://assets/environments/ceiling.png", 0, -290, 2700, 260, -15)
    r.shell(None, "rock")
    for x, name in ((270, "crystal_large"), (1010, "crystal_medium"), (1330, "crystal_small"),
                    (1590, "crystal_small"), (1860, "crystal_large"), (2180, "crystal_medium"),
                    (2620, "crystal_large")):
        r.prop(name, x, STAND, z=-6, flip=(x > 1500))
    for x in (430, 1240, 2060):
        r.prop("crystal_hang", x, 196, z=-7)
    for x, y, tone, energy, scale in ((270, 480, VIOLET, 0.8, 1.5), (1010, 520, CYAN, 0.7, 1.2),
                                      (2000, 420, CYAN, 1.15, 2.2), (2620, 480, VIOLET, 0.8, 1.5),
                                      (1330, 560, VIOLET, 0.5, 0.8)):
        r.light(x, y, tone, energy, scale, flicker=0.06)
    r.door("observation", 95, "stair_hatch_open", spawn="from_containment", box=(170, 220))
    r.use("con_purge", 1150, "CONFIRM_PURGE", "purge_console", "PROMPT_PURGE")
    r.examine("ex_remains", 1450, art="remains", box=(160, 220))
    r.use("con_stay", 1680, "CONFIRM_STAY", "sit_stone", "PROMPT_SIT")
    r.examine("heart_look", 2040, art="heart", box=(280, 260))
    r.prop("alcove_window", 2330, 520, z=-4)
    r.prop("alcove_door", 2430, 560, z=-4)
    r.prop("alcove_sun", 2530, 520, z=-4)
    r.terminal("alcoves", 2430, box=(260, 240), requires=["flag:victor_arrived=heart_look"],
               prompt="PROMPT_SEARCH")
    r.zone("containment_victor", 430)
    r.anchor("creature_still", 1900)
    r.anchor("victor", 330)
    r.anchor("victor_entry", 110)
    r.atmosphere()
    r.dust()
    r.spawn("start", 200)
    r.spawn("from_observation", 200)
    return r


ROOMS = [entrance, security, reception, offices, study, labs, archives, medical, storage, tunnels, power,
         restricted, observation, containment]


def build():
    table = {}
    for make in ROOMS:
        room = make()
        room.save()
        table[room.id] = room.data
    with open(os.path.join(ROOT, "data", "rooms.json"), "w", encoding="utf-8") as f:
        json.dump(table, f, indent=1)
    print(f"{len(table)} rooms written")


if __name__ == "__main__":
    build()
