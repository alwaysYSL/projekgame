## Membangun adegan Godot dari data lokasi (hasil buat_v3.py): Gang Melati (data/adegan.json) dan Jalan Pasar
## (data/pasar/adegan.json). Jalankan dari folder game/:
##   godot --headless --import
##   godot --headless --script res://alat/impor.gd            # atlas, bidang, dunia, dan adegan lokasi semua lokasi
##   godot --headless --script res://alat/impor.gd -- --utama # juga buat ulang adegan/utama.tscn
##   godot --headless --script res://alat/impor.gd -- pasar   # hanya lokasi tertentu
## Per lokasi: data/<..>/atlas/, adegan/<..>/bidang.scn, bidang_pantul.scn, dunia.tscn (selalu ditimpa, isinya dari
## Python) dan adegan/lokasi_<id>.tscn (dunia + warga, pejalan, motor, suara setempat, titik interaksi).
## utama.tscn (pemain, kamera, hujan, UI, pengatur lokasi) hanya dibuat jika belum ada atau diminta dengan --utama,
## supaya suntingan Anda di sana tidak hilang.
extends SceneTree

const UTAMA := "res://adegan/utama.tscn"
## Jalur berkas per lokasi. Gang Melati memakai jalur lama (sebelum ada lokasi kedua).
const LOKASI := {
	"gang": {"data": "res://data/adegan.json", "tekstur": "res://data/tekstur/", "atlas": "res://data/atlas/",
			"bidang": "res://adegan/bidang.scn", "pantul": "res://adegan/bidang_pantul.scn",
			"dunia": "res://adegan/dunia.tscn", "adegan": "res://adegan/lokasi_gang.tscn"},
	"pasar": {"data": "res://data/pasar/adegan.json", "tekstur": "res://data/pasar/tekstur/",
			"atlas": "res://data/pasar/atlas/", "bidang": "res://adegan/pasar/bidang.scn",
			"pantul": "res://adegan/pasar/bidang_pantul.scn", "dunia": "res://adegan/pasar/dunia.tscn",
			"adegan": "res://adegan/lokasi_pasar.tscn"},
}

const LAPIS_DUNIA := 1
const LAPIS_LANTAI := 2
const LAPIS_EFEK := 16

const ATLAS_MAKS := 4096              # sisi atlas paling besar (batas aman tekstur GPU HP)
const LAPIS_PANTUL := 32              # hanya kamera pantulan
const LAPIS_BIDANG := 64              # hanya kamera utama

## Kisi adaptif: bidang boleh memakai kisi lebih jarang bila cahaya lampu diam di titik kisi halus tetap terwakili
## dengan selisih di bawah toleransi (satuan cahaya; 1/255 = 0,0039 = satu tingkat warna paling banyak).
## Di daerah yang bisa dijangkau lampu bergerak (lihat _zona_gerak), jarak titik paling besar `jarak_gerak`.
const KISI_UTAMA := {"jarak": JARAK_TITIK, "toleransi": 0.002, "jarak_gerak": JARAK_TITIK, "lantai": true, "lapis": LAPIS_BIDANG}
## Pantulan digambar setengah resolusi, digeser riak, dan dicampur ke lantai: kisi 3x lebih jarang sudah cukup.
const KISI_PANTUL := {"jarak": JARAK_TITIK, "toleransi": 0.012, "jarak_gerak": JARAK_TITIK * 3.0, "lantai": false, "lapis": LAPIS_PANTUL}
const FAKTOR_KISI := [1e6, 16.0, 8.0, 6.0, 4.0, 3.0, 2.0, 1.5]

const SHADER_BIDANG := ["res://shader/dunia_depan.gdshader", "res://shader/dunia.gdshader", "res://shader/lantai.gdshader"]
const NAMA_BIDANG := ["dinding", "dua_sisi", "lantai"]
const SATU_SISI := 0
const DUA_SISI := 1
const LANTAI := 2
const GOYANG := 1.6                   # simpangan jemuran (unit dunia)
const Z_KAMERA := 360.0               # posisi z kamera (dunia Godot); kamera menghadap -z
## Jarak titik sudut kisi (unit dunia). Cahaya lampu meredup sepanjang 60-330 unit, jadi 12 unit sudah halus.
const JARAK_TITIK := 12.0
## Lebar kolom kelompok menurut jarak ke kamera: [jarak paling jauh, lebar]. Bidang dekat hanya terlihat di
## rentang x yang sempit, jadi kolomnya sempit supaya yang di luar layar tidak ikut digambar.
const KOLOM := [[200.0, 160.0], [520.0, 320.0], [1100.0, 640.0], [INF, 1e6]]
const SHADER_KABEL := "res://shader/kabel.gdshader"
const SHADER_RIAK := "res://shader/riak.gdshader"

var _atlas := {}
var _atlas_berubah := false
# jalur lokasi yang sedang dibangun (lihat LOKASI)
var TEKSTUR := ""
var ATLAS := ""
var BIDANG := ""
var BIDANG_PANTUL := ""
var DUNIA := ""


func _init() -> void:
	var argumen := OS.get_cmdline_user_args()
	var pilih: Array = []
	for a in argumen:
		if LOKASI.has(a):
			pilih.append(a)
	if pilih.is_empty():
		pilih = LOKASI.keys()
	DirAccess.make_dir_recursive_absolute("res://adegan")
	for id in pilih:
		var j: Dictionary = LOKASI[id]
		if not FileAccess.file_exists(j.data):
			push_warning("Lokasi %s: %s belum ada, dilewati (jalankan buat_v3.py)" % [id, j.data])
			continue
		var d = JSON.parse_string(FileAccess.get_file_as_string(j.data))
		if not d is Dictionary:
			push_error("Tidak bisa membaca " + j.data)
			quit(1)
			return
		print("== lokasi ", id)
		TEKSTUR = j.tekstur
		ATLAS = j.atlas
		BIDANG = j.bidang
		BIDANG_PANTUL = j.pantul
		DUNIA = j.dunia
		_atlas = {}
		_atlas_berubah = false
		DirAccess.make_dir_recursive_absolute(BIDANG.get_base_dir())
		if not _buat_atlas(d):
			quit(1)
			return
		_simpan(_bangun_bidang(d, KISI_UTAMA), BIDANG)
		_simpan(_bangun_bidang(d, KISI_PANTUL), BIDANG_PANTUL)
		_simpan(_bangun_dunia(d), DUNIA)
		_simpan(_bangun_lokasi(d, id), j.adegan)
	if "--utama" in argumen or not FileAccess.file_exists(UTAMA):
		_simpan(_bangun_utama(), UTAMA)
	quit()


# ------------------------------------------------------------------ bantu
static func g(v: Array) -> Vector3:
	return Vector3(v[0], v[1], -v[2])


