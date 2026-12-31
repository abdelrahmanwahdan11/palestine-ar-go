extends Node
## Native Godot 4 Android/Cross-platform Arabic Text-to-Speech wrapper.
## Uses DisplayServer.tts_speak() backed directly by android.speech.tts.TextToSpeech on Android.
## Falls back cleanly to a gentle oud chime if no Arabic voice pack is installed.

var last_text: String = ""
var _ar_voice_id: String = ""

func _ready() -> void:
	_find_arabic_voice()

func _find_arabic_voice() -> void:
	var voices := DisplayServer.tts_get_voices_for_language("ar")
	if voices.size() > 0:
		_ar_voice_id = voices[0]
		return
	# Try regional tags if generic "ar" is empty
	for tag in ["ar-SA", "ar-EG", "ar-JO", "ar-PS", "ar_SA", "ar_EG"]:
		var rv := DisplayServer.tts_get_voices_for_language(tag)
		if rv.size() > 0:
			_ar_voice_id = rv[0]
			return

func speak(text: String) -> void:
	if text.is_empty():
		return
	last_text = text
	AudioManager.set_ducked(true)
	if _ar_voice_id.is_empty():
		_find_arabic_voice()
	if not _ar_voice_id.is_empty():
		DisplayServer.tts_stop()
		DisplayServer.tts_speak(text, _ar_voice_id, 85, 1.0, 0.94, 0, true)
		var est_sec := clampf(float(text.length()) * 0.085, 3.0, 26.0)
		get_tree().create_timer(est_sec).timeout.connect(func(): AudioManager.set_ducked(false))
	else:
		AudioManager.play_tts_fallback()
		get_tree().create_timer(1.8).timeout.connect(func(): AudioManager.set_ducked(false))

func replay() -> void:
	if not last_text.is_empty():
		speak(last_text)

func stop() -> void:
	DisplayServer.tts_stop()
	AudioManager.set_ducked(false)
