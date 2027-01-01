extends "res://scripts/interactions/interactable.gd"
## A tape or voice recording. Playing it again is always allowed.

@export var log_id := ""


func activate(actor: Node) -> void:
	AudioDirector.sfx("tape_click")
	GameState.add_audio_log(log_id)
	super.activate(actor)
	Events.request_audio_log.emit(log_id)
