class_name UIFactory
extends RefCounted
## Self-contained UI builder using Godot 4's native HarfBuzz Arabic RTL shaping
## with our verified ArabicSans/ArabicSans-Bold fonts and luxurious gold-bordered dark-glass styles.

const DARK_GLASS := Color(0.055, 0.105, 0.085, 0.92)
const OLIVE_BTN := Color(0.16, 0.34, 0.21, 0.97)
const CRIMSON_BTN := Color(0.68, 0.15, 0.18, 0.97)
const GOLD := Color(0.94, 0.75, 0.24, 1.0)
const IVORY := Color(0.96, 0.93, 0.85, 1.0)
const MUTED_IVORY := Color(0.80, 0.79, 0.72, 1.0)
const EMERALD_OK := Color(0.54, 0.92, 0.45, 1.0)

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

static func make_panel_style(bg: Color = DARK_GLASS, border: Color = GOLD, radius: int = 22, border_w: int = 3) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.set_content_margin_all(18)
	sb.shadow_color = Color(0, 0, 0, 0.38)
	sb.shadow_size = 10
	return sb

static func make_rtl_label(text: String, size: int = 28, color: Color = IVORY, bold: bool = false, align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_CENTER) -> Label:
	var lbl := Label.new()
	lbl.text = text
	lbl.text_direction = Control.TEXT_DIRECTION_RTL
	lbl.horizontal_alignment = align
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lbl.add_theme_font_override("font", font_bold() if bold else font_regular())
	lbl.add_theme_font_size_override("font_size", size)
	lbl.add_theme_color_override("font_color", color)
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return lbl

static func make_button(text: String, bg: Color = OLIVE_BTN, fg: Color = IVORY, font_size: int = 28, border: Color = GOLD) -> Button:
	var btn := Button.new()
	btn.text = text
	btn.text_direction = Control.TEXT_DIRECTION_RTL
	btn.add_theme_font_override("font", font_bold())
	btn.add_theme_font_size_override("font_size", font_size)
	btn.add_theme_color_override("font_color", fg)
	btn.add_theme_color_override("font_hover_color", fg)
	btn.add_theme_color_override("font_pressed_color", fg)
	btn.add_theme_color_override("font_focus_color", fg)

	var normal := make_panel_style(bg, border, 20, 2)
	var hover := make_panel_style(bg.lightened(0.08), border, 20, 3)
	var pressed := make_panel_style(bg.darkened(0.18), border, 20, 3)
	btn.add_theme_stylebox_override("normal", normal)
	btn.add_theme_stylebox_override("hover", hover)
	btn.add_theme_stylebox_override("pressed", pressed)
	btn.add_theme_stylebox_override("focus", hover)
	btn.custom_minimum_size = Vector2(0, 74)
	return btn

static func make_panel(bg: Color = DARK_GLASS, border: Color = GOLD, radius: int = 26) -> PanelContainer:
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", make_panel_style(bg, border, radius, 3))
	return pc
