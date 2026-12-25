extends "res://scripts/ui/screen.gd"
## Save slots. `mode` is "save" or "load".

signal chosen(slot: String)

var mode := "load"

var _note := ""


func build() -> void:
	heading("SL_SAVE_TITLE" if mode == "save" else "SL_LOAD_TITLE")
	var slots: Array = SaveSystem.MANUAL_SLOTS if mode == "save" else SaveSystem.ALL_SLOTS
	for slot in slots:
		var slot_id: String = slot
		var data: Dictionary = SaveSystem.read_slot(slot_id)
		var button := Kit.button(_describe(slot_id, data), func() -> void: chosen.emit(slot_id), 680)
		button.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		button.disabled = mode == "load" and data.is_empty()
		body.add_child(button)
	body.add_child(Kit.centred(_note, 20, UiTheme.ACCENT))
	body.add_child(Kit.button("UI_BACK", on_cancel, 240))


func _describe(slot: String, data: Dictionary) -> String:
	var title := tr("SL_AUTO") if slot == "auto" else tr("SL_SLOT") % int(slot)
	if data.is_empty():
		return "%s  —  %s" % [title, tr("SL_EMPTY")]
	var room := tr("ROOM_" + str(data.get("current_room", "")).to_upper())
	var minutes := int(float(data.get("playtime", 0.0)) / 60.0)
	var stamp := str(data.get("saved_at", "")).left(16)
	return "%s  —  %s  —  %s  —  %s" % [title, room, tr("SL_PLAYTIME") % minutes, stamp]


func show_message(key: String) -> void:
	_note = key
	rebuild()
