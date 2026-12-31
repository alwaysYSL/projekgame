## Panel debug performa. Tombol kecil "FPS" di pojok kiri atas selalu tampil; ketuk (atau tekan F3) untuk membuka panel.
## Isi panel: FPS, waktu frame (rata-rata dan terburuk), waktu CPU/GPU, draw call, lampu aktif, memori video,
## ukuran layar, renderer, GPU, grafik waktu frame, dan sakelar efek untuk mencari penyebab lambat.
class_name PanelDebug
extends CanvasLayer

const FONT := preload("res://font/PressStart2P-Regular.ttf")
const RIWAYAT := 120

## Panel langsung terbuka saat mulai.
@export var buka_awal := false

var _font: FontFile
var _chip: Button
var _panel: PanelContainer
var _teks: Label
var _grafik: Grafik
var _ms := PackedFloat32Array()
var _i := 0
var _jeda := 0.0
var _vp_pantul: RID
var _s := {}                          # nama sakelar -> Button
var _mengukur := false
var _ukur_ms := 0.0
var _ukur_n := 0
var _hasil := ""


class Grafik extends Control:
	## Batang waktu frame (ms) untuk 120 frame terakhir. Garis 16,7 ms = 60 FPS, 33,3 ms = 30 FPS.
	var data := PackedFloat32Array()
	var mulai := 0

	func _draw() -> void:
		var w := size.x
		var h := size.y
		draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.45))
		var skala := h / 50.0                       # tinggi grafik = 50 ms
		for batas in [16.7, 33.3]:
			var y: float = h - batas * skala
			draw_line(Vector2(0, y), Vector2(w, y), Color(1, 1, 1, 0.35))
		var n := data.size()
		var bw := w / float(n)
		for k in n:
			var v := data[(mulai + k) % n]
			var c := Color(0.45, 0.9, 0.5) if v <= 17.5 else (Color(1.0, 0.82, 0.3) if v <= 34.0 else Color(1.0, 0.35, 0.3))
			var bh := minf(v * skala, h)
			draw_rect(Rect2(k * bw, h - bh, maxf(bw - 0.2, 1.0), bh), c)


func _ready() -> void:
	layer = 20
	_ms.resize(RIWAYAT)
	_ms.fill(16.7)
	_font = FONT.duplicate() as FontFile
	_font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	_font.hinting = TextServer.HINTING_NONE
	_font.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED

	_chip = _tombol("FPS --")
	_chip.position = Vector2(4, 4)
	_chip.pressed.connect(_alih)
	add_child(_chip)

	_panel = PanelContainer.new()
	_panel.position = Vector2(4, 26)
	var gaya := StyleBoxFlat.new()
	gaya.bg_color = Color(0.04, 0.05, 0.1, 0.82)
	gaya.border_color = Color(0.85, 0.82, 0.7, 0.6)
	gaya.set_border_width_all(1)
	gaya.set_content_margin_all(5)
	_panel.add_theme_stylebox_override("panel", gaya)
	add_child(_panel)
	var kolom := VBoxContainer.new()
	kolom.add_theme_constant_override("separation", 4)
	_panel.add_child(kolom)
	_teks = Label.new()
	_teks.add_theme_font_override("font", _font)
	_teks.add_theme_font_size_override("font_size", 8)
	_teks.add_theme_constant_override("line_spacing", 3)
	kolom.add_child(_teks)
	_grafik = Grafik.new()
	_grafik.custom_minimum_size = Vector2(256, 40)
	kolom.add_child(_grafik)
	var baris1 := HBoxContainer.new()
	var baris2 := HBoxContainer.new()
	for b in [baris1, baris2]:
		b.add_theme_constant_override("separation", 3)
		kolom.add_child(b)
	_sakelar(baris1, "Pantulan", _atur_pantulan)
	_sakelar(baris1, "Glow", _atur_glow)
	_sakelar(baris1, "Hujan", _atur_hujan)
	_sakelar(baris2, "Percikan", _atur_percikan)
	_sakelar(baris2, "Uap", _atur_uap)
	_sakelar(baris2, "Grid lampu", _atur_pilah)
	var kam0 := _cari("Kamera")
	var baris3 := HBoxContainer.new()
	baris3.add_theme_constant_override("separation", 3)
	kolom.add_child(baris3)
	_sakelar(baris3, "Pantulan 1/2", _atur_pantulan_setengah, bool(kam0.get("pantulan_setengah")) if kam0 else false)
	_sakelar(baris3, "Pantulan 30Hz", _atur_pantulan_30hz, bool(kam0.get("pantulan_30hz")) if kam0 else false)
	var ukur := _tombol("Ukur")
	ukur.custom_minimum_size = Vector2(0, 20)
	ukur.pressed.connect(_ukur_otomatis)
	baris3.add_child(ukur)
	_panel.visible = buka_awal

	_pasang_penanda()
	var vp := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	var kam := _cari("Kamera")
	if kam and kam.get("viewport_pantul"):
		_vp_pantul = (kam.viewport_pantul as SubViewport).get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(_vp_pantul, true)


