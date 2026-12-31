## Motor yang lewat berulang-ulang, mengikuti jalur dari data/adegan.json (dibuat buat_v3.py).
## SIMPANG: keluar dari jalan samping menuju kamera, lalu belok kanan (ke kanan layar) ke lajur sisi kamera di jalan utama.
## UTAMA: melintas di satu lajur jalan utama dari x_mulai ke x_akhir (kanan ke kiri atau kiri ke kanan).
## Sprite berganti menurut arah hadap (depan, 3/4, samping); roda diputar menurut jarak tempuh.
extends Node3D

enum Mode { SIMPANG, UTAMA }

@export var mode := Mode.SIMPANG
## Kunci jalur di data "kendaraan" (kosong = "simpang" / "utama" menurut mode). Lokasi lain: "lajur_0", "lajur_1", ...
@export var jalur := ""
## Detik puncak suara di berkas motor_lewat.ogg (saat motor paling dekat).
@export var puncak_suara := 7.15

var _t := 0.0
var _j: Dictionary = {}
var _keliling := 89.8
var _siklus_lalu := -1
var _jadwal_suara := INF

@onready var sprite: SpriteAnim = $Sprite
@onready var lampu: Lampu = $LampuDepan
@onready var bayangan: Bayangan = $Bayangan
@onready var suara: AudioStreamPlayer3D = get_node_or_null("Suara")


func _ready() -> void:
	var k: Dictionary = DataJalan.adegan().get("kendaraan", {})
	_j = k.get(jalur if jalur != "" else ("simpang" if mode == Mode.SIMPANG else "utama"), {})
	_keliling = k.get("keliling_roda", 89.8)
	for kunci in ["animasi_depan", "animasi_34", "animasi_samping", "animasi"]:
		if _j.has(kunci):
			SpriteAnim.siapkan_tekstur(_j[kunci])
	_perbarui()


## Atur waktu lintasan (jalan samping) supaya motor tiba di tikungan dalam `detik` lagi. Dipakai demo.
func belok_dalam(detik: float) -> void:
	if mode != Mode.SIMPANG or _j.is_empty():
		return
	var lurus: float = _j.z_mulai - (_j.z_lajur + _j.jari)
	_t = maxf(0.0, lurus / _j.kecepatan - detik)
	_siklus_lalu = -1
	if suara:
		suara.stop()
	_perbarui()


## Uji (tombol Ukur): motor berhenti dan disembunyikan sampai lanjut() dipanggil.
func parkir() -> void:
	set_process(false)
	visible = false
	if suara:
		suara.stop()


## Uji (tombol Ukur): taruh motor jalan utama diam di x dengan lampu menyala, tanpa suara.
func diam_di(x: float) -> void:
	parkir()
	if mode != Mode.UTAMA or _j.is_empty():
		return
	_t = _j.tunda + absf(_j.x_mulai - x) / _j.kecepatan
	_perbarui()
	_jadwal_suara = INF
	if suara:
		suara.stop()


## Uji (tombol Ukur): motor melintas di layar berulang-ulang. Dipanggil setiap frame dengan waktu sejak susunan
## mulai dan posisi x kamera. Suara tidak dijadwalkan; bisu = hentikan juga suara yang sedang berbunyi.
func uji_lewat(detik: float, x_kamera: float, bisu := true) -> void:
	if _j.is_empty():
		return
	var v: float = _j.kecepatan
	if mode == Mode.UTAMA:
		# dari 350 unit sebelum kamera sampai 350 unit sesudahnya (searah lajur)
		_t = _j.tunda + absf(_j.x_mulai - (x_kamera - _arah() * 350.0)) / v + fmod(detik, 700.0 / v)
	else:
		# dari kedalaman 500 di jalan samping, berbelok, sampai 400 unit setelah tikungan
		var lurus: float = _j.z_mulai - (_j.z_lajur + _j.jari)
		var awal := maxf(0.0, lurus - 500.0)
		_t = (awal + fmod(detik * v, lurus - awal + PI / 2.0 * _j.jari + 400.0)) / v
	var s := suara
	suara = null                         # _perbarui tidak boleh memutar suara lintasan baru
	_perbarui()
	suara = s
	_jadwal_suara = INF
	if bisu and suara and suara.playing:
		suara.stop()


func lanjut() -> void:
	_siklus_lalu = -1
	set_process(true)


func _process(delta: float) -> void:
	_t += delta
	_perbarui()


