class_name UIFactory
extends RefCounted
## Modern Glassmorphism UI builder using Godot 4 native HarfBuzz Arabic RTL shaping
## with ArabicSans / ArabicSans-Bold and subtle frosted translucent emerald-gold glass.

const GLASS_DARK := Color(0.05, 0.09, 0.08, 0.62)
const GLASS_DIALOG := Color(0.04, 0.08, 0.07, 0.78)
const GLASS_PILL := Color(0.06, 0.11, 0.09, 0.68)
const OLIVE_BTN := Color(0.14, 0.34, 0.21, 0.88)
const CRIMSON_BTN := Color(0.68, 0.16, 0.19, 0.90)
const GLASS_BTN := Color(0.08, 0.14, 0.12, 0.72)
const GOLD := Color(0.95, 0.77, 0.27, 1.0)
const GOLD_SOFT := Color(0.95, 0.77, 0.27, 0.55)
const IVORY := Color(0.97, 0.95, 0.89, 1.0)
const MUTED_IVORY := Color(0.84, 0.83, 0.77, 1.0)
const EMERALD_OK := Color(0.46, 0.92, 0.52, 1.0)

static var _font_regular: Font
static var _font_bold: Font

static func font_regular() -> Font:
	if _font_regular == null:
		_font_regular = load("res://assets/fonts/ArabicSans.ttf")
	return _font_regular

static func font_bold() -> Font:
	if _font_bold == null:
		_font_bold = load("res://assets/fonts/ArabicSans-Bold.ttf")
	return _font_bold

static func make_panel_style(bg: Color = GLASS_DARK, border: Color = GOLD_SOFT, radius: int = 24, border_w: int = 2, pad: int = 16) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.set_content_margin_all(pad)
	sb.shadow_color = Color(0, 0, 0, 0.26)
	sb.shadow_size = 12
	sb.anti_aliasing = true
	return sb

static func make_rtl_label(text: String, size: int = 26, color: Color = IVORY, bold: bool = false, align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_CENTER) -> Label:
	var lbl := Label.new()
	lbl.text = text
	lbl.text_direction = Control.TEXT_DIRECTION_RTL
	lbl.language = "ar"
	lbl.horizontal_alignment = align
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lbl.add_theme_font_override("font", font_bold() if bold else font_regular())
	lbl.add_theme_font_size_override("font_size", size)
	lbl.add_theme_color_override("font_color", color)
	lbl.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.45))
	lbl.add_theme_constant_override("shadow_offset_y", 2)
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return lbl

static func make_button(text: String, bg: Color = OLIVE_BTN, fg: Color = IVORY, font_size: int = 24, border: Color = GOLD_SOFT, min_h: int = 64, radius: int = 18) -> Button:
	var btn := Button.new()
	btn.text = text
	btn.text_direction = Control.TEXT_DIRECTION_RTL
	btn.language = "ar"
	btn.add_theme_font_override("font", font_bold())
	btn.add_theme_font_size_override("font_size", font_size)
	btn.add_theme_color_override("font_color", fg)
	btn.add_theme_color_override("font_hover_color", fg)
	btn.add_theme_color_override("font_pressed_color", fg)
	btn.add_theme_color_override("font_focus_color", fg)

	var normal := make_panel_style(bg, border, radius, 2, 12)
	var hover := make_panel_style(bg.lightened(0.10), GOLD, radius, 2, 12)
	var pressed := make_panel_style(bg.darkened(0.16), GOLD, radius, 2, 12)
	var disabled := make_panel_style(Color(bg.r, bg.g, bg.b, 0.35), Color(0.6, 0.6, 0.6, 0.35), radius, 1, 12)
	btn.add_theme_stylebox_override("normal", normal)
	btn.add_theme_stylebox_override("hover", hover)
	btn.add_theme_stylebox_override("pressed", pressed)
	btn.add_theme_stylebox_override("focus", hover)
	btn.add_theme_stylebox_override("disabled", disabled)
	btn.custom_minimum_size = Vector2(0, min_h)
	return btn

static func make_panel(bg: Color = GLASS_DARK, border: Color = GOLD_SOFT, radius: int = 24, pad: int = 16) -> PanelContainer:
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", make_panel_style(bg, border, radius, 2, pad))
	return pc