func _tombol(teks: String) -> Button:
	var b := Button.new()
	b.text = teks
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_override("font", _font)
	b.add_theme_font_size_override("font_size", 8)
	return b


func _sakelar(induk: Node, teks: String, aksi: Callable, awal := true) -> void:
	var b := _tombol(teks)
	b.toggle_mode = true
	b.button_pressed = awal
	b.custom_minimum_size = Vector2(0, 20)
	b.toggled.connect(aksi)
	b.toggled.connect(func(nyala: bool) -> void: _warna_sakelar(b, nyala))
	_warna_sakelar(b, awal)
	induk.add_child(b)
	_s[teks] = b


## Sakelar menyala = teks hijau muda, mati = abu-abu redup.
func _warna_sakelar(b: Button, nyala: bool) -> void:
	var c := Color(0.62, 1.0, 0.62) if nyala else Color(0.5, 0.5, 0.55)
	for k in ["font_color", "font_pressed_color", "font_hover_color", "font_hover_pressed_color", "font_focus_color"]:
		b.add_theme_color_override(k, c)


func _cari(jalur: String) -> Node:
	var p := get_parent()
	return p.get_node_or_null(jalur) if p else null


func _alih() -> void:
	_panel.visible = not _panel.visible
	if not _mengukur:
		_hasil = ""


# ------------------------------------------------------------------ ukur otomatis
## Susunan diagnosa: [nama, sakelar yang menyala, pilihan]. Sakelar lain dimatikan (Grid lampu selalu menyala).
## Pilihan: "kosong" = dunia disembunyikan (hanya langit, UI, layar akhir), "diam" = motor jalan utama diam di layar
## dengan lampu menyala, "utama" / "simpang" = motor itu melintas berulang-ulang tanpa suara, "suara" = hanya suara
## motor (motornya tidak terlihat), "semua" = kedua motor melintas dengan suara.
## Di susunan lain kedua motor diparkir supaya tidak lewat di tengah pengukuran.
const EFEK := ["Pantulan", "Pantulan 1/2", "Glow", "Hujan", "Percikan", "Uap"]
const SUSUNAN := [
	["1 Bawaan (semua efek)", EFEK, ""],
	["2 Semua efek mati", [], ""],
	["3 No.2 tanpa dunia", [], "kosong"],
	["4 No.1 + motor diam", EFEK, "diam"],
	["5 No.1 + motor utama lewat", EFEK, "utama"],
	["6 No.1 + motor simpang", EFEK, "simpang"],
	["7 No.1 + suara motor saja", EFEK, "suara"],
	["8 No.1 + 2 motor + suara", EFEK, "semua"],
	["9 Ulang no.1 (HP panas?)", EFEK, ""],
]
const MOTOR := ["MotorSimpang", "MotorUtama"]

var _uji_motor := ""                  # pilihan susunan yang sedang berjalan (untuk menggerakkan motor tiap frame)
var _uji_detik := 0.0
var _skrip_us := 0
var _skrip_mulai := 0
var _penanda: Node


