extends Node
## Global signal bus. Systems talk through these instead of holding references.

# Things the player did (the story director listens to these).
signal interacted(id: String)
signal zone_entered(id: String)
signal room_entered(room_id: String)
signal item_added(item_id: String)
signal item_removed(item_id: String)
signal document_added(doc_id: String)
signal audio_log_added(log_id: String)
signal document_closed(doc_id: String)
signal audio_finished(log_id: String)
signal puzzle_solved(puzzle_id: String)
signal encounter_finished(encounter_id: String)

# State notifications.
signal flag_changed(flag: String)
signal objective_changed(objective_key: String)
signal chapter_started(number: int)

# Requests handled by the game scene.
signal request_dialogue(key: String)
signal request_document(doc_id: String)
signal request_audio_log(log_id: String)
signal request_puzzle(puzzle_id: String)
signal request_room(room_id: String, spawn_id: String)
signal request_confirm(message_key: String, id: String)
signal request_sequence(steps: Array)

# Presentation.
signal toast(message: String)
signal prompt_changed(text: String)
signal caption(text: String, duration: float)
