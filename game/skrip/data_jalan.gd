## Akses data/adegan.json (hasil buat_v3.py), dibaca sekali lalu disimpan.
class_name DataJalan
extends RefCounted

const BERKAS := "res://data/adegan.json"

static var _data: Dictionary = {}


static func adegan() -> Dictionary:
	if _data.is_empty():
		var hasil = JSON.parse_string(FileAccess.get_file_as_string(BERKAS))
		if hasil is Dictionary:
			_data = hasil
		else:
			push_error("Gagal membaca %s" % BERKAS)
	return _data


static func info() -> Dictionary:
	return adegan().get("info", {})


static func aspal_y() -> float:
	return adegan().get("jalan", {}).get("aspal_y", -10.0)


## Tinggi tanah di posisi x pada jalur depan: turun ke aspal saat menyeberang jalan samping.
static func tanah(x: float) -> float:
	var s: Array = info().get("simpang", [0.0, 0.0])
	return aspal_y() if s[0] + 2.0 < x and x < s[1] - 2.0 else 0.0
