"""A small, hand-written slice of the Godot 4 API, enough for check_project.py.

Only what this project can meet is listed. Add to it when the checker reports a
member that does exist in the engine.
"""
from __future__ import annotations

import re

KEYWORDS = set("""and as assert await break breakpoint class class_name const continue elif else enum
extends false for func if in is match not null or pass preload return self signal static super true var
void while yield when _""".split())

GLOBALS = set("""abs absf absi acos asin atan atan2 ceil ceilf ceili clamp clampf clampi cos cubic_interpolate
db_to_linear deg_to_rad ease error_string exp floor floorf floori fmod fposmod hash instance_from_id
inverse_lerp is_equal_approx is_finite is_instance_id_valid is_instance_of is_instance_valid is_nan is_same
is_zero_approx lerp lerp_angle lerpf linear_to_db log max maxf maxi min minf mini move_toward pingpong posmod
pow print print_rich print_verbose printerr prints push_error push_warning rad_to_deg randf randf_range randi
randi_range randomize remap rotate_toward round roundf roundi seed sign signf signi sin smoothstep snapped
snappedf snappedi sqrt str str_to_var tan type_string typeof var_to_str weakref wrapf wrapi char len load ord
range print_debug Engine OS Input InputMap DisplayServer AudioServer ResourceLoader ResourceSaver FileAccess
DirAccess JSON Time TranslationServer ProjectSettings PhysicsServer2D RenderingServer Performance
ClassDB""".split())

TYPES = set("""bool int float String StringName NodePath Vector2 Vector2i Vector3 Vector4 Color Rect2 Rect2i
Transform2D RID Callable Signal Array Dictionary PackedStringArray PackedVector2Array PackedInt32Array
PackedFloat32Array PackedByteArray Variant Object RefCounted Resource Texture2D AudioStream AudioStreamPlayer
AudioStreamOggVorbis SpriteFrames Shader ShaderMaterial Theme StyleBoxFlat StyleBox Font FontFile InputEvent
InputEventKey InputEventAction InputEventMouseButton InputEventScreenTouch InputEventScreenDrag
InputEventJoypadButton InputEventJoypadMotion RectangleShape2D PhysicsShapeQueryParameters2D Tween PackedScene
ConfigFile Translation TextServer SceneTree Viewport Window Script GDScript Key JoyButton""".split())

GLOBAL_CONSTANT = re.compile(
    r"^((KEY|JOY|MOUSE_BUTTON|HORIZONTAL_ALIGNMENT|VERTICAL_ALIGNMENT|ERR|TYPE|SIDE|CORNER)_\w+|PI|TAU|INF|NAN|OK|FAILED)$")

VIRTUALS = {"_ready", "_process", "_physics_process", "_input", "_unhandled_input", "_unhandled_key_input",
            "_notification", "_draw", "_gui_input", "_enter_tree", "_exit_tree", "_init", "_to_string",
            "_initialize", "_finalize"}

# class -> (parent, own members)
CLASSES: dict[str, tuple[str, set[str]]] = {}


def _add(name: str, parent: str, members: str) -> None:
    CLASSES[name] = (parent, set(members.split()))


