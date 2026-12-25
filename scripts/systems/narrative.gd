extends Node
## Read-only database of dialogue, documents, recordings, items and story events.

var dialogue: Dictionary = {}
var documents: Dictionary = {}
var audio_logs: Dictionary = {}
var items: Dictionary = {}
var recipes: Array = []
var starting_items: Array = []
var starting_documents: Array = []
var events: Array = []
var endings: Dictionary = {}


func _ready() -> void:
	load_all()


func load_all() -> void:
	dialogue = read_json("res://data/dialogue/dialogue.json")
	documents = read_json("res://data/documents/documents.json")
	audio_logs = read_json("res://data/documents/audio_logs.json")
	var item_data := read_json("res://data/items/items.json")
	items = item_data.get("items", {})
	recipes = item_data.get("recipes", [])
	starting_items = item_data.get("starting_items", [])
	starting_documents = item_data.get("starting_documents", [])
	events = read_json("res://data/chapters/story.json").get("events", [])
	endings = read_json("res://data/chapters/endings.json")


static func read_json(file_path: String) -> Dictionary:
	if not FileAccess.file_exists(file_path):
		push_error("Missing data file: " + file_path)
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(file_path))
	if parsed is Dictionary:
		return parsed
	push_error("Invalid JSON: " + file_path)
	return {}


func item_name(item_id: String) -> String:
	var data: Dictionary = items.get(item_id, {})
	return tr(str(data.get("key", item_id)))


func item_description(item_id: String) -> String:
	var data: Dictionary = items.get(item_id, {})
	return tr(str(data.get("key", item_id)) + "_DESC")


func item_icon(item_id: String) -> Texture2D:
	var data: Dictionary = items.get(item_id, {})
	var icon_path := "res://assets/ui/icons/%s.png" % str(data.get("icon", item_id))
	if ResourceLoader.exists(icon_path):
		return load(icon_path)
	return null


func drawing_number(item_id: String) -> int:
	var data: Dictionary = items.get(item_id, {})
	return int(data.get("drawing", 0))
