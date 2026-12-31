## Pengatur lokasi: memasang adegan lokasi (adegan/lokasi_<id>.tscn, dibuat alat/impor.gd) ke dalam Utama dan
## menggantinya saat pemain pindah, dengan layar menggelap lalu terang lagi.
## Anak-anak adegan lokasi (Dunia, motor, pejalan, suara setempat, titik interaksi) dipindah ke akar Utama, jadi
## jalurnya tetap seperti dulu ("Dunia", "MotorUtama", "Dunia/Percikan") untuk panel debug dan skrip uji.
class_name Lokasi
extends Node

## Lokasi baru selesai dipasang. pindah = pemain berjalan ke sana lewat pintu (bukan mulai baru atau muat simpanan).
signal berganti(id: String, pindah: bool)

@export var pemain: Pemain
@export var kamera: KameraJalan
@export var dialog: Dialog
@export var lama_gelap := 0.35

var aktif := ""
var sedang_pindah := false
var _milik: Array[Node] = []
var _tirai: ColorRect


func _ready() -> void:
	var lapis := CanvasLayer.new()
	lapis.layer = 25
	add_child(lapis)
	_tirai = ColorRect.new()
	_tirai.color = Color(0.02, 0.02, 0.05, 0.0)
	_tirai.set_anchors_preset(Control.PRESET_FULL_RECT)
	_tirai.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lapis.add_child(_tirai)
	if dialog:
		dialog.minta_pindah.connect(func(id: String, titik: String) -> void: pindah(id, titik))


## Pasang lokasi langsung (tanpa transisi). x < 0 = pakai titik masuk.
func pasang(id: String, titik := "", x := -1.0) -> void:
	var info_lok := Cerita.lokasi(id)
	var jalur := String(info_lok.get("adegan", "res://adegan/lokasi_%s.tscn" % id))
	if not ResourceLoader.exists(jalur):
		push_error("Lokasi: %s tidak ada (jalankan alat/impor.gd)" % jalur)
		return
	if dialog:
		dialog.batal()                   # lawan bicara ikut dibuang bersama lokasi lama
	var induk := get_parent()
	for n in _milik:
		if is_instance_valid(n):
			induk.remove_child(n)
			n.free()
	_milik.clear()
	DataJalan.pakai(id)
	var adegan := (load(jalur) as PackedScene).instantiate()
	var bidang_pantul := String(adegan.get_meta("bidang_pantul", ""))
	for c in adegan.get_children():
		_lepas_pemilik(c, adegan)
		adegan.remove_child(c)
		induk.add_child(c)
		_milik.append(c)
	adegan.free()
	aktif = id
	Status.lokasi = id
	var info := DataJalan.info()
	var bp: Array = info.get("batas_pemain", [120.0, float(info.get("end", 2000.0)) - 130.0])
	var bk: Array = info.get("batas_kamera", [300.0, float(info.get("end", 2000.0)) - 410.0])
	if pemain:
		pemain.batas_kiri = bp[0]
		pemain.batas_kanan = bp[1]
		var titik_x: Dictionary = info.get("titik", {})
		var px := x
		if px < 0.0:
			if titik != "" and titik_x.has(titik):
				px = float(titik_x[titik])
			elif id == "gang":
				px = pemain.x_awal
			else:
				px = float(titik_x.get("kiri", bp[0]))
		pemain.letakkan(px, -1.0 if titik == "kanan" else 1.0)
	if kamera:
		kamera.batas_kiri = bk[0]
		kamera.batas_kanan = bk[1]
		kamera.pasang_bidang_pantul(bidang_pantul)
		kamera.lompat()
	berganti.emit(id, sedang_pindah)


static func _lepas_pemilik(n: Node, pemilik: Node) -> void:
	if n.owner == pemilik:
		n.owner = null
	for c in n.get_children():
		_lepas_pemilik(c, pemilik)


## Pindah ke lokasi lain dengan transisi: layar menggelap, lokasi diganti, lalu terang lagi.
func pindah(id: String, titik := "") -> void:
	if sedang_pindah or id == "":
		return
	sedang_pindah = true
	if pemain:
		pemain.bisa_gerak = false
	var t := create_tween()
	t.tween_property(_tirai, "color:a", 1.0, lama_gelap)
	await t.finished
	pasang(id, titik)
	await get_tree().process_frame               # beri waktu bidang dan lampu lokasi baru tersusun
	await get_tree().process_frame
	var t2 := create_tween()
	t2.tween_property(_tirai, "color:a", 0.0, lama_gelap)
	await t2.finished
	if pemain:
		pemain.bisa_gerak = true
	sedang_pindah = false


func nama_lokasi() -> String:
	return String(Cerita.lokasi(aktif).get("nama", aktif))