_add("Object", "", """get set call callv call_deferred set_deferred connect disconnect is_connected emit_signal
has_method has_signal get_class is_class free notification tr tr_n to_string get_script set_script set_meta
get_meta has_meta remove_meta get_instance_id get_property_list get_method_list get_signal_list
set_block_signals add_user_signal is_queued_for_deletion script_changed property_list_changed""")
_add("RefCounted", "Object", "init_ref reference unreference get_reference_count")
_add("Node", "Object", """auto_translate_mode editor_description multiplayer name owner physics_interpolation_mode
process_mode process_physics_priority process_priority process_thread_group scene_file_path
unique_name_in_owner add_child add_sibling add_to_group can_process create_tween duplicate find_child
find_children find_parent get_child get_child_count get_children get_groups get_index get_node get_node_or_null
get_parent get_path get_path_to get_physics_process_delta_time get_process_delta_time get_tree get_viewport
get_window has_node is_ancestor_of is_in_group is_inside_tree is_node_ready is_physics_processing is_processing
move_child print_tree propagate_call propagate_notification queue_free remove_child remove_from_group reparent
replace_by request_ready rpc set_multiplayer_authority set_physics_process set_process set_process_input
set_process_unhandled_input set_name get_name set_owner get_owner child_entered_tree child_exiting_tree
child_order_changed ready renamed replacing_by tree_entered tree_exiting tree_exited
NOTIFICATION_ENTER_TREE NOTIFICATION_EXIT_TREE NOTIFICATION_READY NOTIFICATION_PAUSED NOTIFICATION_UNPAUSED
NOTIFICATION_WM_CLOSE_REQUEST NOTIFICATION_WM_GO_BACK_REQUEST NOTIFICATION_APPLICATION_PAUSED
NOTIFICATION_APPLICATION_RESUMED NOTIFICATION_APPLICATION_FOCUS_IN NOTIFICATION_APPLICATION_FOCUS_OUT
NOTIFICATION_TRANSLATION_CHANGED PROCESS_MODE_INHERIT PROCESS_MODE_PAUSABLE PROCESS_MODE_ALWAYS
PROCESS_MODE_DISABLED PROCESS_MODE_WHEN_PAUSED""")
_add("CanvasItem", "Node", """clip_children light_mask material modulate self_modulate show_behind_parent
texture_filter texture_repeat top_level use_parent_material visibility_layer visible y_sort_enabled
z_as_relative z_index draw_arc draw_circle draw_colored_polygon draw_line draw_multiline draw_polygon
draw_polyline draw_rect draw_set_transform draw_string draw_texture draw_texture_rect draw_texture_rect_region
force_update_transform get_canvas get_canvas_item get_canvas_transform get_global_mouse_position
get_global_transform get_local_mouse_position get_viewport_rect get_viewport_transform get_world_2d hide show
is_visible_in_tree make_canvas_position_local make_input_local move_to_front queue_redraw
set_notify_local_transform set_notify_transform draw hidden item_rect_changed visibility_changed""")
_add("Node2D", "CanvasItem", """position rotation rotation_degrees scale skew global_position global_rotation
global_rotation_degrees global_scale global_skew global_transform transform apply_scale get_angle_to
get_relative_transform_to_parent global_translate look_at move_local_x move_local_y rotate to_global to_local
translate""")
_add("CollisionObject2D", "Node2D", """collision_layer collision_mask collision_priority disable_mode
input_pickable create_shape_owner get_rid get_collision_layer_value get_collision_mask_value
set_collision_layer_value set_collision_mask_value input_event mouse_entered mouse_exited""")
_add("Area2D", "CollisionObject2D", """angular_damp angular_damp_space_override audio_bus_name audio_bus_override
gravity gravity_direction gravity_point gravity_point_center gravity_point_unit_distance gravity_space_override
linear_damp linear_damp_space_override monitorable monitoring priority get_overlapping_areas
get_overlapping_bodies has_overlapping_areas has_overlapping_bodies overlaps_area overlaps_body area_entered
area_exited area_shape_entered area_shape_exited body_entered body_exited body_shape_entered
body_shape_exited""")
_add("PhysicsBody2D", "CollisionObject2D", """add_collision_exception_with get_collision_exceptions get_gravity
move_and_collide remove_collision_exception_with test_move""")
_add("CharacterBody2D", "PhysicsBody2D", """floor_block_on_wall floor_constant_speed floor_max_angle
floor_snap_length floor_stop_on_slope max_slides motion_mode platform_floor_layers platform_on_leave
platform_wall_layers safe_margin slide_on_ceiling up_direction velocity wall_min_slide_angle apply_floor_snap
get_floor_angle get_floor_normal get_last_motion get_last_slide_collision get_platform_velocity
get_position_delta get_real_velocity get_slide_collision get_slide_collision_count get_wall_normal
is_on_ceiling is_on_ceiling_only is_on_floor is_on_floor_only is_on_wall is_on_wall_only move_and_slide""")
_add("StaticBody2D", "PhysicsBody2D", "constant_angular_velocity constant_linear_velocity physics_material_override")
_add("CollisionShape2D", "Node2D", "shape disabled one_way_collision one_way_collision_margin debug_color")
_add("Sprite2D", "Node2D", """centered flip_h flip_v frame frame_coords hframes offset region_enabled
region_filter_clip_enabled region_rect texture vframes get_rect is_pixel_opaque frame_changed
texture_changed""")
_add("AnimatedSprite2D", "Node2D", """animation autoplay centered flip_h flip_v frame frame_progress offset
speed_scale sprite_frames get_playing_speed is_playing pause play play_backwards set_frame_and_progress stop
animation_changed animation_finished animation_looped frame_changed sprite_frames_changed""")
_add("Marker2D", "Node2D", "gizmo_extents")
_add("Camera2D", "Node2D", """anchor_mode enabled ignore_rotation limit_bottom limit_left limit_right limit_top
limit_smoothed offset position_smoothing_enabled position_smoothing_speed process_callback zoom
align force_update_scroll get_screen_center_position get_target_position is_current make_current
reset_smoothing""")
_add("Light2D", "Node2D", """blend_mode color editor_only enabled energy range_item_cull_mask range_layer_max
range_layer_min range_z_max range_z_min shadow_color shadow_enabled shadow_filter shadow_filter_smooth
shadow_item_cull_mask""")
_add("PointLight2D", "Light2D", "height offset texture texture_scale")
_add("CanvasModulate", "Node2D", "color")
_add("Parallax2D", "Node2D", """autoscroll follow_viewport ignore_camera_scroll limit_begin limit_end repeat_size
repeat_times screen_offset scroll_offset scroll_scale""")
_add("CPUParticles2D", "Node2D", """amount color direction emission_rect_extents emission_shape emitting gravity
initial_velocity_min initial_velocity_max lifetime preprocess scale_amount_min scale_amount_max spread texture
one_shot explosiveness randomness local_coords speed_scale restart""")
_add("CanvasLayer", "Node", """custom_viewport follow_viewport_enabled follow_viewport_scale layer offset
rotation scale transform visible get_canvas get_final_transform hide show visibility_changed""")
_add("Control", "CanvasItem", """anchor_bottom anchor_left anchor_right anchor_top anchors_preset clip_contents
custom_minimum_size focus_mode focus_neighbor_bottom focus_neighbor_left focus_neighbor_right
focus_neighbor_top focus_next focus_previous global_position grow_horizontal grow_vertical layout_direction
layout_mode localize_numeral_system mouse_default_cursor_shape mouse_filter offset_bottom offset_left
offset_right offset_top pivot_offset position rotation rotation_degrees scale shortcut_context size
size_flags_horizontal size_flags_stretch_ratio size_flags_vertical theme theme_type_variation tooltip_text
accept_event add_theme_color_override add_theme_constant_override add_theme_font_override
add_theme_font_size_override add_theme_icon_override add_theme_stylebox_override find_next_valid_focus
get_combined_minimum_size get_global_rect get_minimum_size get_rect get_theme grab_focus has_focus
is_layout_rtl release_focus reset_size set_anchor set_anchors_and_offsets_preset set_anchors_preset
set_offsets_preset set_position set_size update_minimum_size focus_entered focus_exited gui_input
minimum_size_changed mouse_entered mouse_exited resized theme_changed""")
_add("Container", "Control", "queue_sort fit_child_in_rect sort_children pre_sort_children")
_add("BoxContainer", "Container", "alignment add_spacer")
_add("VBoxContainer", "BoxContainer", "")
_add("HBoxContainer", "BoxContainer", "")
_add("GridContainer", "Container", "columns")
_add("CenterContainer", "Container", "use_top_left")
_add("PanelContainer", "Container", "")
_add("ScrollContainer", "Container", """horizontal_scroll_mode vertical_scroll_mode scroll_horizontal
scroll_vertical follow_focus scroll_deadzone ensure_control_visible""")
_add("Label", "Control", """text autowrap_mode horizontal_alignment vertical_alignment visible_characters
visible_ratio text_direction clip_text uppercase language max_lines_visible""")
_add("ColorRect", "Control", "color")
_add("TextureRect", "Control", "texture expand_mode stretch_mode flip_h flip_v")
_add("BaseButton", "Control", """disabled toggle_mode button_pressed action_mode button_group shortcut
is_pressed is_hovered set_pressed_no_signal pressed button_up button_down toggled""")
_add("Button", "BaseButton", """text icon flat alignment clip_text icon_alignment vertical_icon_alignment
expand_icon text_direction language autowrap_mode""")
_add("CheckButton", "Button", "")
_add("OptionButton", "Button", """selected item_count add_item clear get_item_text get_selected_id select
item_selected item_focused""")
_add("Range", "Control", """value min_value max_value step page ratio rounded set_value_no_signal value_changed
changed""")
_add("HSlider", "Range", "editable scrollable tick_count ticks_on_borders")
_add("ProgressBar", "Range", "show_percentage fill_mode")


def ancestors(name: str) -> set[str]:
    found = set()
    while name in CLASSES:
        found.add(name)
        name = CLASSES[name][0]
    return found


def members(name: str) -> set[str]:
    found: set[str] = set()
    for kind in ancestors(name):
        found |= CLASSES[kind][1]
    return found


# Variables typed as a plain node that in fact always hold one of our scripts.
_GAME = "res://scripts/main/game.gd"
_CREATURE = "res://scripts/ai/creature.gd"
_PLAYER = "res://scripts/player/player.gd"
_INTERACTABLE = "res://scripts/interactions/interactable.gd"
SPECIAL_TYPES = {
    "encounters.gd": {"game": _GAME, "creature": _CREATURE, "player": _PLAYER},
    "story_director.gd": {"game": _GAME},
    "player.gd": {"torch": "res://scripts/player/flashlight.gd", "target": _INTERACTABLE, "area": _INTERACTABLE,
                  "object": _INTERACTABLE},
    "game.gd": {},
}
