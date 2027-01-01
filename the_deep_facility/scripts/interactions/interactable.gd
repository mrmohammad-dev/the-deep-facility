extends Area2D
## Base class for everything the player can use. The node sits on the floor line;
## its hit box and optional art rise from there.

const RADIAL := preload("res://assets/fx/light_radial.png")
const STAR := preload("res://assets/fx/glint.png")
const TWINKLE := preload("res://shaders/glint.gdshader")

@export var interact_id := ""
@export var prompt_key := "PROMPT_EXAMINE"
@export var box := Vector2(90, 220)
@export var art: Texture2D
@export var art_lift := 22.0
@export var art_scale := 1.0
@export var art_material: Material
@export var glint := false
## Added to the closeness score when several things are within reach.
@export var use_priority := 0.0
## Rules such as "item:fuse|flag:fuse_in=dialogue_key", checked in order.
@export var requires: PackedStringArray = PackedStringArray()
@export var visible_if_flags: PackedStringArray = PackedStringArray()
@export var hidden_if_flags: PackedStringArray = PackedStringArray()
@export var disabled_if_flags: PackedStringArray = PackedStringArray()

var art_sprite: Sprite2D
var _enabled := true


func _ready() -> void:
	collision_layer = 2
	collision_mask = 0
	monitoring = false
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = box
	shape.shape = rectangle
	shape.position = Vector2(0, -box.y / 2.0)
	add_child(shape)
	if art != null:
		art_sprite = Sprite2D.new()
		art_sprite.centered = false
		art_sprite.material = art_material
		add_child(art_sprite)
		set_art(art)
	if glint:
		var light := PointLight2D.new()
		light.texture = RADIAL
		light.texture_scale = 0.22
		light.energy = 0.55
		light.color = Color(1.0, 0.9, 0.65)
		light.position = Vector2(0, -art_lift - 14.0)
		add_child(light)
		_add_star()
	Events.flag_changed.connect(_on_flag_changed)
	refresh()


func _add_star() -> void:
	var shine := ShaderMaterial.new()
	shine.shader = TWINKLE
	var star := Sprite2D.new()
	star.texture = STAR
	star.material = shine
	star.position = Vector2(12.0, -art_lift - 30.0)
	star.scale = Vector2(0.6, 0.6)
	star.add_to_group("fx")
	add_child(star)


func set_art(texture: Texture2D) -> void:
	if art_sprite == null or texture == null:
		return
	art_sprite.texture = texture
	art_sprite.scale = Vector2(art_scale, art_scale)
	art_sprite.position = Vector2(-texture.get_width() * art_scale / 2.0, -art_lift - texture.get_height() * art_scale)


func _on_flag_changed(_flag: String) -> void:
	refresh()


func refresh() -> void:
	var shown := true
	for flag in visible_if_flags:
		if not GameState.has_flag(flag):
			shown = false
	for flag in hidden_if_flags:
		if GameState.has_flag(flag):
			shown = false
	if shown and is_spent():
		shown = false
	var usable := shown
	for flag in disabled_if_flags:
		if GameState.has_flag(flag):
			usable = false
	visible = shown
	_enabled = usable
	set_deferred("monitorable", usable)


## Overridden by things that disappear once used.
func is_spent() -> bool:
	return false


func is_available() -> bool:
	return visible and _enabled


func prompt() -> String:
	return tr(prompt_key)


## The short animation the player plays when using this.
func use_animation() -> String:
	return "interact"


static func condition_met(condition: String, state: Object) -> bool:
	for option: String in condition.split("|"):
		var negated := option.begins_with("!")
		var text := option.substr(1) if negated else option
		var parts := text.split(":", true, 1)
		if parts.size() != 2:
			continue
		var holds := false
		match parts[0]:
			"item":
				holds = state.has_item(parts[1])
			"flag":
				holds = state.has_flag(parts[1])
			"doc":
				holds = state.documents.has(parts[1])
		if holds != negated:
			return true
	return false


## The dialogue key of the first rule that is not satisfied, or "".
static func first_unmet(rules: PackedStringArray, state: Object) -> String:
	for rule: String in rules:
		var parts := rule.split("=", true, 1)
		if parts.size() == 2 and not condition_met(parts[0], state):
			return parts[1]
	return ""


func interact(actor: Node) -> void:
	var blocked := first_unmet(requires, GameState)
	if blocked != "":
		on_blocked(blocked)
		return
	activate(actor)


func on_blocked(dialogue_key: String) -> void:
	Events.request_dialogue.emit(dialogue_key)


func activate(_actor: Node) -> void:
	Events.interacted.emit(interact_id)
