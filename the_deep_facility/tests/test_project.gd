extends "res://tests/test_case.gd"
## Nothing is missing: scripts compile, scenes and assets load, the data lines up.


func test_every_script_compiles() -> void:
	var paths: Array = files_in("res://scripts", ".gd")
	paths.append_array(files_in("res://tests", ".gd"))
	check(paths.size() > 50, "found only %d scripts" % paths.size())
	for path: String in paths:
		var script: GDScript = load(path)
		check(script != null and script.can_instantiate(), path + " does not compile")
	done()


func test_every_scene_loads() -> void:
	var paths: Array = files_in("res://scenes", ".tscn")
	check(paths.size() >= 28, "found only %d scenes" % paths.size())
	for path: String in paths:
		var scene: PackedScene = load(path)
		if not check(scene != null and scene.can_instantiate(), path + " does not load"):
			continue
		var node := scene.instantiate()
		check(node != null, path + " cannot be instantiated")
		if node != null:
			node.free()
	done()


func test_every_asset_imports() -> void:
	var count := 0
	for ending: String in [".png", ".ogg", ".ttf", ".otf", ".tres"]:
		for path: String in files_in("res://assets", ending):
			count += 1
			check(load(path) != null, path + " does not load")
	check(count > 150, "found only %d assets" % count)
	done()


func test_data_and_translations_are_complete() -> void:
	for table: Dictionary in [Narrative.dialogue, Narrative.documents, Narrative.audio_logs,
			Narrative.items, Narrative.endings]:
		check(not table.is_empty(), "a data table is empty")
	check(Narrative.events.size() > 30, "the story has its events")
	var english: Dictionary = Loc.read_table("en")
	var persian: Dictionary = Loc.read_table("fa")
	equal(persian.size(), english.size(), "both languages have the same number of strings")
	for key: String in english:
		if check(persian.has(key), "Persian is missing " + key):
			equal(str(persian[key]).count("%"), str(english[key]).count("%"), "placeholders in " + key)
	done()


func test_the_story_follows_the_language() -> void:
	reset_state()
	var english := str(Narrative.dialogue["intro_arrive"][0]["t"])
	var speaker := str(Narrative.dialogue["intro_arrive"][0]["s"])
	Settings.set_value("language", "fa")
	var missing: Array = []
	for key: String in Narrative.dialogue:
		for line: Dictionary in Narrative.dialogue[key]:
			if str(line["t"]) != "…" and not _has_persian(str(line["t"])):
				missing.append(key)
	for doc_id: String in Narrative.documents:
		for field: String in ["title", "date", "body"]:
			if not _has_persian(str(Narrative.documents[doc_id][field])):
				missing.append(doc_id + "." + field)
	for log_id: String in Narrative.audio_logs:
		for line: Dictionary in Narrative.audio_logs[log_id]["lines"]:
			if not _has_persian(str(line["t"])):
				missing.append(log_id)
	for ending_id: String in Narrative.endings:
		for paragraph: String in Narrative.endings[ending_id]["paragraphs"]:
			if not _has_persian(paragraph):
				missing.append(ending_id)
	check(missing.is_empty(), "not translated: " + ", ".join(missing))
	equal(str(Narrative.dialogue["intro_arrive"][0]["s"]), speaker, "speakers survive translation")
	Settings.set_value("language", "en")
	equal(str(Narrative.dialogue["intro_arrive"][0]["t"]), english, "English comes back")
	done()


func _has_persian(text: String) -> bool:
	for index in text.length():
		var code := text.unicode_at(index)
		if code >= 0x0600 and code <= 0x06FF:
			return true
	return false


func test_items_have_icons_names_and_drawings() -> void:
	var english: Dictionary = Loc.read_table("en")
	for item_id: String in Narrative.items:
		check(Narrative.item_icon(item_id) != null, "no icon for " + item_id)
		var key := str(Narrative.items[item_id].get("key", ""))
		check(english.has(key) and english.has(key + "_DESC"), "no name or description for " + item_id)
		var number: int = Narrative.drawing_number(item_id)
		if number > 0:
			check(ResourceLoader.exists("res://assets/ui/drawings/drawing_%d.png" % number),
					"no picture for drawing %d" % number)
	done()


func test_every_speaker_has_a_name_and_a_voice() -> void:
	var english: Dictionary = Loc.read_table("en")
	var speakers := {}
	for key in Narrative.dialogue:
		for line in Narrative.dialogue[key]:
			speakers[str(line["s"])] = true
	for key in Narrative.audio_logs:
		for line in Narrative.audio_logs[key]["lines"]:
			speakers[str(line["s"])] = true
	for who: String in speakers:
		check(english.has("SPK_" + who.to_upper()), "no name for " + who)
		for i in range(1, 4):
			check(ResourceLoader.exists("res://assets/audio/voice/%s_%d.ogg" % [who, i]),
					"no voice for " + who)
	done()


func test_rooms_connect_to_each_other() -> void:
	var rooms := room_data()
	equal(rooms.size(), 14, "fourteen rooms")
	for room_id: String in rooms:
		var room := load_room(room_id)
		equal(room.room_id, room_id, "the scene knows its name")
		check(ResourceLoader.exists("res://assets/audio/ambience/%s.ogg" % room.ambience),
				room_id + " has no ambience")
		for door: Dictionary in rooms[room_id]["doors"]:
			var target := str(door["target_room"])
			check(rooms.has(target) and rooms[target]["spawns"].has(door["target_spawn"]),
					"%s: %s leads nowhere" % [room_id, door["id"]])
		for spawn_name: String in rooms[room_id]["spawns"]:
			check(room.get_node_or_null("Spawns/" + spawn_name) != null,
					"%s has no spawn %s" % [room_id, spawn_name])
		drop(room)
	done()


func test_project_settings() -> void:
	check(ResourceLoader.exists(str(ProjectSettings.get_setting("application/run/main_scene"))),
			"no main scene")
	equal(ProjectSettings.get_setting("application/config/quit_on_go_back", true), false,
			"the Back button must not quit")
	equal(ProjectSettings.get_setting("internationalization/locale/include_text_server_data", false),
			true, "Persian shaping data must be exported")
	for action: String in ACTIONS:
		check(InputMap.has_action(action), "missing input action " + action)
	done()
