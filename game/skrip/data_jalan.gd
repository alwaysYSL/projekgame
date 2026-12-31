## Akses adegan.json lokasi yang sedang dimainkan (hasil buat_v3.py), dibaca sekali per lokasi lalu disimpan.
## Gang Melati: data/adegan.json. Lokasi lain: data/<id>/adegan.json.
class_name DataJalan
extends RefCounted

static var lokasi := "gang"
static var _data: Dictionary = {}


static func berkas(id: String) -> String:
	return "res://data/adegan.json" if id == "gang" else "res://data/%s/adegan.json" % id


## Ganti lokasi aktif (dipanggil Lokasi sebelum adegan lokasi dipasang).
static func pakai(id: String) -> void:
	if id == lokasi and not _data.is_empty():
		return
	lokasi = id
	_data = {}


static func adegan() -> Dictionary:
	if _data.is_empty():
		var hasil = JSON.parse_string(FileAccess.get_file_as_string(berkas(lokasi)))
		if hasil is Dictionary:
			_data = hasil
		else:
			push_error("Gagal membaca %s" % berkas(lokasi))
	return _data


static func info() -> Dictionary:
	return adegan().get("info", {})


static func aspal_y() -> float:
	return adegan().get("jalan", {}).get("aspal_y", -10.0)


## Tinggi tanah di posisi x pada jalur depan: turun ke aspal saat menyeberang jalan samping.
static func tanah(x: float) -> float:
	var s: Array = info().get("simpang", [0.0, 0.0])
	return aspal_y() if s[0] + 2.0 < x and x < s[1] - 2.0 else 0.0
