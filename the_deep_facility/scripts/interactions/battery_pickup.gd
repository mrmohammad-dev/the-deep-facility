extends "res://scripts/interactions/interactable.gd"
## Fresh torch batteries.

const Motion := preload("res://scripts/player/player_motion.gd")


func is_spent() -> bool:
	return GameState.has_flag("picked_" + interact_id)


func activate(actor: Node) -> void:
	AudioDirector.sfx("pickup")
	GameState.battery = Motion.refill(GameState.battery)
	Events.toast.emit(tr("TOAST_BATTERY"))
	GameState.set_flag("picked_" + interact_id)
	refresh()
	super.activate(actor)
