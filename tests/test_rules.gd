extends "res://tests/test_case.gd"
## Inventory, locks, story events, puzzle answers and the creature's senses.

const Inventory := preload("res://scripts/inventory/inventory.gd")
const Rules := preload("res://scripts/story/story_rules.gd")
const Logic := preload("res://scripts/puzzles/puzzle_logic.gd")
const Brain := preload("res://scripts/ai/creature_brain.gd")
const Motion := preload("res://scripts/player/player_motion.gd")


func test_inventory() -> void:
	var bag := Inventory.new()
	check(bag.add("a"), "an item is added")
	check(not bag.add("a"), "not twice")
	check(not bag.add(""), "an empty id is refused")
	check(bag.add("b"), "a second item")
	var recipes := [{"a": "a", "b": "b", "result": "c"}]
	equal(Inventory.result_of(recipes, "b", "a"), "c", "the order does not matter")
	equal(bag.combine(recipes, "a", "a"), "", "an item does not combine with itself")
	equal(bag.combine(recipes, "b", "a"), "c", "two parts make one")
	check(bag.contains("c") and not bag.contains("a") and not bag.contains("b"), "the parts are used up")
	check(bag.remove("c") and not bag.remove("c"), "removing works once")
	done()


func test_the_tape_is_repaired_with_the_splicing_kit() -> void:
	reset_state()
	var added: Array = []
	var on_added := func(item_id: String) -> void: added.append(item_id)
	Events.item_added.connect(on_added)
	GameState.add_item("tape_damaged")
	GameState.add_item("splicing_kit")
	equal(GameState.combine_items("splicing_kit", "tape_damaged"), "tape_lullaby", "the recipe")
	check(GameState.has_item("tape_lullaby") and not GameState.has_item("tape_damaged"), "swapped")
	check(added.has("tape_lullaby"), "the new item is announced")
	Events.item_added.disconnect(on_added)
	done()


func test_story_events_fire_once_and_only_when_ready() -> void:
	reset_state()
	var event := {"id": "t", "on": "interacted", "ref": "x", "once": true,
			"if": {"flags": ["f"], "items": ["card_jonah"]}}
	check(not Rules.matches(event, "interacted", "x", GameState), "waits for its flag")
	GameState.set_flag("f")
	check(Rules.matches(event, "interacted", "x", GameState), "fires")
	check(not Rules.matches(event, "interacted", "y", GameState), "only for its own object")
	GameState.set_flag("ev_t")
	check(not Rules.matches(event, "interacted", "x", GameState), "only once")
	event["once"] = false
	check(Rules.matches(event, "interacted", "x", GameState), "unless it repeats")
	check(not Rules.conditions_met({"not_flags": ["f"]}, GameState), "a forbidding flag")
	check(Rules.conditions_met({"documents": ["doc_receipt"]}, GameState), "a paper he carries")
	done()


func test_lock_rules() -> void:
	reset_state()
	var rules := PackedStringArray(["item:fuse|flag:fuse_in=need_fuse", "!flag:done=already"])
	equal(Interactable.first_unmet(rules, GameState), "need_fuse", "the first unmet rule explains")
	GameState.set_flag("fuse_in")
	equal(Interactable.first_unmet(rules, GameState), "", "either side of | will do")
	GameState.set_flag("done")
	equal(Interactable.first_unmet(rules, GameState), "already", "! means not")
	done()


func test_puzzle_answers() -> void:
	check(Logic.code_correct("2142"), "the time on the stopped clocks")
	check(not Logic.code_correct("2124"), "a wrong code")
	check(not Logic.timeline_solved(Logic.TIMELINE_START), "starts unsolved")
	var order: Array = Logic.TIMELINE_START.duplicate()
	order = Logic.swapped(order, 0, 3)
	order = Logic.swapped(order, 2, 4)
	check(Logic.timeline_solved(order), "two swaps solve the timeline")
	var progress: Array = []
	for switch_id: String in Logic.BREAKER_ORDER:
		progress = Logic.breaker_press(progress, switch_id)
	check(Logic.breaker_solved(progress), "the right order restores power")
	equal(Logic.breaker_press([], "lights"), [], "a wrong switch trips the board")
	check(Logic.voice_correct(0, int(Logic.VOICE_ANSWERS[0])), "the real voice")
	check(not Logic.voice_correct(9, 0), "no such round")
	check(Logic.alcove_correct(Logic.ALCOVE_ANSWER) and not Logic.alcove_correct("door"), "the hollow")
	done()


func test_what_the_creature_notices() -> void:
	check(not Brain.sees(0.0, 1.0, 100.0, true, true, false), "hidden is unseen")
	check(Brain.sees(0.0, 1.0, 400.0, false, true, false), "a lit torch carries far")
	check(not Brain.sees(0.0, 1.0, 400.0, false, false, false), "the dark hides him")
	check(Brain.sees(0.0, 1.0, 140.0, false, false, true), "but not up close")
	check(not Brain.sees(0.0, 1.0, -200.0, false, true, false), "it cannot see behind itself")
	check(Brain.hears(0.0, 450.0, Motion.noise_radius(Motion.RUN_SPEED, false)), "running is heard")
	check(not Brain.hears(0.0, 100.0, Motion.noise_radius(0.0, false)), "standing is silent")
	check(Brain.catches(0.0, 50.0, false) and not Brain.catches(0.0, 50.0, true), "it only takes what it finds")
	done()
