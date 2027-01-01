extends RefCounted
## Answers and rules for every puzzle. The screens only draw and forward input.

const GATE_CODE := "2142"
const TIMELINE_ORDER := ["warning", "waking", "order", "override", "seal"]
const TIMELINE_START := ["override", "waking", "seal", "warning", "order"]
const BREAKER_ORDER := ["pumps", "vent", "containment", "lift", "lights"]
const VOICE_ANSWERS := [0, 1, 0]
const ALCOVE_ANSWER := "sun"


static func code_correct(entry: String) -> bool:
	return entry == GATE_CODE


static func swapped(order: Array, first: int, second: int) -> Array:
	var result := order.duplicate()
	if first < 0 or second < 0 or first >= result.size() or second >= result.size():
		return result
	var held: Variant = result[first]
	result[first] = result[second]
	result[second] = held
	return result


static func timeline_solved(order: Array) -> bool:
	return order == TIMELINE_ORDER


## The switches thrown so far, after pressing one more. A wrong switch trips
## the board, which is reported as an empty list.
static func breaker_press(progress: Array, switch_id: String) -> Array:
	var next_index := progress.size()
	if next_index >= BREAKER_ORDER.size() or BREAKER_ORDER[next_index] != switch_id:
		return []
	var result := progress.duplicate()
	result.append(switch_id)
	return result


static func breaker_solved(progress: Array) -> bool:
	return progress == BREAKER_ORDER


static func voice_correct(round_index: int, choice: int) -> bool:
	return round_index >= 0 and round_index < VOICE_ANSWERS.size() and VOICE_ANSWERS[round_index] == choice


static func alcove_correct(choice: String) -> bool:
	return choice == ALCOVE_ANSWER