class PenandaAwal extends Node:
	var panel
	func _process(_d: float) -> void:
		panel._skrip_mulai = Time.get_ticks_usec()


## Waktu semua _process skrip per frame: penanda prioritas paling awal (PenandaAwal) sampai panel ini (paling akhir).
func _pasang_penanda() -> void:
	process_priority = 100000
	_penanda = PenandaAwal.new()
	_penanda.panel = self
	_penanda.process_priority = -100000
	get_parent().add_child.call_deferred(_penanda)


func _terapkan(susunan: Array) -> void:
	var nyala: Array = susunan[1]
	var pilihan: String = susunan[2]
	for k in _s:
		(_s[k] as Button).button_pressed = k == "Grid lampu" or nyala.has(k)
	for nama in MOTOR:
		var m := _cari(nama)
		if m and m.has_method("parkir"):
			m.parkir()
	_uji_motor = pilihan
	_uji_detik = 0.0
	var motor := _cari("MotorUtama")
	if pilihan == "diam" and motor and motor.has_method("diam_di"):
		motor.diam_di(_x_kamera() + 60.0)
	if pilihan == "suara" or pilihan == "semua":
		for nama in MOTOR:
			var suara := _cari(nama + "/Suara") as AudioStreamPlayer3D
			if suara:
				# suara 3D mengikuti posisi motor: taruh di dekat kamera supaya terdengar seperti saat lewat
				if pilihan == "suara":
					(suara.get_parent() as Node3D).global_position.x = _x_kamera()
				suara.play(4.0)
	var dunia := _cari("Dunia") as Node3D
	if dunia:
		dunia.visible = pilihan != "kosong"


func _x_kamera() -> float:
	var kam := get_viewport().get_camera_3d()
	return kam.global_position.x if kam else 600.0


## Dipanggil setiap frame selama Ukur: gerakkan motor untuk susunan "utama", "simpang", dan "semua".
func _gerakkan_motor(delta: float) -> void:
	_uji_detik += delta
	for nama in MOTOR:
		var ikut: bool = _uji_motor == "semua" or (_uji_motor == "utama" and nama == "MotorUtama") \
				or (_uji_motor == "simpang" and nama == "MotorSimpang")
		var m := _cari(nama)
		if ikut and m and m.has_method("uji_lewat"):
			m.uji_lewat(_uji_detik, _x_kamera(), _uji_motor != "semua")


## Waktu CPU setiap thread proses ini sejauh ini: {tid: [nama, ms]}. Dibaca dengan `cat /proc/<pid>/task/*/stat`
## (Linux dan Android; ketelitian 10 ms, jadi hanya berarti sebagai selisih selama beberapa detik).
## Kosong bila tidak tersedia. Memanggil program luar, jadi jangan dipanggil di dalam rentang yang diukur.
func _cpu_thread() -> Dictionary:
	var keluaran := []
	if OS.execute("sh", ["-c", "cat /proc/%d/task/*/stat" % OS.get_process_id()], keluaran) != 0 or keluaran.is_empty():
		return {}
	var hasil := {}
	for baris: String in String(keluaran[0]).split("\n", false):
		# "tid (nama) status ...": kolom ke-14 dan ke-15 = utime dan stime dalam tik 1/100 detik
		var buka := baris.find("(")
		var tutup := baris.rfind(")")
		if buka < 0 or tutup < buka:
			continue
		var kolom := baris.substr(tutup + 2).split(" ")
		if kolom.size() < 13:
			continue
		hasil[baris.substr(0, buka).strip_edges().to_int()] = [baris.substr(buka + 1, tutup - buka - 1),
				(kolom[11].to_float() + kolom[12].to_float()) * 10.0]
	return hasil


