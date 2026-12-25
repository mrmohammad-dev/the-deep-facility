extends Node
## JSON save files: an autosave (also the checkpoint) and three manual slots.

const AUTO := "auto"
const MANUAL_SLOTS := ["1", "2", "3"]
const ALL_SLOTS := ["auto", "1", "2", "3"]

var folder := "user://saves"


func path_for(slot: String) -> String:
	return "%s/slot_%s.json" % [folder, slot]


func has_save(slot: String) -> bool:
	return not read_slot(slot).is_empty()


func save_game(slot: String) -> bool:
	DirAccess.make_dir_recursive_absolute(folder)
	var data: Dictionary = GameState.to_dict()
	data["saved_at"] = Time.get_datetime_string_from_system(false, true)
	data["saved_unix"] = Time.get_unix_time_from_system()
	var temp_path := path_for(slot) + ".tmp"
	var file := FileAccess.open(temp_path, FileAccess.WRITE)
	if file == null:
		push_warning("Cannot write save: " + temp_path)
		return false
	file.store_string(JSON.stringify(data, "\t"))
	file.close()
	return DirAccess.rename_absolute(temp_path, path_for(slot)) == OK


## The stored dictionary, or {} if the slot is empty or damaged.
func read_slot(slot: String) -> Dictionary:
	var file_path := path_for(slot)
	if not FileAccess.file_exists(file_path):
		return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(file_path)) != OK:
		return {}
	if json.data is Dictionary and int(json.data.get("version", -1)) == GameState.SAVE_VERSION:
		return json.data
	return {}


func load_game(slot: String) -> bool:
	var data := read_slot(slot)
	if data.is_empty():
		return false
	return GameState.from_dict(data)


func latest_slot() -> String:
	var best := ""
	var best_time := -1.0
	for slot in ALL_SLOTS:
		var data := read_slot(slot)
		if not data.is_empty() and float(data.get("saved_unix", 0.0)) > best_time:
			best_time = float(data.get("saved_unix", 0.0))
			best = slot
	return best


func delete_slot(slot: String) -> void:
	if FileAccess.file_exists(path_for(slot)):
		DirAccess.remove_absolute(path_for(slot))