## Simpan adegan, tetapi hanya bila isinya sungguh berubah. Godot memberi nomor acak baru ke setiap node
## (unique_id) dan sumber daya (id) setiap kali adegan disimpan, jadi tanpa ini setiap impor mengubah semua berkas
## adegan dan git mencatat perubahan yang bukan perubahan.
##   .tscn (teks): disimpan ke berkas sementara, lalu dibandingkan dengan yang lama tanpa nomor acak itu.
##   .scn (biner, mesh gabungan): sidik isi (mesh, bahan, lapis) disimpan sebagai meta "sidik" di mesh pertama dan
##   dibandingkan dengan sidik berkas lama (lihat _mesh_pertama).
func _simpan(root: Node, path: String) -> void:
	_milik(root, root)
	var biner := path.ends_with(".scn")
	if biner:
		var sidik := _sidik(root)
		if sidik != "" and _sidik_berkas(path) == sidik:
			print("%s: tidak berubah" % path)
			root.free()
			return
		_mesh_pertama(root).set_meta("sidik", sidik)
	var ps := PackedScene.new()
	var err := ps.pack(root)
	root.free()
	if err != OK:
		print("%s: GAGAL %d" % [path, err])
		return
	if biner:
		err = ResourceSaver.save(ps, path, ResourceSaver.FLAG_COMPRESS)
		print("%s: %s" % [path, "tersimpan" if err == OK else "GAGAL %d" % err])
		return
	var sementara := path.get_basename() + ".baru.tscn"
	err = ResourceSaver.save(ps, sementara)
	if err != OK:
		print("%s: GAGAL %d" % [path, err])
		return
	if FileAccess.file_exists(path) and _tanpa_nomor(FileAccess.get_file_as_string(path)) == _tanpa_nomor(FileAccess.get_file_as_string(sementara)):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(sementara))
		print("%s: tidak berubah" % path)
		return
	err = DirAccess.rename_absolute(ProjectSettings.globalize_path(sementara), ProjectSettings.globalize_path(path))
	print("%s: %s" % [path, "tersimpan" if err == OK else "GAGAL %d" % err])


## Teks adegan tanpa nomor acak: unique_id node dan akhiran acak id sumber daya ("3_u8x61", "Environment_5wxti").
func _tanpa_nomor(teks: String) -> String:
	var re := RegEx.new()
	re.compile(" unique_id=\\d+")
	teks = re.sub(teks, "", true)
	re.compile("((?:ExtResource|SubResource)\\(\"|\\bid=\")([^\"]*)_[a-z0-9]{5}\"")
	return re.sub(teks, "$1$2\"", true)


## Sidik isi adegan mesh gabungan: nama, lapis, data mesh, shader, dan parameter bahan setiap MeshInstance3D.
func _sidik(root: Node) -> String:
	var h := HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		h.update(("%s|%d|%d" % [root.get_path_to(mi), mi.layers, mi.cast_shadow]).to_utf8_buffer())
		for i in mi.mesh.get_surface_count():
			h.update(var_to_bytes(mi.mesh.surface_get_arrays(i)))
		h.update(var_to_bytes(mi.mesh.get_aabb()))
		var bahan := mi.material_override as ShaderMaterial
		if bahan:
			h.update(bahan.shader.resource_path.to_utf8_buffer())
			for u in bahan.shader.get_shader_uniform_list():
				var v = bahan.get_shader_parameter(u.name)
				h.update((String(u.name) + "=" + (v.resource_path if v is Resource else var_to_str(v))).to_utf8_buffer())
	return h.finish().hex_encode()


func _sidik_berkas(path: String) -> String:
	if not ResourceLoader.exists(path):
		return ""
	var ps := ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene
	if ps == null:
		return ""
	var n := ps.instantiate()
	var mesh := _mesh_pertama(n)
	var sidik := String(mesh.get_meta("sidik", "")) if mesh else ""
	n.free()
	return sidik


## Sidik disimpan di mesh pertama, bukan di node akar: meta di node akar ikut tertulis sebagai timpaan di adegan
## yang memasang adegan ini (dunia.tscn).
func _mesh_pertama(root: Node) -> Mesh:
	var daftar := root.find_children("*", "MeshInstance3D", true, false)
	return (daftar[0] as MeshInstance3D).mesh if not daftar.is_empty() else null


func _milik(n: Node, root: Node) -> void:
	for c in n.get_children():
		c.owner = root
		if c.scene_file_path.is_empty():
			_milik(c, root)


func _node(nama: String, induk: Node, kelas := "Node3D", skrip := "") -> Node:
	var n: Node = ClassDB.instantiate(kelas)
	if skrip != "":
		n.set_script(load(skrip))
	n.name = nama
	induk.add_child(n)
	return n


