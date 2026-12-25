extends "res://scripts/ui/screen.gd"
## The pause menu. The game scene decides what each choice does.

signal chosen(action: String)

const ENTRIES := [
	["PAUSE_RESUME", "resume"], ["PAUSE_JOURNAL", "journal"], ["PAUSE_SAVE", "save"],
	["PAUSE_LOAD", "load"], ["PAUSE_SETTINGS", "settings"], ["PAUSE_MENU", "menu"],
]


func build() -> void:
	heading("PAUSE_TITLE")
	for entry in ENTRIES:
		var action: String = entry[1]
		body.add_child(Kit.button(entry[0], func() -> void: chosen.emit(action), 340))
