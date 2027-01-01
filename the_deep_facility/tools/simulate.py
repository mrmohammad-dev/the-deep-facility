#!/usr/bin/env python3
"""Plays the story on paper: can everything be reached, and every ending?

It mirrors story_rules.gd and the interaction scripts using data/rooms.json and
data/chapters/story.json, first by doing everything possible, then by random
play followed by doing everything possible (to find soft-locks).

    python3 tools/simulate.py
"""
from __future__ import annotations

import copy
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENDING_THINGS = {"con_purge": "sealed", "con_stay": "stay", "puzzle_alcoves": "found"}
PLAYER_HALF = 20
REACH = 90


def load(path: str):
    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
        return json.load(handle)


class World:
    def __init__(self) -> None:
        self.rooms = load("data/rooms.json")
        self.events = load("data/chapters/story.json")["events"]
        items = load("data/items/items.json")
        self.recipes = items["recipes"]
        self.items = items["items"]
        self.documents = load("data/documents/documents.json")
        self.logs = load("data/documents/audio_logs.json")
        self.starting_items = items["starting_items"]
        self.starting_documents = items["starting_documents"]


class Game:
    def __init__(self, world: World) -> None:
        self.world = world
        self.flags: set[str] = set()
        self.items: set[str] = set(world.starting_items)
        self.documents: set[str] = set(world.starting_documents)
        self.logs: set[str] = set()
        self.solved: set[str] = set()
        self.reached: set[tuple[str, float]] = set()
        self.fired: set[str] = set()
        self.used: set[str] = set()
        self.obtained: set[str] = set(world.starting_items)
        self.endings: set[str] = set()
        self.queue: list[dict] = []
        self.pending: set[str] = set()
        self.running = False
        self.enter("entrance", "start")

    def snapshot(self):
        return (frozenset(self.flags), frozenset(self.items), frozenset(self.documents), frozenset(self.logs),
                frozenset(self.solved), frozenset(self.reached))

    # ------------------------------------------------------------ story rules
    def conditions(self, needs: dict) -> bool:
        return (all(f in self.flags for f in needs.get("flags", []))
                and not any(f in self.flags for f in needs.get("not_flags", []))
                and all(i in self.items for i in needs.get("items", []))
                and all(d in self.documents for d in needs.get("documents", [])))

    def handle(self, kind: str, ref: str) -> None:
        for event in self.world.events:
            if event["on"] != kind or event["ref"] != ref:
                continue
            if event.get("once", True) and "ev_" + event["id"] in self.flags:
                continue
            if not self.conditions(event.get("if", {})) or event["id"] in self.pending:
                continue
            self.pending.add(event["id"])
            self.queue.append(event)
        self.pump()

    def pump(self) -> None:
        if self.running:
            return
        self.running = True
        while self.queue:
            event = self.queue.pop(0)
            self.fired.add(event["id"])
            for step in event["do"]:
                self.step(step)
            self.pending.discard(event["id"])
            if event.get("once", True):
                self.flags.add("ev_" + event["id"])
        self.running = False

    def step(self, step: dict) -> None:
        verb, arg = next(iter(step.items()))
        if verb == "flag":
            self.flags.add(arg)
        elif verb == "give":
            self.add_item(arg)
        elif verb == "take":
            self.items.discard(arg)
        elif verb == "document":
            self.documents.add(arg)
            self.handle("document_closed", arg)
        elif verb == "audio_log":
            self.logs.add(arg)
            self.handle("audio_finished", arg)
        elif verb == "encounter":
            self.handle("encounter_finished", arg)
        elif verb == "ending":
            self.endings.add(arg)

    def add_item(self, item: str) -> None:
        if item not in self.items:
            self.items.add(item)
            self.obtained.add(item)
            self.handle("item_added", item)

    # --------------------------------------------------------------- movement
    def span(self, room: str, x: float) -> tuple[float, float]:
        """How far the player can walk from x in this room."""
        data = self.world.rooms[room]
        low, high = PLAYER_HALF, data["width"] - PLAYER_HALF
        for blocker in data["blockers"]:
            if blocker["until"] in self.flags:
                continue
            left = blocker["x"] - blocker["width"] / 2
            right = blocker["x"] + blocker["width"] / 2
            if right <= x:
                low = max(low, right + PLAYER_HALF)
            elif left >= x:
                high = min(high, left - PLAYER_HALF)
        return low, high

    def enter(self, room: str, spawn: str) -> None:
        self.reached.add((room, self.world.rooms[room]["spawns"][spawn]))
        self.handle("room_entered", room)

    def walk(self, room: str, x: float) -> None:
        low, high = self.span(room, x)
        for zone in self.world.rooms[room]["zones"]:
            if low <= zone["x"] <= high:
                self.handle("zone_entered", zone["id"])

    # ------------------------------------------------------------- interaction
    def holds(self, condition: str) -> bool:
        for option in condition.split("|"):
            negated = option.startswith("!")
            kind, _, ref = option.lstrip("!").partition(":")
            table = {"item": self.items, "flag": self.flags, "doc": self.documents}[kind]
            if (ref in table) != negated:
                return True
        return False

    def allowed(self, thing: dict) -> bool:
        return all(self.holds(rule.partition("=")[0]) for rule in thing["requires"])

    def available(self, thing: dict) -> bool:
        if not all(f in self.flags for f in thing["visible_if"]):
            return False
        if any(f in self.flags for f in thing["hidden_if"] + thing["disabled_if"]):
            return False
        if thing["type"] == "pickup":
            return "picked_" + thing["id"] not in self.flags and thing["item_id"] not in self.items
        if thing["type"] == "battery_pickup":
            return "picked_" + thing["id"] not in self.flags
        return True

    def things(self):
        """Everything the player could use now, as (room, thing)."""
        seen = set()
        for room, x in sorted(self.reached):
            low, high = self.span(room, x)
            data = self.world.rooms[room]
            for thing in data["doors"] + data["interactables"]:
                reach = (thing["box"] + REACH) / 2
                if (room, thing["id"]) in seen or not low - reach < thing["x"] < high + reach:
                    continue
                if self.available(thing):
                    seen.add((room, thing["id"]))
                    yield room, thing

    def use(self, room: str, thing: dict) -> None:
        if not self.available(thing) or not self.allowed(thing):
            return
        self.used.add(thing["id"])
        kind, ident = thing["type"], thing["id"]
        if kind == "door":
            self.enter(thing["target_room"], thing["target_spawn"])
        elif kind == "pickup":
            self.add_item(thing["item_id"])
            self.flags.add("picked_" + ident)
            self.handle("interacted", ident)
        elif kind == "battery_pickup":
            self.flags.add("picked_" + ident)
        elif kind == "document_pickup":
            self.documents.add(thing["doc_id"])
            self.handle("interacted", ident)
            self.handle("document_closed", thing["doc_id"])
        elif kind == "audio_pickup":
            self.logs.add(thing["log_id"])
            self.handle("interacted", ident)
            self.handle("audio_finished", thing["log_id"])
        elif kind == "puzzle_terminal":
            if thing["puzzle_id"] not in self.solved:
                self.solved.add(thing["puzzle_id"])
                self.handle("puzzle_solved", thing["puzzle_id"])
        elif kind == "use_point":
            self.handle("interacted", ident)
        elif kind == "examine_point":
            self.handle("interacted", ident)

    def combine(self) -> None:
        for recipe in self.world.recipes:
            if recipe["a"] in self.items and recipe["b"] in self.items:
                self.items -= {recipe["a"], recipe["b"]}
                self.add_item(recipe["result"])

    def saturate(self) -> None:
        """Do everything except ending the story, until nothing changes."""
        while True:
            before = self.snapshot()
            for room, x in sorted(self.reached):
                self.walk(room, x)
            for room, thing in list(self.things()):
                if thing["id"] not in ENDING_THINGS:
                    self.use(room, thing)
            self.combine()
            if self.snapshot() == before:
                return

    def reachable_endings(self) -> set[str]:
        found = set()
        for room, thing in list(self.things()):
            if thing["id"] in ENDING_THINGS:
                trial = copy.copy(self)
                for name in ("flags", "items", "documents", "logs", "solved", "reached", "fired", "used",
                             "obtained", "endings", "pending"):
                    setattr(trial, name, set(getattr(self, name)))
                trial.queue = []
                trial.use(room, thing)
                found |= trial.endings
        return found