## Coba setiap susunan di tempat yang sama (layar dibiarkan, pemain diam): 1 detik pemanasan + 4 detik diukur.
## Vsync dibiarkan: di Android batas 60 FPS tetap berlaku walau vsync dimatikan, jadi 16,7-17 ms berarti "cukup".
## Kolom: frame = ms per frame, skrip = semua _process, cpu = waktu CPU thread tersibuk per frame dan namanya.
## Bila "cpu" hampir sama dengan "frame", batasnya thread itu (CPU); bila jauh lebih kecil, batasnya GPU.
func _ukur_otomatis() -> void:
	if _mengukur:
		return
	_mengukur = true
	var awal := {}
	for k in _s:
		awal[k] = (_s[k] as Button).button_pressed
	var baris := PackedStringArray(["Ukur                      frame skrip   cpu thread"])
	for i in SUSUNAN.size():
		var nama: String = SUSUNAN[i][0]
		_terapkan(SUSUNAN[i])
		_hasil = "\n".join(baris) + "\n%s ... (%d/%d)" % [nama, i + 1, SUSUNAN.size()]
		await get_tree().create_timer(1.0).timeout
		var cpu0 := _cpu_thread()
		await get_tree().process_frame
		_ukur_ms = 0.0
		_ukur_n = 0
		_skrip_us = 0
		await get_tree().create_timer(4.0).timeout
		var n := maxi(_ukur_n, 1)
		var ms := _ukur_ms / n
		var skrip := _skrip_us / 1000.0 / n
		var cpu1 := _cpu_thread()
		var sibuk := "    - -"
		var puncak := -1.0
		for tid in cpu1:
			var pakai: float = cpu1[tid][1] - (cpu0[tid][1] if cpu0.has(tid) else 0.0)
			if pakai > puncak:
				puncak = pakai
				sibuk = "%5.1f %s" % [pakai / n, String(cpu1[tid][0]).left(12)]
		baris.append("%-25s %5.1f %5.1f %s" % [nama, ms, skrip, sibuk])
	_terapkan(["", [], ""])
	for k in awal:
		(_s[k] as Button).button_pressed = awal[k]
	_uji_motor = ""
	for nama_motor in MOTOR:
		var m := _cari(nama_motor)
		if m and m.has_method("lanjut"):
			m.lanjut()
	baris.append("ms per frame. cpu = thread tersibuk.")
	_hasil = "\n".join(baris)
	_mengukur = false


func _unhandled_input(event: InputEvent) -> void:
	var k := event as InputEventKey
	if k and k.pressed and not k.echo and k.physical_keycode == KEY_F3:
		_alih()


# ------------------------------------------------------------------ sakelar efek
func _atur_pantulan(nyala: bool) -> void:
	var kam := _cari("Kamera")
	if kam and kam.has_method("atur_pantulan"):
		kam.atur_pantulan(nyala)


func _atur_pantulan_setengah(nyala: bool) -> void:
	var kam := _cari("Kamera")
	if kam and kam.has_method("atur_pantulan_setengah"):
		kam.atur_pantulan_setengah(nyala)


func _atur_pantulan_30hz(nyala: bool) -> void:
	var kam := _cari("Kamera")
	if kam and kam.has_method("atur_pantulan_30hz"):
		kam.atur_pantulan_30hz(nyala)


func _atur_glow(nyala: bool) -> void:
	var l := _cari("Lingkungan") as WorldEnvironment
	if l and l.environment:
		l.environment.glow_enabled = nyala


func _atur_hujan(nyala: bool) -> void:
	var h := _cari("Hujan") as Node3D
	if h:
		h.visible = nyala


func _atur_percikan(nyala: bool) -> void:
	var p := _cari("Dunia/Percikan") as Node3D
	if p:
		p.visible = nyala
		p.process_mode = Node.PROCESS_MODE_INHERIT if nyala else Node.PROCESS_MODE_DISABLED


func _atur_uap(nyala: bool) -> void:
	var u := _cari("Dunia/UapBakso") as CPUParticles3D
	if u:
		u.visible = nyala
		u.emitting = nyala


func _atur_pilah(nyala: bool) -> void:
	var p := _cari("Dunia/Pencahayaan")
	if p:
		p.set("pilah", nyala)


