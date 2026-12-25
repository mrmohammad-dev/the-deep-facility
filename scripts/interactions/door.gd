extends "res://scripts/interactions/interactable.gd"
## A way into another room, optionally locked by `requires` rules.

@export var target_room := ""
@export var target_spawn := "start"
@export var open_art: Texture2D
@export var open_flag := ""
@export var open_sound := "door_open"
@export var locked_sound := "door_locked"


func use_animation() -> String:
	return "open_door"


func refresh() -> void:
	super.refresh()
	if open_art != null and open_flag != "":
		set_art(open_art if GameState.has_flag(open_flag) else art)


func on_blocked(dialogue_key: String) -> void:
	AudioDirector.sfx(locked_sound)
	super.on_blocked(dialogue_key)


func activate(actor: Node) -> void:
	AudioDirector.sfx(open_sound)
	super.activate(actor)
	Events.request_room.emit(target_room, target_spawn)
