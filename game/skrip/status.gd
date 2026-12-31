## Keadaan game yang ikut disimpan: jam malam, uang, flag cerita, lokasi, dan posisi pemain.
## Statis (tanpa autoload) supaya bisa dipakai adegan mana pun, termasuk skrip uji.
## Simpanan: user://simpanan.json (satu slot).
class_name Status
extends RefCounted

const BERKAS := "user://simpanan.json"
const VERSI := 1

## Menit sejak 00:00 hari pertama. Lewat tengah malam terus bertambah (24:30 = 1470), jadi urutan malam jelas.
static var menit := 19 * 60.0
static var uang := 20000
static var flag: Dictionary = {}
static var lokasi := "gang"
static var x := -1.0                       # posisi pemain saat disimpan (-1 = titik masuk lokasi)
## Cuaca paksaan dari cerita: -1 = ikut jadwal, 0..1 = intensitas hujan.
static var hujan_paksa := -1.0


static func baru() -> void:
	menit = float(_mulai().get("menit", 19 * 60))
	uang = int(_mulai().get("uang", 20000))
	flag = {}
	lokasi = String(_mulai().get("lokasi", "gang"))
	x = -1.0
	hujan_paksa = -1.0


static func _mulai() -> Dictionary:
	return Cerita.data().get("mulai", {})


# ------------------------------------------------------------------ jam
## Jam dan menit (0-23, 0-59) untuk ditampilkan.
static func jam_teks() -> String:
	var m := int(menit) % (24 * 60)
	return "%02d:%02d" % [m / 60, m % 60]


## Jam dalam desimal yang terus naik melewati tengah malam (19.5, 23.0, 25.25 = 01:15).
static func jam() -> float:
	return menit / 60.0


# ------------------------------------------------------------------ syarat & efek (dipakai cerita/interaksi.json)
## Syarat: {"flag": "a" atau ["a", "b"], "bukan_flag": ..., "uang_min": n, "jam_min": 22.0, "jam_maks": 26.0}.
## Semua harus terpenuhi. Kosong = selalu benar.
static func penuhi(s: Variant) -> bool:
	if not s is Dictionary:
		return true
	var d: Dictionary = s
	for f in _daftar(d.get("flag", [])):
		if not flag.get(f, false):
			return false
	for f in _daftar(d.get("bukan_flag", [])):
		if flag.get(f, false):
			return false
	if d.has("uang_min") and uang < int(d.uang_min):
		return false
	if d.has("jam_min") and jam() < float(d.jam_min):
		return false
	if d.has("jam_maks") and jam() >= float(d.jam_maks):
		return false
	return true


## Efek: {"uang": -3000, "flag": {"a": true}, "menit": 10, "hujan": 0.3 (-1 = ikut jadwal)}.
## Pindah lokasi tidak diurus di sini (lihat Dialog / Lokasi).
static func terapkan(e: Variant) -> void:
	if not e is Dictionary:
		return
	var d: Dictionary = e
	if d.has("uang"):
		uang = maxi(0, uang + int(d.uang))
	if d.has("flag"):
		for k in d.flag:
			flag[k] = d.flag[k]
	if d.has("menit"):
		menit += float(d.menit)
	if d.has("hujan"):
		hujan_paksa = float(d.hujan)


## Ganti {uang} dan {jam} di teks dialog.
static func isi_teks(t: String) -> String:
	return t.replace("{uang}", rupiah(uang)).replace("{jam}", jam_teks())


static func rupiah(n: int) -> String:
	var s := str(absi(n))
	var hasil := ""
	while s.length() > 3:
		hasil = "." + s.right(3) + hasil
		s = s.left(s.length() - 3)
	return "Rp" + s + hasil


static func _daftar(v: Variant) -> Array:
	if v is Array:
		return v
	if v is String and v != "":
		return [v]
	return []


# ------------------------------------------------------------------ simpan & muat
static func ada_simpanan() -> bool:
	return FileAccess.file_exists(BERKAS)


static func simpan(x_pemain: float) -> bool:
	x = x_pemain
	var d := {"versi": VERSI, "menit": menit, "uang": uang, "flag": flag, "lokasi": lokasi, "x": x,
			"hujan_paksa": hujan_paksa, "waktu_simpan": Time.get_datetime_string_from_system()}
	var f := FileAccess.open(BERKAS, FileAccess.WRITE)
	if f == null:
		push_warning("Status: tidak bisa menulis " + BERKAS)
		return false
	f.store_string(JSON.stringify(d, "\t"))
	return true


static func muat() -> bool:
	if not ada_simpanan():
		return false
	var d = JSON.parse_string(FileAccess.get_file_as_string(BERKAS))
	if not d is Dictionary:
		push_warning("Status: simpanan rusak, mulai baru")
		return false
	menit = float(d.get("menit", 19 * 60))
	uang = int(d.get("uang", 0))
	flag = d.get("flag", {})
	lokasi = String(d.get("lokasi", "gang"))
	x = float(d.get("x", -1.0))
	hujan_paksa = float(d.get("hujan_paksa", -1.0))
	return true


static func hapus_simpanan() -> void:
	if ada_simpanan():
		DirAccess.remove_absolute(ProjectSettings.globalize_path(BERKAS))
