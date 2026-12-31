## Titik interaksi: NPC yang bisa diajak bicara, pintu/jalan ke lokasi lain, atau benda yang bisa diperiksa.
## Isi percakapannya ada di cerita/cerita.json dengan kunci `id`. Dialog mencari Interaktif terdekat dari pemain.
## Dipasang sebagai anak node NPC (posisinya ikut NPC) atau berdiri sendiri di dunia.
class_name Interaktif
extends Node3D

@export var id := ""
## Jarak x paling jauh dari pemain supaya ikon muncul.
@export var jarak := 46.0
## Tinggi ikon di atas titik node (unit dunia). Untuk NPC dihitung ulang dari puncak kepala sprite-nya.
@export var tinggi_ikon := 100.0
## Jarak ikon di atas puncak kepala NPC (unit dunia).
const CELAH_KEPALA := 4.0
## Animasi NPC saat diajak bicara (kosong = tidak diganti).
@export var animasi_bicara := ""

## Sedang diajak bicara (pejalan berhenti, NPC menghadap pemain).
var sibuk := false
var _animasi_asal := ""
var _balik_asal := false


func _enter_tree() -> void:
	add_to_group("interaktif")


func _ready() -> void:
	var s := sprite()
	if s == null or s.lembar != null:
		return
	var m: Dictionary = SpriteAnim._meta().get(s.animasi, {})
	if m.has("atas"):
		tinggi_ikon = float(m.atas) * s.skala + CELAH_KEPALA


func jenis() -> String:
	return String(Cerita.interaksi(id).get("jenis", "bicara"))


func label() -> String:
	return String(Cerita.interaksi(id).get("label", ""))


## Sprite NPC pemilik titik ini (induk atau anak bernama Sprite), atau null.
func sprite() -> SpriteAnim:
	var p := get_parent()
	if p is SpriteAnim:
		return p
	if p:
		var s := p.get_node_or_null("Sprite")
		if s is SpriteAnim:
			return s
	return null


func mulai_bicara(pemain: Node3D) -> void:
	sibuk = true
	var s := sprite()
	if s == null:
		return
	_animasi_asal = s.animasi
	_balik_asal = s.balik
	if animasi_bicara != "":
		s.animasi = animasi_bicara
	if pemain and jenis() == "bicara":               # menoleh ke pemain (sprite menghadap kanan bila tidak dibalik)
		s.balik = pemain.global_position.x < global_position.x


func selesai_bicara() -> void:
	sibuk = false
	var s := sprite()
	if s == null:
		return
	if _animasi_asal != "":
		s.animasi = _animasi_asal
	s.balik = _balik_asal