# ------------------------------------------------------------------ atlas tekstur
## Menyatukan semua tekstur bidang ke satu gambar besar (atlas) supaya seluruh bidang dunia bisa digambar dengan
## beberapa draw call saja (lihat skrip/bidang_dunia.gd). Setiap tekstur diberi tepi 1 piksel yang menyalin piksel
## pinggirnya, jadi hasil baca di tepi sama dengan tekstur terpisah (repeat_disable).
## Hasil: data/atlas/dunia_N.png (warna), data/atlas/emisi.png (emisi), serta _atlas:
##   {"halaman": [{"ukuran": [w, h]}], "petak": {"q000.png": [halaman, x, y, w, h]},
##    "ukuran_emisi": [w, h], "petak_emisi": {"q000.png": [x, y, w, h]}}
func _buat_atlas(d: Dictionary) -> bool:
	var nama: Array[String] = []
	var gambar := {}
	for q in d.quads:
		if gambar.has(q.tekstur):
			continue
		var jalur_g := ProjectSettings.globalize_path(TEKSTUR + q.tekstur)
		var g := Image.load_from_file(jalur_g) if FileAccess.file_exists(jalur_g) else null
		if g == null:
			# tekstur lepas tidak ikut di repo: tanpa itu atlas yang ada tidak boleh ditimpa
			push_error("Tekstur %s%s tidak ada. Jalankan dulu dari akar repo: python aset/buat_v3.py --cepat" % [TEKSTUR, q.tekstur])
			return false
		g.convert(Image.FORMAT_RGBA8)
		gambar[q.tekstur] = g
		nama.append(q.tekstur)
	# yang tinggi dulu, lalu yang lebar: susunan lebih rapat
	nama.sort_custom(func(a: String, b: String) -> bool:
		var ga: Image = gambar[a]
		var gb: Image = gambar[b]
		if ga.get_height() != gb.get_height():
			return ga.get_height() > gb.get_height()
		if ga.get_width() != gb.get_width():
			return ga.get_width() > gb.get_width()
		return a < b)
	var garis: Array = []                    # per halaman: daftar [x, y, lebar] (garis langit)
	var petak := {}
	var tinggi: Array[int] = []
	for n in nama:
		var g: Image = gambar[n]
		var w := g.get_width() + 2
		var h := g.get_height() + 2
		if w > ATLAS_MAKS or h > ATLAS_MAKS:
			push_error("Tekstur %s lebih besar dari atlas (%d)" % [n, ATLAS_MAKS])
			continue
		var hal := 0
		while true:
			if hal == garis.size():
				garis.append([[0, 0, ATLAS_MAKS]])
				tinggi.append(0)
			var pos := _taruh(garis[hal], w, h)
			if pos.x >= 0:
				petak[n] = [hal, pos.x + 1, pos.y + 1, w - 2, h - 2]
				tinggi[hal] = maxi(tinggi[hal], pos.y + h)
				break
			hal += 1
	DirAccess.make_dir_recursive_absolute(ATLAS)
	var halaman: Array = []
	for hal in garis.size():
		var t := mini(ATLAS_MAKS, ceili(tinggi[hal] / 4.0) * 4)
		var warna := Image.create(ATLAS_MAKS, t, false, Image.FORMAT_RGBA8)
		for n in nama:
			var r: Array = petak.get(n, [])
			if not r.is_empty() and r[0] == hal:
				_tempel(warna, gambar[n], r[1], r[2])
		_tulis_png(warna, "%sdunia_%d.png" % [ATLAS, hal])
		halaman.append({"ukuran": [ATLAS_MAKS, t]})
		print("atlas %d: %dx%d" % [hal, ATLAS_MAKS, t])

	# atlas emisi (abu-abu 8 bit) disusun sendiri supaya kecil: hanya sebagian tekstur yang beremisi.
	# Petak 4x4 di pojok kiri atas dibiarkan hitam: bidang tanpa emisi membaca titik (2, 2).
	var garis_e: Array = [[0, 0, ATLAS_MAKS]]
	_taruh(garis_e, 4, 4)
	var petak_e := {}
	var gambar_e := {}
	var tinggi_e := 4
	for n in nama:
		var jalur := ProjectSettings.globalize_path(TEKSTUR + n.replace(".png", "_emisi.png"))
		if not petak.has(n) or not FileAccess.file_exists(jalur):
			continue
		var e := Image.load_from_file(jalur)
		if e.get_size() != (gambar[n] as Image).get_size():
			push_error("Ukuran emisi berbeda: " + n)
			continue
		e.convert(Image.FORMAT_L8)           # berkas emisi abu-abu 8 bit
		var pos := _taruh(garis_e, e.get_width() + 2, e.get_height() + 2)
		if pos.x < 0:
			push_error("Atlas emisi penuh: " + n)
			continue
		gambar_e[n] = e
		petak_e[n] = [pos.x + 1, pos.y + 1, e.get_width(), e.get_height()]
		tinggi_e = maxi(tinggi_e, pos.y + e.get_height() + 2)
	tinggi_e = mini(ATLAS_MAKS, ceili(tinggi_e / 4.0) * 4)
	var emisi := Image.create(ATLAS_MAKS, tinggi_e, false, Image.FORMAT_L8)
	for n in petak_e:
		_tempel(emisi, gambar_e[n], petak_e[n][0], petak_e[n][1])
	_tulis_png(emisi, ATLAS + "emisi.png")
	print("atlas emisi: %dx%d, %d tekstur" % [ATLAS_MAKS, tinggi_e, petak_e.size()])
	print("atlas: %d tekstur, %d halaman" % [petak.size(), halaman.size()])
	_atlas = {"halaman": halaman, "petak": petak, "ukuran_emisi": [ATLAS_MAKS, tinggi_e], "petak_emisi": petak_e}
	# atlas baru harus diimpor dulu sebelum bisa dipakai material bidang
	var perlu := false
	var berkas: Array[String] = [ATLAS + "emisi.png"]
	for hal in halaman.size():
		berkas.append("%sdunia_%d.png" % [ATLAS, hal])
	for b in berkas:
		perlu = perlu or _atlas_berubah or not ResourceLoader.exists(b)
	if perlu:
		print("mengimpor atlas ...")
		OS.execute(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"), "--import"])
	for b in berkas:
		if not ResourceLoader.exists(b):
			push_error("Atlas belum terimpor. Jalankan: godot --headless --import, lalu ulangi.")
			return false
	return true


## Tulis PNG hanya bila isinya berubah, supaya hasil impor Godot yang lama tetap berlaku.
func _tulis_png(g: Image, jalur: String) -> void:
	var data := g.save_png_to_buffer()
	if FileAccess.file_exists(jalur) and FileAccess.get_file_as_bytes(jalur) == data:
		return
	var f := FileAccess.open(jalur, FileAccess.WRITE)
	f.store_buffer(data)
	f.close()
	_atlas_berubah = true


## Cari tempat w x h di garis langit (paling bawah, lalu paling kiri). Mengembalikan (-1, -1) bila halaman penuh.
func _taruh(garis: Array, w: int, h: int) -> Vector2i:
	var pilih := -1
	var py := 0
	for i in garis.size():
		var x: int = garis[i][0]
		if x + w > ATLAS_MAKS:
			break
		var y := 0
		var k := i
		while k < garis.size() and garis[k][0] < x + w:
			y = maxi(y, garis[k][1])
			k += 1
		if y + h <= ATLAS_MAKS and (pilih < 0 or y < py):
			pilih = i
			py = y
	if pilih < 0:
		return Vector2i(-1, -1)
	var px: int = garis[pilih][0]
	var kanan := px + w
	# ruas baru menggantikan ruas-ruas yang tertutup
	var baru: Array = []
	for i in garis.size():
		var x0: int = garis[i][0]
		var x1: int = x0 + garis[i][2]
		if x1 <= px or x0 >= kanan:
			baru.append(garis[i])
			continue
		if x0 < px:
			baru.append([x0, garis[i][1], px - x0])
		if x1 > kanan:
			baru.append([kanan, garis[i][1], x1 - kanan])
	baru.append([px, py + h, w])
	baru.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	garis.assign(baru)
	return Vector2i(px, py)


## Salin gambar ke atlas di (x, y) dan ulangi piksel pinggirnya 1 piksel ke luar.
func _tempel(atlas: Image, g: Image, x: int, y: int) -> void:
	var w := g.get_width()
	var h := g.get_height()
	atlas.blit_rect(g, Rect2i(0, 0, w, h), Vector2i(x, y))
	atlas.blit_rect(g, Rect2i(0, 0, w, 1), Vector2i(x, y - 1))
	atlas.blit_rect(g, Rect2i(0, h - 1, w, 1), Vector2i(x, y + h))
	atlas.blit_rect(g, Rect2i(0, 0, 1, h), Vector2i(x - 1, y))
	atlas.blit_rect(g, Rect2i(w - 1, 0, 1, h), Vector2i(x + w, y))
	atlas.blit_rect(g, Rect2i(0, 0, 1, 1), Vector2i(x - 1, y - 1))
	atlas.blit_rect(g, Rect2i(w - 1, 0, 1, 1), Vector2i(x + w, y - 1))
	atlas.blit_rect(g, Rect2i(0, h - 1, 1, 1), Vector2i(x - 1, y + h))
	atlas.blit_rect(g, Rect2i(w - 1, h - 1, 1, 1), Vector2i(x + w, y + h))


# ------------------------------------------------------------------ bidang dunia (mesh gabungan)
class Isi:
	var pos := PackedVector3Array()
	var nrm := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()      # posisi di atlas emisi
	var data := PackedFloat32Array()
	var cahaya := PackedByteArray()      # cahaya lampu panggang, rgba float 16 bit
	var idx := PackedInt32Array()



## Lampu yang cahayanya dipanggang ke titik sudut: diam dan tidak berkedip.
static func _dipanggang(l: Dictionary) -> bool:
	return l.kedip == 0.0 and l.jangkauan > 0.0


## Cahaya semua lampu panggang di titik P (koordinat Python) dengan normal N. Harus sama dengan putaran_lampu()
## di shader/cahaya.gdshaderinc.
static func _cahaya_panggang(lampu: Array, P: Vector3, N: Vector3, papan: bool) -> Vector3:
	var L := Vector3.ZERO
	for l in lampu:
		var d: Vector3 = l[0] - P
		var d2 := d.length_squared()
		var w: float = l[1]
		if d2 * w * w >= 1.0:
			continue
		var inv := 1.0 / sqrt(d2 + 1e-6)
		var t := 1.0 - d2 * inv * w
		var ndl := N.dot(d * inv)
		ndl = 0.55 + 0.45 * absf(ndl) if papan else clampf(ndl * 0.85 + 0.15, 0.0, 1.0)
		L += l[2] * (t * t * ndl)
	return L


## Daerah yang bisa dijangkau lampu bergerak di utama.tscn (lampu tokoh, lampu depan dua motor), sebagai ruas garis
## [awal, akhir, jangkauan] dalam koordinat Python. Lampu bergerak yang ditambahkan di tempat lain tetap benar,
## hanya dihitung di kisi yang mungkin lebih jarang.
static func _zona_gerak(d: Dictionary) -> Array:
	var k: Dictionary = d.kendaraan
	var y: float = d.jalan.aspal_y + 34.0
	var r := 170.0 + 30.0                 # jangkauan lampu motor + posisi lampu di depan motor
	var x0: float = float(d.info.get("mulai", 0.0)) - 200.0
	var zona := [[Vector3(x0, 72.0, -34.0), Vector3(float(d.info.end) + 200.0, 72.0, -34.0), 95.0 + 12.0]]  # lampu tokoh
	for kunci in k:
		var s = k[kunci]
		if not s is Dictionary:
			continue
		if s.has("z_mulai"):                                                                        # jalan samping
			zona.append([Vector3(s.x, y, s.z_mulai), Vector3(s.x, y, s.z_lajur + s.jari), r])
			zona.append([Vector3(s.x, y, s.z_lajur + s.jari), Vector3(s.x + s.jari, y, s.z_lajur), r])   # tikungan
			zona.append([Vector3(s.x + s.jari, y, s.z_lajur), Vector3(s.x_akhir, y, s.z_lajur), r])
		elif s.has("x_mulai") and s.has("z"):                                                       # lajur jalan utama
			zona.append([Vector3(s.x_akhir, y, s.z), Vector3(s.x_mulai, y, s.z), r])
	return zona


static func _di_zona(zona: Array, p: Vector3) -> bool:
	for z in zona:
		var a: Vector3 = z[0]
		var ab: Vector3 = z[1] - a
		var t := clampf((p - a).dot(ab) / maxf(ab.length_squared(), 1e-6), 0.0, 1.0)
		if (a + ab * t).distance_squared_to(p) < z[2] * z[2]:
			return true
	return false


## Jumlah sel kisi (u, v) untuk satu bidang. nu0 x nv0 = kisi halus. Lihat KISI_UTAMA.
func _resolusi(p0: Vector3, eu: Vector3, ev: Vector3, nu0: int, nv0: int, n_py: Vector3, papan: bool,
		lampu: Array, zona: Array, o: Dictionary) -> Vector2i:
	if o.toleransi <= 0.0 or (nu0 == 1 and nv0 == 1):
		return Vector2i(nu0, nv0)
	var halus: Array[Vector3] = []
	var gerak := false
	for j in nv0 + 1:
		for i in nu0 + 1:
			var t := p0 + eu * (float(i) / nu0) + ev * (float(j) / nv0)
			var py := Vector3(t.x, t.y, -t.z)
			halus.append(_cahaya_panggang(lampu, py, n_py, papan))
			gerak = gerak or _di_zona(zona, py)
	var skala_gerak: float = o.jarak_gerak / o.jarak
	for f: float in FAKTOR_KISI:
		if gerak and f > skala_gerak + 1e-6:
			continue
		var nu := maxi(1, ceili(nu0 / f))
		var nv := maxi(1, ceili(nv0 / f))
		if nu >= nu0 and nv >= nv0:
			break
		var jarang: Array[Vector3] = []
		for j in nv + 1:
			for i in nu + 1:
				var t := p0 + eu * (float(i) / nu) + ev * (float(j) / nv)
				jarang.append(_cahaya_panggang(lampu, Vector3(t.x, t.y, -t.z), n_py, papan))
		var cukup := true
		for j in nv0 + 1:
			var gv := float(j) / nv0 * nv
			var cj := mini(int(gv), nv - 1)
			var tv := gv - cj
			for i in nu0 + 1:
				var gu := float(i) / nu0 * nu
				var ci := mini(int(gu), nu - 1)
				var tu := gu - ci
				var a := jarang[cj * (nu + 1) + ci]
				var b := jarang[cj * (nu + 1) + ci + 1]
				var c := jarang[(cj + 1) * (nu + 1) + ci]
				var dd := jarang[(cj + 1) * (nu + 1) + ci + 1]
				# sama dengan perataan GPU di dua segitiga sel: (a, b, d) dan (a, d, c)
				var l := a + (b - a) * tu + (dd - b) * tv if tu >= tv else a + (dd - c) * tu + (c - a) * tv
				var e := (l - halus[j * (nu0 + 1) + i]).abs()
				if maxf(e.x, maxf(e.y, e.z)) > o.toleransi:
					cukup = false
					break
			if not cukup:
				break
		if cukup:
			return Vector2i(nu, nv)
	return Vector2i(nu0, nv0)


static func _kolom(jarak: float) -> Array:
	for i in KOLOM.size():
		if jarak < KOLOM[i][0]:
			return [i, KOLOM[i][1]]
	return [KOLOM.size() - 1, KOLOM[-1][1]]


## Semua bidang dunia (dinding, atap, papan, lantai) sebagai beberapa mesh gabungan, disimpan ke adegan/bidang.scn.
##
## Dulu setiap bidang adalah satu MeshInstance3D dengan material sendiri (423 bidang, lebih dari 600 draw call per
## frame untuk layar + pantulan); di HP, menyusun dan mengirim draw call sebanyak itu memakan sekitar 10 ms CPU per
## frame. Karena semua tekstur ada di satu atlas, bidang dengan shader yang sama digabung per kelompok:
##   - jenis: dinding satu sisi (sisi belakang dibuang GPU), bidang dua sisi (papan, daun, jemuran), lantai
##   - kolom x (lihat KOLOM), supaya kelompok di luar layar tidak ikut digambar
## Segitiga di dalam mesh diurutkan dari depan ke belakang: piksel yang tertutup ditolak uji kedalaman sebelum
## shader piksel berjalan.
## Cahaya lampu dihitung per titik sudut (shader/dunia_inti.gdshaderinc), jadi setiap bidang dipecah menjadi kisi
## titik sudut berjarak JARAK_TITIK (sampai 4x lebih jarang untuk bidang jauh).
## UV = posisi di atlas warna, UV2 = posisi di atlas emisi. Data per titik sudut di CUSTOM0: x = kebasahan lantai, y = goyangan (jemuran) x posisi v, z = 1 untuk papan
## yang selalu menghadap kamera (billboard). CUSTOM1 = cahaya lampu diam yang tidak berkedip ("dipanggang"):
## dihitung di sini sekali, jadi GPU tidak mengulanginya untuk setiap titik sudut setiap frame.
func _bangun_bidang(d: Dictionary, o: Dictionary) -> Node3D:
	var root := Node3D.new()
	root.name = "Bidang"
	var quads: Array = d.quads
	var petak: Dictionary = _atlas.petak
	var halaman: Array = _atlas.halaman
	var petak_e: Dictionary = _atlas.petak_emisi
	var uk_e: Array = _atlas.ukuran_emisi
	var lampu: Array = []                 # [posisi, 1 / jangkauan, warna x energi]
	for l in d.lampu:
		if _dipanggang(l):
			lampu.append([Vector3(l.pos[0], l.pos[1], l.pos[2]), 1.0 / l.jangkauan,
					Vector3(l.warna[0], l.warna[1], l.warna[2]) * l.energi])
	# untuk memilih kerapatan kisi: semua lampu diam, yang berkedip dihitung pada puncak kedipnya
	var lampu_diam: Array = []
	for l in d.lampu:
		if l.jangkauan > 0.0:
			lampu_diam.append([Vector3(l.pos[0], l.pos[1], l.pos[2]), 1.0 / l.jangkauan,
					Vector3(l.warna[0], l.warna[1], l.warna[2]) * l.energi * (1.0 + l.kedip)])
	var zona := _zona_gerak(d)

	# 1. daftar potongan: [jarak ke kamera, nomor bidang, u0, u1, v0, v1, nu, nv]
	var daftar: Array = []
	for i in quads.size():
		var q: Dictionary = quads[i]
		if not petak.has(q.tekstur):
			push_error("Bidang %d: tekstur %s tidak ada di atlas" % [i, q.tekstur])
			continue
		var p0 := g(q.p0)
		var eu := g(q.eu)
		var ev := g(q.ev)
		var dekat := maxf(maxf(p0.z, p0.z + eu.z), maxf(p0.z + ev.z, p0.z + eu.z + ev.z))
		# bidang jauh tampak kecil di layar: titik sudutnya boleh lebih jarang (sampai 4x pada kedalaman 4x)
		if q.jenis == "lantai" and not o.lantai:
			continue
		var jarak: float = o.jarak * clampf((Z_KAMERA - dekat) / 360.0, 1.0, 4.0)
		var n_q := -eu.cross(ev).normalized()
		var n_cahaya := Vector3(n_q.x, n_q.y, -n_q.z)
		if q.jenis == "lantai":
			n_cahaya = Vector3(0, 1, 0)
		elif q.jenis == "billboard":
			n_cahaya = Vector3(0, 0, -1)
		var res := _resolusi(p0, eu, ev, maxi(1, ceili(eu.length() / jarak)), maxi(1, ceili(ev.length() / jarak)),
				n_cahaya, q.jenis == "billboard", lampu_diam, zona, o)
		var nu := res.x
		var nv := res.y
		# sel per potongan, per arah (kisi adaptif bisa berbeda kerapatan di u dan v)
		var lebar_kolom: float = _kolom(Z_KAMERA - dekat)[1]
		var ku := maxi(1, floori(lebar_kolom / (eu.length() / nu)))
		var kv := maxi(1, floori(lebar_kolom / (ev.length() / nv)))
		for u0 in range(0, nu, ku):
			for v0 in range(0, nv, kv):
				var u1 := mini(u0 + ku, nu)
				var v1 := mini(v0 + kv, nv)
				var z := -INF
				for s in [Vector2(u0, v0), Vector2(u1, v0), Vector2(u0, v1), Vector2(u1, v1)]:
					z = maxf(z, p0.z + eu.z * s.x / nu + ev.z * s.y / nv)
				daftar.append([Z_KAMERA - z, i, u0, u1, v0, v1, nu, nv])
	daftar.sort_custom(func(a: Array, b: Array) -> bool:
		return a[0] < b[0] if a[0] != b[0] else a[1] < b[1])

	# 2. isi kelompok menurut urutan itu (depan ke belakang)
	var isi := {}                         # [jenis, halaman, pita jarak, kolom] -> Isi
	for c in daftar:
		var q: Dictionary = quads[c[1]]
		var r: Array = petak[q.tekstur]
		var hal: int = r[0]
		var uk: Array = halaman[hal].ukuran
		var p0 := g(q.p0)
		var eu := g(q.eu)
		var ev := g(q.ev)
		var n := -eu.cross(ev).normalized()    # normal versi Python (eu x ev) setelah sumbu z dibalik
		var jenis := LANTAI if q.jenis == "lantai" else (DUA_SISI if q.dua_sisi else SATU_SISI)
		if q.jenis == "lantai" and q.dua_sisi:
			push_warning("Bidang %d: lantai dua sisi digambar satu sisi" % c[1])
		var u0: int = c[2]
		var u1: int = c[3]
		var v0: int = c[4]
		var v1: int = c[5]
		var nu: int = c[6]
		var nv: int = c[7]
		var tengah := p0 + eu * ((u0 + u1) * 0.5 / nu) + ev * ((v0 + v1) * 0.5 / nv)
		var kol := _kolom(c[0])
		var kunci := [jenis, hal, kol[0], floori(tengah.x / kol[1])]
		var k: Isi = isi.get(kunci)
		if k == null:
			k = Isi.new()
			isi[kunci] = k
		var basah: float = q.basah
		var goyang := GOYANG if q.get("tag", "") == "goyang" else 0.0
		var papan := 1.0 if q.jenis == "billboard" else 0.0
		var su: float = r[3] / float(uk[0])
		var sv: float = r[4] / float(uk[1])
		var ou: float = r[1] / float(uk[0])
		var ov: float = r[2] / float(uk[1])
		# atlas emisi: bidang tanpa emisi membaca titik hitam di (2, 2)
		var re: Array = petak_e.get(q.tekstur, [2, 2, 0, 0])
		var oe := Vector2(re[0] / float(uk_e[0]), re[1] / float(uk_e[1]))
		var se := Vector2(re[2] / float(uk_e[0]), re[3] / float(uk_e[1]))
		# normal untuk cahaya, seperti di shader: lantai ke atas, papan menghadap kamera, lainnya normal bidang
		var n_py := Vector3(n.x, n.y, -n.z)
		if jenis == LANTAI:
			n_py = Vector3(0, 1, 0)
		elif papan > 0.5:
			n_py = Vector3(0, 0, -1)
		# lampu yang menjangkau potongan ini (kotak potongan diperbesar sejauh jangkauan)
		var kotak := AABB(p0 + eu * (float(u0) / nu) + ev * (float(v0) / nv), Vector3.ZERO)
		for sd in [Vector2(u1, v0), Vector2(u0, v1), Vector2(u1, v1)]:
			kotak = kotak.expand(p0 + eu * (sd.x / nu) + ev * (sd.y / nv))
		var dekat_l: Array = lampu.filter(func(l: Array) -> bool:
			var pl: Vector3 = l[0]
			return kotak.grow(1.0 / l[1]).has_point(Vector3(pl.x, pl.y, -pl.z)))
		var lu := u1 - u0 + 1
		var lv := v1 - v0 + 1
		var awal := k.pos.size()
		var m := awal
		k.pos.resize(awal + lu * lv)
		k.nrm.resize(awal + lu * lv)
		k.uv.resize(awal + lu * lv)
		k.uv2.resize(awal + lu * lv)
		k.data.resize((awal + lu * lv) * 4)
		k.cahaya.resize((awal + lu * lv) * 8)
		for j in range(v0, v1 + 1):
			var fv := float(j) / nv
			var baris := p0 + ev * fv
			for i in range(u0, u1 + 1):
				var fu := float(i) / nu
				k.pos[m] = baris + eu * fu
				k.nrm[m] = n
				k.uv[m] = Vector2(ou + su * fu, ov + sv * fv)
				k.uv2[m] = oe + se * Vector2(fu, fv)
				k.data[m * 4] = basah
				k.data[m * 4 + 1] = goyang * fv
				k.data[m * 4 + 2] = papan
				var titik := k.pos[m]
				var ch := _cahaya_panggang(dekat_l, Vector3(titik.x, titik.y, -titik.z), n_py, papan > 0.5 and jenis != LANTAI)
				k.cahaya.encode_half(m * 8, ch.x)
				k.cahaya.encode_half(m * 8 + 2, ch.y)
				k.cahaya.encode_half(m * 8 + 4, ch.z)
				m += 1
		# segitiga (a, b, d) dan (a, d, c): searah jarum jam dilihat dari depan (sisi depan di Godot)
		var t := k.idx.size()
		k.idx.resize(t + (lu - 1) * (lv - 1) * 6)
		for j in lv - 1:
			var a := awal + j * lu
			for i in lu - 1:
				k.idx[t] = a
				k.idx[t + 1] = a + 1
				k.idx[t + 2] = a + lu + 1
				k.idx[t + 3] = a
				k.idx[t + 4] = a + lu + 1
				k.idx[t + 5] = a + lu
				t += 6
				a += 1

	# 3. satu mesh per kelompok; material dibagi per (jenis, halaman atlas)
	var bahan := {}
	var kunci_urut := isi.keys()
	kunci_urut.sort()
	var titik := 0
	var segitiga := 0
	for kunci: Array in kunci_urut:
		var k: Isi = isi[kunci]
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = k.pos
		arr[Mesh.ARRAY_NORMAL] = k.nrm
		arr[Mesh.ARRAY_TEX_UV] = k.uv
		arr[Mesh.ARRAY_TEX_UV2] = k.uv2
		arr[Mesh.ARRAY_CUSTOM0] = k.data
		arr[Mesh.ARRAY_CUSTOM1] = k.cahaya
		arr[Mesh.ARRAY_INDEX] = k.idx
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {},
				(Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
				| (Mesh.ARRAY_CUSTOM_RGBA_HALF << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT))
		mesh.custom_aabb = mesh.get_aabb().grow(4.0)      # jemuran bergoyang sedikit keluar dari kotaknya
		var kb := [kunci[0], kunci[1]]
		if not bahan.has(kb):
			var b := ShaderMaterial.new()
			b.shader = load(SHADER_BIDANG[kunci[0]])
			b.set_shader_parameter("tekstur", load("%sdunia_%d.png" % [ATLAS, kunci[1]]))
			b.set_shader_parameter("emisi", load(ATLAS + "emisi.png"))
			bahan[kb] = b
		var mi := _node("%s_%d_%d_%d" % [NAMA_BIDANG[kunci[0]], kunci[1], kunci[2], kunci[3]], root, "MeshInstance3D") as MeshInstance3D
		mi.mesh = mesh
		mi.material_override = bahan[kb]
		mi.layers = LAPIS_LANTAI if kunci[0] == LANTAI else o.lapis
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		titik += k.pos.size()
		segitiga += k.idx.size() / 3
	print("bidang: %d bidang -> %d mesh gabungan, %d titik sudut, %d segitiga, %d lampu dipanggang" % [quads.size(), isi.size(), titik, segitiga, lampu.size()])
	return root


# ------------------------------------------------------------------ dunia (statis, dari Python)
func _bangun_dunia(d: Dictionary) -> Node3D:
	var root := Node3D.new()
	root.name = "Dunia"
	_node("Pencahayaan", root, "Node", "res://skrip/pencahayaan.gd")

	# bidang (dinding, lantai, papan): mesh gabungan di adegan/bidang.scn
	var bidang := (ResourceLoader.load(BIDANG, "", ResourceLoader.CACHE_MODE_REPLACE) as PackedScene).instantiate()
	bidang.name = "Bidang"
	root.add_child(bidang)

	var lampu := _node("Lampu", root)
	for i in d.lampu.size():
		var l: Dictionary = d.lampu[i]
		var n := _node("lampu_%02d" % i, lampu, "Node3D", "res://skrip/lampu.gd")
		n.position = g(l.pos)
		n.set("warna", Color(l.warna[0], l.warna[1], l.warna[2]))
		n.set("jangkauan", l.jangkauan)
		n.set("energi", l.energi)
		n.set("kedip", l.kedip)
		if _dipanggang(l):
			n.set("panggang", PackedFloat32Array([l.pos[0], l.pos[1], l.pos[2], l.jangkauan,
					l.warna[0], l.warna[1], l.warna[2], l.energi]))

	var bayang := _node("Bayangan", root)
	for i in d.bayangan.size():
		var b: Dictionary = d.bayangan[i]
		var n := _node("bayangan_%02d" % i, bayang, "Node3D", "res://skrip/bayangan.gd")
		n.position = Vector3(b.x, 0, -b.z)
		n.set("rx", b.rx)
		n.set("rz", b.rz)
		n.set("kuat", b.kuat)

	_kabel(d, root)
	_warga(d, root)
	var perc := _node("Percikan", root, "Node3D", "res://skrip/percikan.gd")
	var u: Array = d.info.get("uap_bakso", [])
	if u.size() == 3:
		var uap := _node("UapBakso", root, "CPUParticles3D", "res://skrip/uap.gd") as CPUParticles3D
		uap.position = Vector3(u[0], u[1], -u[2])
		uap.layers = LAPIS_EFEK
	return root


func _kabel(d: Dictionary, root: Node) -> void:
	var v := PackedVector3Array()
	for k in d.kabel:
		var titik: Array = k.titik
		for i in titik.size() - 1:
			v.append(g(titik[i]))
			v.append(g(titik[i + 1]))
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, arr)
	var mi := _node("Kabel", root, "MeshInstance3D") as MeshInstance3D
	mi.mesh = mesh
	var m := ShaderMaterial.new()
	m.shader = load(SHADER_KABEL)
	mi.material_override = m
	mi.layers = LAPIS_EFEK
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _warga(d: Dictionary, root: Node) -> void:
	var induk := _node("Warga", root)
	for i in d.warga.size():
		var w: Dictionary = d.warga[i]
		var s := _node("%02d_%s" % [i, w.animasi], induk, "MeshInstance3D", "res://skrip/sprite_anim.gd")
		s.position = Vector3(w.x, w.y, -w.z)
		s.set("animasi", w.animasi)
		s.set("fps", w.fps)
		s.set("frame_mulai", w.mulai)
		s.set("balik", w.balik)
		s.set("skala", w.get("skala", 1.0))
		if w.bayangan > 0:
			var b := _node("Bayangan", s, "Node3D", "res://skrip/bayangan.gd")
			b.position = Vector3(0, 0, -1)
			b.set("kuat", w.bayangan)
		if String(w.get("id", "")) != "":
			_interaktif(s, w.id, 0.0)


