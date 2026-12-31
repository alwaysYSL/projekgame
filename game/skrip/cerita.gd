## Data cerita dari res://cerita/cerita.json: keadaan awal, jadwal waktu dan cuaca, daftar lokasi, dan semua interaksi
## (dialog, pilihan jawaban, efek ke Status, pindah lokasi). Ditulis tangan, bukan hasil Python.
##
## Bentuk satu interaksi (kunci = id yang dipasang di node Interaktif):
##   "nama": "Bu Sari", "potret": "bu_sari" (ui/potret_<nama>.png), "jenis": "bicara" | "pintu" | "periksa",
##   "label": teks kecil di dekat ikon (opsional), "mulai": "simpul" atau [{"syarat": {...}, "ke": "simpul"}, ...],
##   "simpul": {"nama": {"baris": [["npc", "teks"], ["pemain", "teks"], ["narasi", "teks"]],
##              "efek": {...}, "pilihan": [{"teks": "...", "syarat": {...}, "efek": {...}, "ke": "simpul"}],
##              "ke": "simpul berikutnya", "pindah": {"lokasi": "pasar", "titik": "kiri"}}}
## Bentuk pendek untuk warga dekorasi: "acak": ["kalimat 1", "kalimat 2"] (satu kalimat dipilih acak) atau
## "baris": [[...]] (satu simpul). Setiap selesai bicara, flag "bicara_<id>" diisi true.
class_name Cerita
extends RefCounted

const BERKAS := "res://cerita/cerita.json"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		var hasil = JSON.parse_string(FileAccess.get_file_as_string(BERKAS))
		if hasil is Dictionary:
			_data = hasil
		else:
			push_error("Cerita: gagal membaca " + BERKAS)
	return _data


static func interaksi(id: String) -> Dictionary:
	var semua: Dictionary = data().get("interaksi", {})
	if semua.has(id):
		return semua[id]
	return semua.get(_umum(id), {})


static func ada(id: String) -> bool:
	return not interaksi(id).is_empty()


## Warga dekorasi tanpa entri sendiri memakai entri jenisnya: "warga_jas_hujan_05" -> "warga_jas_hujan".
static func _umum(id: String) -> String:
	if not id.begins_with("warga_"):
		return ""
	var bagian := id.split("_")
	if bagian.size() > 2 and bagian[-1].is_valid_int():
		bagian.remove_at(bagian.size() - 1)
	return "_".join(bagian)


static func lokasi(id: String) -> Dictionary:
	return data().get("lokasi", {}).get(id, {})


static func waktu() -> Dictionary:
	return data().get("waktu", {})


## Simpul awal interaksi sesuai keadaan (pilihan "mulai" pertama yang syaratnya terpenuhi).
static func simpul_awal(id: String) -> String:
	var it := interaksi(id)
	var m = it.get("mulai", "awal")
	if m is String:
		return m
	for k in m:
		if Status.penuhi(k.get("syarat", {})):
			return String(k.get("ke", "awal"))
	return "awal"


## Simpul sebagai Dictionary. Bentuk pendek ("acak" / "baris" di akar interaksi) dijadikan simpul "awal".
static func simpul(id: String, nama: String) -> Dictionary:
	var it := interaksi(id)
	if it.has("simpul"):
		return it.simpul.get(nama, {})
	if it.has("acak"):
		var daftar: Array = it.acak
		return {"baris": [["npc", daftar[randi() % daftar.size()]]]} if not daftar.is_empty() else {}
	if it.has("baris"):
		return {"baris": it.baris, "efek": it.get("efek", {}), "pindah": it.get("pindah", {})}
	return {}


## Nilai di antara titik jadwal [[jam, nilai], ...] (jam naik terus lewat tengah malam: 25 = 01:00).
static func jadwal(titik: Array, jam: float, bawaan := 0.0) -> float:
	if titik.is_empty():
		return bawaan
	if jam <= float(titik[0][0]):
		return float(titik[0][1])
	for i in range(1, titik.size()):
		var a: Array = titik[i - 1]
		var b: Array = titik[i]
		if jam <= float(b[0]):
			var t := (jam - float(a[0])) / maxf(float(b[0]) - float(a[0]), 1e-4)
			return lerpf(float(a[1]), float(b[1]), t)
	return float(titik[-1][1])
