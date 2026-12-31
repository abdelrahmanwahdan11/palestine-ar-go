extends Node
## Native Godot 4 Android/Cross-platform Arabic Text-to-Speech wrapper.
## Uses DisplayServer.tts_speak() backed directly by android.speech.tts.TextToSpeech on Android.
## Falls back cleanly to a gentle oud chime if no Arabic voice pack is installed.

signal speaking_changed(is_speaking: bool)

var last_text: String = ""
var is_speaking: bool = false
var _ar_voice_id: String = ""
var _gen_id: int = 0

func _ready() -> void:
	_find_arabic_voice()

func _find_arabic_voice() -> void:
	var voices := DisplayServer.tts_get_voices_for_language("ar")
	if voices.size() > 0:
		_ar_voice_id = voices[0]
		return
	for tag in ["ar-PS", "ar-JO", "ar-SA", "ar-EG", "ar_SA", "ar_EG", "ar_JO"]:
		var rv := DisplayServer.tts_get_voices_for_language(tag)
		if rv.size() > 0:
			_ar_voice_id = rv[0]
			return

func speak(text: String) -> void:
	if text.is_empty():
		return
	last_text = text
	_gen_id += 1
	var my_gen := _gen_id
	is_speaking = true
	speaking_changed.emit(true)
	AudioManager.set_ducked(true)

	if _ar_voice_id.is_empty():
		_find_arabic_voice()
	if not _ar_voice_id.is_empty():
		DisplayServer.tts_stop()
		DisplayServer.tts_speak(text, _ar_voice_id, 88, 1.0, 0.94, 0, true)
		var est_sec := clampf(float(text.length()) * 0.085, 2.8, 28.0)
		get_tree().create_timer(est_sec).timeout.connect(func():
			if _gen_id == my_gen:
				_finish_speaking())
	else:
		AudioManager.play_tts_fallback()
		get_tree().create_timer(1.9).timeout.connect(func():
			if _gen_id == my_gen:
				_finish_speaking())

func _finish_speaking() -> void:
	is_speaking = false
	speaking_changed.emit(false)
	AudioManager.set_ducked(false)

func replay() -> void:
	if not last_text.is_empty():
		speak(last_text)

func stop() -> void:
	_gen_id += 1
	DisplayServer.tts_stop()
	_finish_speaking()
