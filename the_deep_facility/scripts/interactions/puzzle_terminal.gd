extends "res://scripts/interactions/interactable.gd"
## Opens a puzzle screen.

@export var puzzle_id := ""
## Said once, the first time, before the puzzle opens.
@export var intro_key := ""


func is_spent() -> bool:
	return false


func activate(actor: Node) -> void:
	if GameState.is_solved(puzzle_id):
		return
	super.activate(actor)
	if intro_key != "" and not GameState.has_flag("seen_" + puzzle_id):
		GameState.set_flag("seen_" + puzzle_id)
		Events.request_sequence.emit([{"say": intro_key}, {"puzzle": puzzle_id}])
	else:
		Events.request_puzzle.emit(puzzle_id)
