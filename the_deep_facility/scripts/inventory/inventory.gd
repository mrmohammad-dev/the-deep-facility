extends RefCounted
## The items being carried, plus the rules for combining two of them.

var items: Array[String] = []


func contains(item_id: String) -> bool:
	return items.has(item_id)


func add(item_id: String) -> bool:
	if item_id == "" or items.has(item_id):
		return false
	items.append(item_id)
	return true


func remove(item_id: String) -> bool:
	if not items.has(item_id):
		return false
	items.erase(item_id)
	return true


## True if some recipe uses the item, so offering to combine it makes sense.
static func is_ingredient(recipes: Array, item_id: String) -> bool:
	for recipe in recipes:
		if recipe.get("a", "") == item_id or recipe.get("b", "") == item_id:
			return true
	return false


## The item made from `first` and `second`, or "" if they do not fit together.
static func result_of(recipes: Array, first: String, second: String) -> String:
	for recipe in recipes:
		var a: String = recipe.get("a", "")
		var b: String = recipe.get("b", "")
		if (first == a and second == b) or (first == b and second == a):
			return recipe.get("result", "")
	return ""


func combine(recipes: Array, first: String, second: String) -> String:
	if first == second or not contains(first) or not contains(second):
		return ""
	var result := result_of(recipes, first, second)
	if result == "":
		return ""
	remove(first)
	remove(second)
	add(result)
	return result
