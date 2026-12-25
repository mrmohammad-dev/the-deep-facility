extends "res://tests/test_case.gd"
## Save slots and settings on disk, in their own test folder.


func test_a_save_restores_the_whole_state() -> void:
	reset_state()
	GameState.set_flag("gate_opened")
	GameState.add_item("fuse")
	GameState.add_document("doc_news")
	GameState.add_audio_log("log_ortiz")
	GameState.solve_puzzle("gate")
	GameState.current_room = "storage"
	GameState.spawn_id = "from_reception"
	GameState.spawn_x = 512.0
	GameState.objective = "OBJ_FUSE"
	GameState.chapter = 4
	GameState.battery = 37.5
	GameState.playtime = 754.0
	var expected: Dictionary = GameState.to_dict()
	check(SaveSystem.save_game("1"), "the slot is written")
	GameState.reset()
	check(not GameState.has_item("fuse"), "a new game starts without it")
	check(SaveSystem.load_game("1"), "the slot loads")
	var actual: Dictionary = GameState.to_dict()
	for key: String in expected:
		equal(actual[key], expected[key], "restored " + key)
	done()


func test_slots_are_separate_and_the_newest_is_known() -> void:
	reset_state()
	check(not SaveSystem.has_save("2"), "empty at first")
	equal(SaveSystem.latest_slot(), "", "nothing saved")
	GameState.current_room = "labs"
	SaveSystem.save_game("1")
	await tree.create_timer(0.1, true, false, true).timeout
	GameState.current_room = "power"
	SaveSystem.save_game("2")
	equal(SaveSystem.latest_slot(), "2", "Continue takes the newest")
	equal(SaveSystem.read_slot("1").get("current_room"), "labs", "slot 1 is untouched")
	await tree.create_timer(0.1, true, false, true).timeout
	GameState.current_room = "medical"
	check(SaveSystem.save_game("1"), "a slot can be overwritten")
	equal(SaveSystem.read_slot("1").get("current_room"), "medical", "with the new state")
	equal(SaveSystem.latest_slot(), "1", "which is now the newest")
	SaveSystem.delete_slot("1")
	check(not SaveSystem.has_save("1"), "deleted")
	done()


func test_damaged_files_are_refused() -> void:
	reset_state()
	DirAccess.make_dir_recursive_absolute(SaveSystem.folder)
	_write(SaveSystem.path_for("3"), "{ this is not json")
	check(SaveSystem.read_slot("3").is_empty(), "rubbish is ignored")
	check(not SaveSystem.load_game("3"), "and not loaded")
	_write(SaveSystem.path_for("3"), JSON.stringify({"version": 999, "flags": {}, "inventory": [],
			"current_room": "labs"}))
	check(SaveSystem.read_slot("3").is_empty(), "other versions are refused")
	_write(SaveSystem.path_for("3"), JSON.stringify({"version": 1}))
	check(not SaveSystem.load_game("3"), "an incomplete save is refused")
	equal(GameState.current_room, "entrance", "the state is untouched")
	done()


func test_settings_and_endings_persist() -> void:
	reset_state()
	Settings.set_value("music", 0.25)
	Settings.set_value("language", "fa")
	Settings.record_ending("found")
	Settings.values = Settings.DEFAULTS.duplicate()
	Settings.endings_seen = []
	Settings.load_file()
	near(float(Settings.get_value("music")), 0.25, 0.001, "volume")
	equal(Settings.get_value("language"), "fa", "language")
	equal(Settings.endings_seen, ["found"], "endings seen")
	done()


func _write(path: String, text: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(text)
	file.close()