## Titik interaksi (cerita/cerita.json) sebagai anak node. tinggi = tinggi ikon di atas titik node.
func _interaktif(induk: Node, id: String, x: float, tinggi := 100.0) -> Node:
	var it := _node("Interaksi", induk, "Node3D", "res://skrip/interaktif.gd")
	it.position = Vector3(x, 0, 0)
	it.set("id", id)
	it.set("tinggi_ikon", tinggi)
	return it


# ------------------------------------------------------------------ utama (gameplay)
func _sprite(nama: String, induk: Node, animasi := "", lembar := "", skala := 1.0) -> Node:
	var s := _node(nama, induk, "MeshInstance3D", "res://skrip/sprite_anim.gd")
	if lembar != "":
		s.set("lembar", load(lembar))
	else:
		s.set("animasi", animasi)
	s.set("skala", skala)
	return s


func _lampu(nama: String, induk: Node, pos: Vector3, warna: Color, jangkauan: float, energi: float) -> void:
	var l := _node(nama, induk, "Node3D", "res://skrip/lampu.gd")
	l.position = pos
	l.set("warna", warna)
	l.set("jangkauan", jangkauan)
	l.set("energi", energi)


func u_ok(d: Dictionary) -> bool:
	return d.info.get("uap_bakso", []).size() == 3


