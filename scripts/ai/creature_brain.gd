extends RefCounted
## What the thing in the facility can perceive. Pure functions, tested directly.

const SIGHT_LIT := 420.0
const SIGHT_DARK := 240.0
const SIGHT_SNEAK := 150.0
const BEHIND := 90.0
const CATCH := 70.0


static func sight_range(torch_on: bool, crouched: bool) -> float:
	if torch_on:
		return SIGHT_LIT
	return SIGHT_SNEAK if crouched else SIGHT_DARK


static func sees(creature_x: float, facing: float, player_x: float, hidden: bool, torch_on: bool, crouched: bool) -> bool:
	if hidden:
		return false
	var offset := player_x - creature_x
	var distance := absf(offset)
	if offset * facing < 0.0:
		return distance <= BEHIND
	return distance <= sight_range(torch_on, crouched)


static func hears(creature_x: float, player_x: float, noise_radius: float) -> bool:
	return noise_radius > 0.0 and absf(player_x - creature_x) <= noise_radius


static func catches(creature_x: float, player_x: float, hidden: bool) -> bool:
	return not hidden and absf(player_x - creature_x) < CATCH
