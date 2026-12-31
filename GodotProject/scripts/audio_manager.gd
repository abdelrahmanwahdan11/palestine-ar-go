extends Node
## Procedural Maqam Hijaz ambient oud loop and SFX player with TTS ducking & mute toggle.

signal music_mute_changed(muted: bool)

var is_music_muted: bool = false

var _music_player: AudioStreamPlayer
var _sfx_player: AudioStreamPlayer
var _target_db: float = -12.0
var _ducked: bool = false

var _stream_ambient: AudioStream
var _stream_discover: AudioStream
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
	_stream_victory = load("res://assets/audio/sfx_victory.wav")
	_stream_tap = load("res://assets/audio/sfx_ui_tap.wav")
	_stream_fallback = load("res://assets/audio/sfx_tts_fallback.wav")

	if _stream_ambient is AudioStreamWAV:
		var wav := _stream_ambient as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_end = int(wav.get_length() * wav.mix_rate)
	start_ambient()

func _process(delta: float) -> void:
	_music_player.volume_db = move_toward(_music_player.volume_db, _target_db, delta * 28.0)

func start_ambient() -> void:
	if _stream_ambient and not _music_player.playing:
		_music_player.stream = _stream_ambient
		_music_player.play()
	_refresh_target_db()

func toggle_music() -> bool:
	set_music_muted(not is_music_muted)
	return is_music_muted

func set_music_muted(muted: bool) -> void:
	is_music_muted = muted
	_music_player.stream_paused = muted
	_refresh_target_db()
	music_mute_changed.emit(muted)

func set_ducked(ducked: bool) -> void:
	_ducked = ducked
	_refresh_target_db()

func _refresh_target_db() -> void:
	if is_music_muted:
		_target_db = -60.0
	elif _ducked:
		_target_db = -25.0
	else:
		_target_db = -12.0

func play_cue(cue_name: String) -> void:
	match cue_name:
		"sfx_discover":
			play_discover()
		"sfx_victory":
			play_victory()
		"sfx_ui_tap":
			play_tap()
		_:
			play_discover()

func play_discover() -> void:
	_play(_stream_discover)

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