func _suara3d(nama: String, induk: Node, stream: String, db: float, unit: float, skrip := "") -> AudioStreamPlayer3D:
	var a := _node(nama, induk, "AudioStreamPlayer3D", skrip) as AudioStreamPlayer3D
	if stream != "":
		a.stream = load(stream)
	a.volume_db = db
	a.unit_size = unit
	a.max_distance = 2600.0
	a.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	a.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
	return a


func _bayangan(induk: Node, pos: Vector3, rx: float, rz: float, kuat: float) -> void:
	var b := _node("Bayangan", induk, "Node3D", "res://skrip/bayangan.gd")
	b.position = pos
	b.set("rx", rx)
	b.set("rz", rz)
	b.set("kuat", kuat)


## Adegan satu lokasi: dunia statis + yang bergerak dan bersuara di lokasi itu + titik interaksi.
## Dipasang skrip/lokasi.gd ke dalam utama.tscn (anak-anaknya dipindah ke akar Utama).
func _bangun_lokasi(d: Dictionary, id: String) -> Node3D:
	var root := Node3D.new()
	root.name = "Lokasi_" + id
	root.set_meta("bidang_pantul", BIDANG_PANTUL)
	var kend: Dictionary = d.kendaraan
	var sk: float = kend.get("skala", 1.0)
	var dunia := (ResourceLoader.load(DUNIA, "", ResourceLoader.CACHE_MODE_REPLACE) as PackedScene).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
	root.add_child(dunia)

	# pejalan (berjalan bolak-balik, bisa diajak bicara)
	for i in d.get("pejalan", []).size():
		var pj: Dictionary = d.pejalan[i]
		var n := _node("Pejalan_%02d_%s" % [i, pj.id], root, "Node3D", "res://skrip/pejalan.gd")
		n.position = Vector3(pj.x_awal, 0, -float(pj.z))
		for k in ["kecepatan", "x_awal", "x_mulai", "x_akhir", "animasi_diam"]:
			n.set(k, pj[k])
		var s := _sprite("Sprite", n, pj.animasi)
		s.set("fps", 10.0)
		_bayangan(n, Vector3(0, 0, -1), 15, 6, 0.55)
		if String(pj.get("id", "")) != "":
			_interaktif(n, pj.id, 0.0)

	# motor
	if kend.has("simpang"):
		var m1 := _node("MotorSimpang", root, "Node3D", "res://skrip/kendaraan.gd")
		m1.set("mode", 0)
		_sprite("Sprite", m1, kend.simpang.animasi_depan, "", sk)
		_lampu("LampuDepan", m1, Vector3(0, 34, 24), Color(1.0, 0.95, 0.82), 170, 0.8)
		_bayangan(m1, Vector3(0, 0, -1), 14, 7, 0.5)
		_suara3d("Suara", m1, "res://suara/motor_lewat.ogg", -2.0, 220.0)
	var lajur: Array = []
	if kend.has("utama"):
		lajur.append("utama")
	for k in kend:
		if String(k).begins_with("lajur_"):
			lajur.append(k)
	for i in lajur.size():
		var k: String = lajur[i]
		var m2 := _node("MotorUtama" if i == 0 else "Motor_" + k, root, "Node3D", "res://skrip/kendaraan.gd")
		m2.set("mode", 1)
		m2.set("jalur", k if k != "utama" else "")
		_sprite("Sprite", m2, kend[k].animasi, "", sk)
		_lampu("LampuDepan", m2, Vector3(-46, 34, 6), Color(1.0, 0.95, 0.85), 170, 0.8)
		_bayangan(m2, Vector3(0, 0, -2), 31, 7, 0.5)
		_suara3d("Suara", m2, "res://suara/motor_lewat.ogg", 0.0 if i == 0 else -4.0, 260.0)

	# pintu ke lokasi lain dan benda yang bisa diperiksa
	for pt in d.info.get("pintu", []) + d.info.get("benda", []):
		var n := _node("Titik_" + String(pt.id), root, "Node3D")
		n.position = Vector3(pt.x, 0, -float(pt.get("z", 0.0)))
		var it := _interaktif(n, pt.id, 0.0, float(pt.get("tinggi", 90.0)))
		it.set("jarak", float(pt.get("jarak", 40.0)))

	# suara setempat
	if id == "gang":
		var bu_sari: Node3D = dunia.get_node("Warga").get_child(0)
		var radio := _suara3d("RadioWarung", root, "res://suara/radio_dangdut.ogg", -4.0, 120.0, "res://skrip/suara_latar.gd")
		radio.position = bu_sari.position + Vector3(40, 60, -20)
		if u_ok(d):
			var u: Array = d.info.uap_bakso
			var bk := _suara3d("TukangBakso", root, "res://suara/bakso_ketuk.ogg", -6.0, 140.0, "res://skrip/suara_latar.gd")
			bk.position = Vector3(u[0], u[1] - 30.0, -u[2])
	return root