# ------------------------------------------------------------------ pembaruan
func _process(delta: float) -> void:
	if _uji_motor in ["utama", "simpang", "semua"]:
		_gerakkan_motor(delta)
	_ms[_i] = delta * 1000.0
	_ukur_ms += delta * 1000.0
	_ukur_n += 1
	if _skrip_mulai > 0:
		_skrip_us += Time.get_ticks_usec() - _skrip_mulai
	_i = (_i + 1) % RIWAYAT
	_jeda -= delta
	if _jeda > 0.0:
		return
	_jeda = 0.25
	var fps := Engine.get_frames_per_second()
	_chip.text = "FPS %d" % fps
	_chip.modulate = Color(0.6, 1.0, 0.6) if fps >= 58 else (Color(1.0, 0.85, 0.4) if fps >= 40 else Color(1.0, 0.5, 0.45))
	if not _panel.visible:
		return
	if _hasil != "":
		_teks.text = _hasil
		return
	var jumlah := 0.0
	var terburuk := 0.0
	for v in _ms:
		jumlah += v
		terburuk = maxf(terburuk, v)
	var vp := get_viewport().get_viewport_rid()
	var gpu := RenderingServer.viewport_get_measured_render_time_gpu(vp)
	var cpu_render := RenderingServer.viewport_get_measured_render_time_cpu(vp)
	if _vp_pantul.is_valid():
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(_vp_pantul)
		cpu_render += RenderingServer.viewport_get_measured_render_time_cpu(_vp_pantul)
	var cahaya := _cari("Dunia/Pencahayaan")
	var dasar := get_viewport().get_visible_rect().size
	var jendela := DisplayServer.window_get_size()
	var t := PackedStringArray()
	t.append("FPS %d  rata %.1f ms  terburuk %.1f ms" % [fps, jumlah / RIWAYAT, terburuk])
	var kam_p := _cari("Kamera")
	var hz := "30" if kam_p and kam_p.has_method("pantulan_hemat") and kam_p.pantulan_hemat() else "60"
	t.append("CPU render %.1f ms  pantulan %s Hz" % [cpu_render, hz])
	if gpu > 0.0:
		t.append("GPU %.1f ms (layar + pantulan)" % gpu)
	else:
		t.append("GPU: waktu tidak tersedia di HP ini")
	t.append("Draw call %d  objek %d  segitiga %d" % [
		Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
		Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])
	if cahaya:
		t.append("Lampu/piksel %d (dari %d)  bayangan %d" % [cahaya.get("lampu_aktif"), cahaya.get("lampu_total"), cahaya.get("bayangan_aktif")])
	t.append("VRAM %.0f MB" % (Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0))
	t.append("Layar %dx%d  x%d  (%dx%d)" % [dasar.x, dasar.y, roundi(jendela.y / maxf(dasar.y, 1.0)), jendela.x, jendela.y])
	t.append("%s / %s" % [RenderingServer.get_current_rendering_method(), RenderingServer.get_current_rendering_driver_name()])
	t.append(RenderingServer.get_video_adapter_name().left(34))
	t.append(OS.get_model_name().left(34))
	_teks.text = "\n".join(t)
	_grafik.data = _ms                    # array packed disalin per nilai, jadi kirim ulang
	_grafik.mulai = _i
	_grafik.queue_redraw()


# ------------------------------------------------------------------ dipakai Pengaturan (preset kualitas)
## Nyalakan/matikan sakelar efek seperti mengetuknya (tidak berbuat apa-apa bila sudah sama).
func atur_sakelar(nama: String, nyala: bool) -> void:
	if _s.has(nama):
		(_s[nama] as Button).button_pressed = nyala


func sakelar_nyala(nama: String) -> bool:
	return _s.has(nama) and (_s[nama] as Button).button_pressed


## Tampilkan/sembunyikan tombol kecil "FPS" (panel tetap bisa dibuka dengan F3).
func tampilkan_tombol(tampil: bool) -> void:
	_chip.visible = tampil
	if not tampil:
		_panel.visible = false


## Lokasi baru dipasang (Percikan, Uap, Pencahayaan baru): kirim ulang keadaan semua sakelar.
func terapkan_ulang() -> void:
	for k in _s:
		var b := _s[k] as Button
		b.toggled.emit(b.button_pressed)
