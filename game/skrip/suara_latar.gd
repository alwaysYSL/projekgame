## Pemutar suara yang berulang terus (hujan, radio, tukang bakso).
## Pasang pada AudioStreamPlayer atau AudioStreamPlayer3D.
extends Node

@export var ulang := true
## Mulai dari posisi acak supaya suara-suara tidak mulai bersamaan.
@export var acak_awal := true


func _ready() -> void:
	var s: AudioStream = get("stream")
	if s == null:
		return
	if "loop" in s:
		s.set("loop", ulang)
	call("play", randf() * s.get_length() if acak_awal else 0.0)