## Cangkang permainan: pemain, kamera, hujan, suara hujan, UI (dialog, kontrol sentuh, menu, panel debug), jam dan
## cuaca, serta pengatur lokasi yang memasang adegan lokasi saat mulai.
func _bangun_utama() -> Node3D:
	var root := Node3D.new()
	root.name = "Utama"
	root.set_script(load("res://skrip/utama.gd"))
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(LOKASI.gang.data))

	var we := _node("Lingkungan", root, "WorldEnvironment") as WorldEnvironment
	we.environment = _lingkungan()

	var pemain := _node("Pemain", root, "Node3D", "res://skrip/pemain.gd")
	var sp_mc := _sprite("Sprite", pemain, "mc_diam_34")
	sp_mc.set("sorot", 0.6)
	_bayangan(pemain, Vector3(0, 0, -1), 15, 6, 0.55)
	_lampu("LampuTokoh", pemain, Vector3(0, 72, 34), Color(0.72, 0.8, 1.0), 95, 0.42)
	var lk := _suara3d("Langkah", pemain, "", -9.0, 90.0)
	lk.position = Vector3(0, 4, 0)
	var langkah: Array[AudioStream] = []
	for i in range(1, 5):
		langkah.append(load("res://suara/langkah_%d.ogg" % i))
	pemain.set("suara_langkah", langkah)

	var hujan := _node("Hujan", root, "MultiMeshInstance3D", "res://skrip/hujan.gd") as MultiMeshInstance3D
	hujan.layers = LAPIS_EFEK
	hujan.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var kam := _node("Kamera", root, "Node3D", "res://skrip/kamera.gd")
	kam.set("target", pemain)
	kam.set("tinggi", d.kamera.tinggi)
	kam.set("horizon_px", d.kamera.horizon_px)
	kam.set("jarak", d.kamera.D)

	var sh := _node("SuaraHujan", root, "AudioStreamPlayer", "res://skrip/suara_latar.gd")
	sh.set("stream", load("res://suara/hujan.ogg"))
	sh.set("volume_db", -3.0)

	var dlg := _node("Dialog", root, "CanvasLayer", "res://skrip/dialog.gd")
	dlg.set("pemain", pemain)
	var lok := _node("Lokasi", root, "Node", "res://skrip/lokasi.gd")
	lok.set("pemain", pemain)
	lok.set("kamera", kam)
	lok.set("dialog", dlg)
	var waktu := _node("Waktu", root, "CanvasLayer", "res://skrip/waktu.gd")
	waktu.set("dialog", dlg)
	var sentuh := _node("KontrolSentuh", root, "CanvasLayer", "res://skrip/kontrol_sentuh.gd")
	sentuh.set("dialog", dlg)
	_node("PanelDebug", root, "CanvasLayer", "res://skrip/panel_debug.gd")
	var menu := _node("Menu", root, "CanvasLayer", "res://skrip/menu.gd")
	menu.set("pemain", pemain)
	menu.set("lokasi", lok)

	var akhir := _node("Akhir", root, "CanvasLayer") as CanvasLayer
	var layar := _node("Layar", akhir, "ColorRect") as ColorRect
	layar.set_anchors_preset(Control.PRESET_FULL_RECT)
	layar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var bahan := ShaderMaterial.new()
	bahan.shader = load("res://shader/akhir.gdshader")
	layar.material = bahan
	return root


func _lingkungan() -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color.BLACK
	e.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	e.glow_enabled = true
	# level 2-6 (indeks 1-5) mendekati blur 2, 7, dan 20 piksel di mesin.py
	var level := [0.0, 0.5, 0.5, 0.55, 0.55, 0.45, 0.0]
	for i in level.size():
		e.set_glow_level(i, level[i])
	e.glow_normalized = false
	e.glow_intensity = 1.0
	e.glow_strength = 1.0
	e.glow_bloom = 0.0
	e.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	e.glow_hdr_threshold = 0.35       # piksel mulai bersinar (linear)
	e.glow_hdr_scale = 0.5            # lebar transisi di atas ambang
	return e
