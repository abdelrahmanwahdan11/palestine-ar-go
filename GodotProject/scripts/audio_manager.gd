extends Node
## Procedural Maqam Hijaz ambient oud loop and SFX player with smooth TTS music ducking.

var _music_player: AudioStreamPlayer
var _sfx_player: AudioStreamPlayer
var _target_db: float = -12.0

var _stream_ambient: AudioStream
var _stream_discover: AudioStream
var _stream_throw: AudioStream
var _stream_victory: AudioStream
var _stream_tap: AudioStream
var _stream_fallback: AudioStream

func _ready() -> void:
	_music_player = AudioStreamPlayer.new()
	_music_player.volume_db = _target_db
	add_child(_music_player)

	_sfx_player = AudioStreamPlayer.new()
	_sfx_player.volume_db = -2.0
	add_child(_sfx_player)

	_stream_ambient = load("res://assets/audio/heritage_ambient_hijaz.wav")
	_stream_discover = load("res://assets/audio/sfx_discover.wav")
	_stream_throw = load("res://assets/audio/sfx_throw.wav")
	_stream_victory = load("res://assets/audio/sfx_victory.wav")
	_stream_tap = load("res://assets/audio/sfx_ui_tap.wav")
	_stream_fallback = load("res://assets/audio/sfx_tts_fallback.wav")

	if _stream_ambient is AudioStreamWAV:
		var wav := _stream_ambient as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_end = int(wav.get_length() * wav.mix_rate)
	start_ambient()

func _process(delta: float) -> void:
	_music_player.volume_db = move_toward(_music_player.volume_db, _target_db, delta * 24.0)

func start_ambient() -> void:
	if _stream_ambient and not _music_player.playing:
		_music_player.stream = _stream_ambient
		_music_player.play()

func set_ducked(ducked: bool) -> void:
	_target_db = -24.0 if ducked else -12.0

func play_discover() -> void:
	_play(_stream_discover)

func play_throw() -> void:
	_play(_stream_throw)

func play_victory() -> void:
	_play(_stream_victory)

func play_tap() -> void:
	_play(_stream_tap)

func play_tts_fallback() -> void:
	_play(_stream_fallback)

func _play(stream: AudioStream) -> void:
	if stream:
		_sfx_player.stream = stream
		_sfx_player.play()
