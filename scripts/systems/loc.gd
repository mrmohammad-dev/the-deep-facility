extends Node
## Loads the JSON string tables and registers them with the TranslationServer.
## The interface is available in every language; story text is written in English.

const LANGUAGES := ["en", "fa"]
const NAMES := {"en": "English", "fa": "فارسی"}


func _ready() -> void:
	for code in LANGUAGES:
		var table := read_table(code)
		var translation := Translation.new()
		translation.locale = code
		for key in table:
			translation.add_message(key, str(table[key]))
		TranslationServer.add_translation(translation)
	Settings.changed.connect(_on_setting_changed)
	apply()


static func read_table(code: String) -> Dictionary:
	var file_path := "res://data/localization/%s.json" % code
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(file_path))
	if parsed is Dictionary:
		return parsed
	push_error("Invalid localisation table: " + file_path)
	return {}


func apply() -> void:
	TranslationServer.set_locale(str(Settings.get_value("language")))


func _on_setting_changed(key: String) -> void:
	if key == "language":
		apply()
