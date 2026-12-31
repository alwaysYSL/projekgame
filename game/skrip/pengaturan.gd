## Pengaturan pemain (user://pengaturan.cfg): preset kualitas grafis, volume, dan tampilan jam/panel FPS.
## Preset kualitas menyalakan/mematikan sakelar yang sama dengan panel debug, jadi panel selalu menunjukkan keadaan
## yang sebenarnya.
class_name Pengaturan
extends RefCounted

const BERKAS := "user://pengaturan.cfg"
const KUALITAS := ["rendah", "sedang", "tinggi"]
const NAMA_KUALITAS := {"rendah": "Rendah", "sedang": "Sedang", "tinggi": "Tinggi"}
## Sakelar panel debug per preset. Pantulan adaptif (30 Hz saat frame terlambat) tetap aktif di HP untuk semua preset.
const PRESET := {
	"tinggi": {"Pantulan": true, "Pantulan 1/2": false, "Pantulan 30Hz": false, "Glow": true, "Hujan": true,
			"Percikan": true, "Uap": true, "Grid lampu": true},
	"sedang": {"Pantulan": true, "Pantulan 1/2": true, "Pantulan 30Hz": false, "Glow": true, "Hujan": true,
			"Percikan": true, "Uap": true, "Grid lampu": true},
	"rendah": {"Pantulan": true, "Pantulan 1/2": true, "Pantulan 30Hz": true, "Glow": false, "Hujan": true,
			"Percikan": false, "Uap": false, "Grid lampu": true},
}

static var kualitas := ""                 # kosong = bawaan perangkat (lihat bawaan())
static var volume := 1.0
static var tampil_jam := true
static var panel_fps := true
static var _dimuat := false


static func bawaan() -> String:
	return "sedang" if OS.has_feature("mobile") else "tinggi"


static func muat() -> void:
	if _dimuat:
		return
	_dimuat = true
	var c := ConfigFile.new()
	if c.load(BERKAS) != OK:
		kualitas = bawaan()
		return
	kualitas = String(c.get_value("grafis", "kualitas", bawaan()))
	if not kualitas in KUALITAS:
		kualitas = bawaan()
	volume = clampf(float(c.get_value("suara", "volume", 1.0)), 0.0, 1.0)
	tampil_jam = bool(c.get_value("tampilan", "jam", true))
	panel_fps = bool(c.get_value("tampilan", "panel_fps", true))


static func simpan() -> void:
	var c := ConfigFile.new()
	c.set_value("grafis", "kualitas", kualitas)
	c.set_value("suara", "volume", volume)
	c.set_value("tampilan", "jam", tampil_jam)
	c.set_value("tampilan", "panel_fps", panel_fps)
	c.save(BERKAS)


## Terapkan semua pengaturan ke adegan Utama.
static func terapkan(utama: Node) -> void:
	muat()
	var panel := utama.get_node_or_null("PanelDebug")
	var preset: Dictionary = PRESET.get(kualitas, PRESET[bawaan()])
	for nama in preset:
		if panel and panel.has_method("atur_sakelar"):
			panel.atur_sakelar(nama, preset[nama])
	if panel and panel.has_method("tampilkan_tombol"):
		panel.tampilkan_tombol(panel_fps)
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(volume, 0.0001)))
	AudioServer.set_bus_mute(0, volume <= 0.001)
	var w := utama.get_node_or_null("Waktu")
	if w:
		w.set("tampil_jam", tampil_jam)