func _perbarui() -> void:
	if _j.is_empty():
		visible = false
		return
	if mode == Mode.SIMPANG:
		_simpang()
	else:
		_utama()


# ------------------------------------------------------------------ jalan samping -> belok -> jalan utama
func _panjang() -> float:
	return (_j.z_mulai - (_j.z_lajur + _j.jari)) + PI / 2.0 * _j.jari + (_j.x_akhir - _j.x - _j.jari)


## Posisi (x, z versi Python) dan arah hadap (derajat: 0 = ke kamera, 90 = ke kanan).
func _titik(d: float) -> Vector3:
	var lurus: float = _j.z_mulai - (_j.z_lajur + _j.jari)
	var busur: float = PI / 2.0 * _j.jari
	if d < lurus:
		return Vector3(_j.x, _j.z_mulai - d, 0.0)
	if d < lurus + busur:
		var th: float = (d - lurus) / _j.jari
		return Vector3(_j.x + _j.jari - _j.jari * cos(th), _j.z_lajur + _j.jari - _j.jari * sin(th), rad_to_deg(th))
	return Vector3(_j.x + _j.jari + (d - lurus - busur), _j.z_lajur, 90.0)


func _simpang() -> void:
	var v: float = _j.kecepatan
	var total := _panjang()
	var siklus: float = total + _j.jeda * v
	var n := int(_t * v / siklus)
	var d := fmod(_t * v, siklus)
	visible = d < total
	if n != _siklus_lalu:                     # lintasan baru: jadwalkan suara saat motor di tikungan
		_siklus_lalu = n
		var lurus: float = _j.z_mulai - (_j.z_lajur + _j.jari)
		_jadwal_suara = lurus / v - puncak_suara
	_putar_suara(d / v)
	var p := _titik(d)
	position = Vector3(p.x, DataJalan.aspal_y(), -p.y)
	var hd := p.z
	if hd < 22.5:
		sprite.animasi = _j.animasi_depan
		sprite.frame_paksa = -1
	elif hd < 67.5:
		sprite.animasi = _j.animasi_34
		sprite.frame_paksa = -1
	else:
		sprite.animasi = _j.animasi_samping
		sprite.frame_paksa = int(d / _keliling * 5.0 * sprite.jumlah_frame())
	sprite.balik = false
	var arah := Vector3(sin(deg_to_rad(hd)), 0.0, cos(deg_to_rad(hd)))   # arah maju dalam koordinat Godot
	lampu.position = arah * 24.0 + Vector3(0, 24.0 - DataJalan.aspal_y(), 0)
	bayangan.rx = 14.0 + 17.0 * hd / 90.0


# ------------------------------------------------------------------ jalan utama
## +1 = ke kanan layar, -1 = ke kiri.
func _arah() -> float:
	return signf(_j.x_akhir - _j.x_mulai) if not _j.is_empty() else -1.0


func _utama() -> void:
	var v: float = _j.kecepatan
	var arah := _arah()
	var lama: float = absf(_j.x_mulai - _j.x_akhir) / v
	var siklus: float = lama + _j.jeda
	var s := fmod(_t - _j.tunda, siklus) if _t >= _j.tunda else -1.0
	var n := int((_t - _j.tunda) / siklus) if _t >= _j.tunda else -1
	visible = s >= 0.0 and s < lama
	if n != _siklus_lalu and n >= 0:          # lintasan baru: suara memuncak saat melewati kamera
		_siklus_lalu = n
		var cam := get_viewport().get_camera_3d()
		var cx := cam.global_position.x if cam else 600.0
		_jadwal_suara = absf(_j.x_mulai - cx) / v - puncak_suara
	if s >= 0.0:
		_putar_suara(s)
	var x: float = _j.x_mulai + arah * maxf(s, 0.0) * v
	position = Vector3(x, DataJalan.aspal_y(), -_j.z)
	sprite.animasi = _j.animasi
	sprite.balik = arah < 0.0
	sprite.frame_paksa = int(absf(_j.x_mulai - x) / _keliling * 5.0 * sprite.jumlah_frame())
	lampu.position = Vector3(46.0 * arah, 24.0 - DataJalan.aspal_y(), 6)


func _putar_suara(waktu: float) -> void:
	if suara == null or _jadwal_suara == INF:
		return
	if waktu >= _jadwal_suara:
		suara.play(maxf(0.0, waktu - _jadwal_suara))
		_jadwal_suara = INF
