extends RefCounted
## Decides which story events fire. `state` is anything shaped like GameState.


static func conditions_met(conditions: Dictionary, state: Object) -> bool:
	for flag in conditions.get("flags", []):
		if not state.has_flag(flag):
			return false
	for flag in conditions.get("not_flags", []):
		if state.has_flag(flag):
			return false
	for item_id in conditions.get("items", []):
		if not state.has_item(item_id):
			return false
	for doc_id in conditions.get("documents", []):
		if not state.documents.has(doc_id):
			return false
	return true


static func matches(event: Dictionary, kind: String, ref: String, state: Object) -> bool:
	if str(event.get("on", "")) != kind or str(event.get("ref", "")) != ref:
		return false
	if bool(event.get("once", true)) and state.has_flag("ev_" + str(event.get("id", ""))):
		return false
	return conditions_met(event.get("if", {}), state)


static func matching_events(events: Array, kind: String, ref: String, state: Object) -> Array:
	var found: Array = []
	for event in events:
		if matches(event, kind, ref, state):
			found.append(event)
	return found