def run(random_games: int = 300) -> list[str]:
    problems: list[str] = []
    world = World()
    game = Game(world)
    game.saturate()
    wanted = set(ENDING_THINGS.values())
    missing = wanted - game.reachable_endings()
    if missing:
        problems.append(f"endings that cannot be reached: {sorted(missing)}")
    reached_rooms = {room for room, _ in game.reached}
    for room in sorted(set(world.rooms) - reached_rooms):
        problems.append(f"room {room} cannot be reached")
    every_thing = {t["id"] for data in world.rooms.values() for t in data["doors"] + data["interactables"]}
    idle = {t["id"] for data in world.rooms.values() for t in data["interactables"] if t["type"] == "hiding_spot"}
    for ident in sorted(every_thing - game.used - idle - set(ENDING_THINGS)):
        problems.append(f"{ident} can never be used")
    for event in world.events:
        if event["id"] not in game.fired and event["do"][0].get("ending") is None:
            problems.append(f"story event {event['id']} never happens")
    for item in sorted(set(world.items) - game.obtained):
        problems.append(f"item {item} cannot be obtained")
    for document in sorted(set(world.documents) - game.documents):
        problems.append(f"document {document} cannot be found")
    for log in sorted(set(world.logs) - game.logs):
        problems.append(f"recording {log} cannot be heard")

    for seed in range(random_games):
        rng = random.Random(seed)
        game = Game(world)
        for _ in range(rng.randint(5, 250)):
            room, thing = rng.choice(list(game.things()))
            if thing["id"] in ENDING_THINGS:
                continue
            if rng.random() < 0.5:
                game.walk(room, rng.choice([x for r, x in game.reached if r == room]))
            game.use(room, thing)
            if rng.random() < 0.05:
                game.combine()
        game.saturate()
        missing = wanted - game.reachable_endings()
        if missing:
            problems.append(f"soft-lock in random game {seed}: {sorted(missing)} no longer reachable")
            break
    return problems


if __name__ == "__main__":
    found = run()
    print("\n".join(found) if found else "OK: everything reachable, all three endings, no soft-lock found")
    sys.exit(1 if found else 0)
