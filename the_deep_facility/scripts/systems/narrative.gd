extends Node
## Read-only database of dialogue, documents, recordings, items and story events.
## The words of the story follow the language setting.

## Translations hold only the words. Speakers, moods and page styles stay in the
## English tables, so the two cannot drift apart.
const STORY_TRANSLATIONS := {"fa": "res://data/localization/story_fa.json"}

var dialogue: Dictionary = {}
var documents: Dictionary = {}
var audio_logs: Dictionary = {}
var items: Dictionary = {}
var recipes: Array = []
var starting_items: Array = []
var starting_documents: Array = []
var events: Array = []
var endings: Dictionary = {}

var _english: Dictionary = {}


func _ready() -> void:
	load_all()
	Settings.changed.connect(_on_setting_changed)


func load_all() -> void:
	_english = {
		"dialogue": read_json("res://data/dialogue/dialogue.json"),
		"documents": read_json("res://data/documents/documents.json"),
		"audio_logs": read_json("res://data/documents/audio_logs.json"),
		"endings": read_json("res://data/chapters/endings.json"),
	}
	var item_data := read_json("res://data/items/items.json")
	items = item_data.get("items", {})
	recipes = item_data.get("recipes", [])
	starting_items = item_data.get("starting_items", [])
	starting_documents = item_data.get("starting_documents", [])
	events = read_json("res://data/chapters/story.json").get("events", [])
	apply_language(str(Settings.get_value("language")))


## Puts the story into a language. Anything without a translation stays English.
func apply_language(code: String) -> void:
	var words: Dictionary = {}
	if STORY_TRANSLATIONS.has(code):
		words = read_json(str(STORY_TRANSLATIONS[code]))
	dialogue = _translated(_english["dialogue"], words.get("dialogue", {}))
	documents = _translated(_english["documents"], words.get("documents", {}))
	audio_logs = _translated(_english["audio_logs"], words.get("audio_logs", {}))
	endings = _translated(_english["endings"], words.get("endings", {}))


func _on_setting_changed(key: String) -> void:
	if key == "language":
		apply_language(str(Settings.get_value("language")))


## A copy of an English table with the translated words put in. An entry is
## either a list of spoken lines or a set of named texts.
static func _translated(table: Dictionary, words: Dictionary) -> Dictionary:
	var result := table.duplicate(true)
	for id: String in words:
		if not result.has(id):
			continue
		if result[id] is Array:
			_translate_lines(result[id], words[id])
			continue
		var entry: Dictionary = result[id]
		for field: String in words[id]:
			if field == "lines":
				_translate_lines(entry["lines"], words[id]["lines"])
			else:
				entry[field] = words[id][field]
	return result


static func _translate_lines(lines: Array, texts: Array) -> void:
	for index in mini(lines.size(), texts.size()):
		lines[index]["t"] = texts[index]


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
