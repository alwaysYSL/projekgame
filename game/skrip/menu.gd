## Lapisan "produk": menu utama (saat game dibuka), menu jeda (Esc, tombol jeda di HP, tombol kembali Android),
## dan pengaturan (kualitas Rendah/Sedang/Tinggi, volume, tampilan jam, tombol FPS).
## Menu utama tampil di atas dunia yang tetap hidup (hujan, motor lewat); jam berhenti dan pemain diam.
## Menu jeda menghentikan seluruh adegan (SceneTree.paused). Menu ini sendiri tetap berjalan (PROCESS_MODE_ALWAYS).
class_name Menu
extends CanvasLayer

const FONT := preload("res://font/PressStart2P-Regular.ttf")
## Tombol menu (piksel layar dasar 640x360; di HP 720p digambar 2x): tinggi 38 = sekitar 7 mm, mudah disentuh.
const TOMBOL := Vector2(300, 38)
const HURUF_TOMBOL := 16
const JARAK_TOMBOL := 6

@export var pemain: Pemain
@export var lokasi: Lokasi

## "" (tertutup), "utama", "jeda", "atur", atau "yakin" (konfirmasi mulai baru).
var keadaan := ""
var _kembali_ke := ""                     # halaman sebelum pengaturan
var _font: FontFile
var _latar: ColorRect
var _kotak: PanelContainer
var _isi: VBoxContainer
var _judul: Label
var _sub: Label
var _kabar: Label
var _kabar_waktu := 0.0


func _ready() -> void:
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	_font = FONT.duplicate() as FontFile
	_font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	_font.hinting = TextServer.HINTING_NONE
	_font.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	_latar = ColorRect.new()
	_latar.set_anchors_preset(Control.PRESET_FULL_RECT)
	_latar.color = Color(0.02, 0.02, 0.06, 0.55)
	add_child(_latar)
	_judul = _label("", 16, Color(1.0, 0.86, 0.5))
	add_child(_judul)
	_sub = _label("", 8, Color(0.75, 0.78, 0.9))
	add_child(_sub)
	_kotak = PanelContainer.new()
	var gaya := StyleBoxFlat.new()
	gaya.bg_color = Color(0.05, 0.06, 0.12, 0.88)
	gaya.border_color = Color(0.88, 0.85, 0.74, 0.9)
	gaya.set_border_width_all(1)
	gaya.set_content_margin_all(8)
	_kotak.add_theme_stylebox_override("panel", gaya)
	add_child(_kotak)
	_isi = VBoxContainer.new()
	_isi.add_theme_constant_override("separation", JARAK_TOMBOL)
	_kotak.add_child(_isi)
	_kabar = _label("", 8, Color(0.7, 1.0, 0.7))
	add_child(_kabar)
	get_viewport().size_changed.connect(_tata_letak)
	tutup()


func _label(t: String, ukuran: int, warna: Color) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_override("font", _font)
	l.add_theme_font_size_override("font_size", ukuran)
	l.add_theme_color_override("font_color", warna)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("shadow_offset_x", 1)
	l.add_theme_constant_override("shadow_offset_y", 1)
	return l


func _tombol(teks: String, aksi: Callable) -> Button:
	var b := Button.new()
	b.text = teks
	b.custom_minimum_size = TOMBOL
	b.add_theme_font_override("font", _font)
	b.add_theme_font_size_override("font_size", HURUF_TOMBOL)
	for k in ["normal", "hover", "pressed", "focus", "disabled"]:
		var s := StyleBoxFlat.new()
		s.bg_color = {"normal": Color(0.12, 0.13, 0.22), "hover": Color(0.2, 0.22, 0.36), "pressed": Color(0.32, 0.3, 0.2),
				"focus": Color(0.22, 0.24, 0.4), "disabled": Color(0.08, 0.08, 0.12)}[k]
		s.border_color = Color(1.0, 0.86, 0.5) if k == "focus" else Color(0.5, 0.52, 0.66)
		s.set_border_width_all(2 if k == "focus" else 1)
		s.set_content_margin_all(6)
		b.add_theme_stylebox_override(k, s)
	b.add_theme_color_override("font_focus_color", Color(1.0, 0.9, 0.6))
	b.add_theme_color_override("font_hover_color", Color(1.0, 0.9, 0.6))
	b.pressed.connect(aksi)
	_isi.add_child(b)
	return b


func _bersihkan() -> void:
	for c in _isi.get_children():
		_isi.remove_child(c)
		c.queue_free()


func _tata_letak() -> void:
	var layar := get_viewport().get_visible_rect().size
	_kotak.reset_size()
	var ukuran := _kotak.get_combined_minimum_size()
	var x := roundf((layar.x - ukuran.x) / 2.0)
	var y := roundf(layar.y * 0.30)
	if keadaan == "utama":
		x = roundf(layar.x * 0.08)
		y = roundf(layar.y * 0.34)
	y = clampf(y, 56.0, maxf(56.0, layar.y - ukuran.y - 8.0))      # halaman panjang tetap muat di layar
	_kotak.position = Vector2(x, y)
	_judul.position = Vector2(x, y - 46)
	_sub.position = Vector2(x + 2, y - 22)
	_kabar.position = Vector2(x, minf(y + ukuran.y + 8, layar.y - 12))


# ------------------------------------------------------------------ halaman
func buka_utama() -> void:
	keadaan = "utama"
	get_tree().paused = false
	var dialog := get_parent().get_node_or_null("Dialog") as Dialog
	if dialog:
		dialog.batal()                   # percakapan yang masih terbuka tidak dibawa ke menu utama
	_atur_main(false)
	_bersihkan()
	_judul.text = "GANG KOTA KECIL"
	_sub.text = "prototipe - malam hujan di kota kecil"
	_latar.color = Color(0.02, 0.02, 0.06, 0.35)
	var pertama: Button
	if Status.ada_simpanan():
		pertama = _tombol("Lanjutkan", _lanjutkan)
	var baru := _tombol("Mulai baru", _tekan_mulai_baru)
	if pertama == null:
		pertama = baru
	_tombol("Pengaturan", _buka_atur)
	if not OS.has_feature("web"):
		_tombol("Keluar", func() -> void: get_tree().quit())
	_tampil(pertama)


func buka_jeda() -> void:
	if keadaan != "" or (lokasi and lokasi.sedang_pindah):      # jeda saat layar menggelap: tunggu sampai selesai
		return
	keadaan = "jeda"
	get_tree().paused = true
	_bersihkan()
	_judul.text = "JEDA"
	_sub.text = "%s  %s  %s" % [lokasi.nama_lokasi() if lokasi else "", Status.jam_teks(), Status.rupiah(Status.uang)]
	_latar.color = Color(0.02, 0.02, 0.06, 0.55)
	var b := _tombol("Lanjut", tutup)
	_tombol("Simpan", _simpan)
	_tombol("Pengaturan", _buka_atur)
	_tombol("Ke menu utama", func() -> void:
		_simpan_diam()
		buka_utama())
	_tampil(b)


func _buka_atur() -> void:
	_kembali_ke = keadaan
	keadaan = "atur"
	_bersihkan()
	_judul.text = "PENGATURAN"
	_sub.text = "kualitas grafis, suara, tampilan"
	Pengaturan.muat()
	var k := _tombol("", func() -> void: pass)
	_teks_kualitas(k)
	k.pressed.connect(func() -> void:
		var i := Pengaturan.KUALITAS.find(Pengaturan.kualitas)
		Pengaturan.kualitas = Pengaturan.KUALITAS[(i + 1) % Pengaturan.KUALITAS.size()]
		_teks_kualitas(k)
		_terapkan())
	var v := _tombol("", func() -> void: pass)
	_teks_volume(v)
	v.pressed.connect(func() -> void:
		var langkah := [1.0, 0.75, 0.5, 0.25, 0.0]
		var i := roundi((1.0 - Pengaturan.volume) * 4.0)
		Pengaturan.volume = langkah[(i + 1) % langkah.size()]
		_teks_volume(v)
		_terapkan())
	var j := _tombol("", func() -> void: pass)
	j.text = "Jam & uang: " + ("tampil" if Pengaturan.tampil_jam else "sembunyi")
	j.pressed.connect(func() -> void:
		Pengaturan.tampil_jam = not Pengaturan.tampil_jam
		j.text = "Jam & uang: " + ("tampil" if Pengaturan.tampil_jam else "sembunyi")
		_terapkan())
	var f := _tombol("", func() -> void: pass)
	f.text = "Tombol FPS: " + ("tampil" if Pengaturan.panel_fps else "sembunyi")
	f.pressed.connect(func() -> void:
		Pengaturan.panel_fps = not Pengaturan.panel_fps
		f.text = "Tombol FPS: " + ("tampil" if Pengaturan.panel_fps else "sembunyi")
		_terapkan())
	_tombol("Kembali", func() -> void:
		Pengaturan.simpan()
		if _kembali_ke == "utama":
			buka_utama()
		else:
			keadaan = ""
			buka_jeda())
	_tampil(k)


func _teks_kualitas(b: Button) -> void:
	b.text = "Kualitas: " + String(Pengaturan.NAMA_KUALITAS.get(Pengaturan.kualitas, Pengaturan.kualitas))


func _teks_volume(b: Button) -> void:
	b.text = "Volume: " + ("Bisu" if Pengaturan.volume <= 0.01 else "%d%%" % roundi(Pengaturan.volume * 100.0))


func _terapkan() -> void:
	var utama := get_parent()
	get_tree().paused = false                # sakelar efek perlu satu frame untuk berlaku
	Pengaturan.terapkan(utama)
	if _kembali_ke == "jeda":
		get_tree().paused = true


func _tampil(fokus: Button) -> void:
	_latar.visible = true
	_kotak.visible = true
	_judul.visible = true
	_sub.visible = true
	_tata_letak.call_deferred()
	if fokus:
		fokus.grab_focus.call_deferred()


func tutup() -> void:
	keadaan = ""
	_latar.visible = false
	_kotak.visible = false
	_judul.visible = false
	_sub.visible = false
	get_tree().paused = false
	_atur_main(true)


## Main = pemain bisa bergerak, jam berjalan, kontrol sentuh tampil.
## Menutup menu tidak melepas pemain bila dialog masih terbuka atau sedang pindah lokasi.
func _atur_main(main: bool) -> void:
	if pemain:
		var dialog := get_parent().get_node_or_null("Dialog") as Dialog
		var sibuk := (dialog != null and dialog.aktif) or (lokasi != null and lokasi.sedang_pindah)
		pemain.bisa_gerak = main and not sibuk
	var w := get_parent().get_node_or_null("Waktu")
	if w:
		w.set("jalan", main)
	var ks := get_parent().get_node_or_null("KontrolSentuh")
	if ks:
		ks.visible = main


# ------------------------------------------------------------------ aksi
## Tombol "Mulai baru": bila sudah ada simpanan, tanya dulu.
func _tekan_mulai_baru() -> void:
	if Status.ada_simpanan():
		_buka_yakin()
	else:
		_mulai_baru()


func _buka_yakin() -> void:
	keadaan = "yakin"
	_bersihkan()
	_judul.text = "MULAI BARU?"
	_sub.text = "simpanan lama tertimpa saat kamu menyimpan lagi"
	var batal := _tombol("Batal", buka_utama)
	_tombol("Ya, mulai baru", _mulai_baru)
	_tampil(batal)


func _mulai_baru() -> void:
	Status.baru()
	_mulai()


func _lanjutkan() -> void:
	if not Status.muat():
		Status.baru()
	_mulai()


func _mulai() -> void:
	tutup()
	if lokasi:
		lokasi.pasang(Status.lokasi, "", Status.x)
	var w := get_parent().get_node_or_null("Waktu")
	if w:
		w.set("hujan", -1.0)


func _simpan() -> void:
	_kabar.text = "Tersimpan." if _simpan_diam() else "Gagal menyimpan."
	_kabar.visible = true
	_kabar_waktu = 2.0


func _simpan_diam() -> bool:
	return Status.simpan(pemain.position.x if pemain else -1.0)


func _process(delta: float) -> void:
	if _kabar_waktu > 0.0:
		_kabar_waktu -= delta
		_kabar.visible = _kabar_waktu > 0.0 and keadaan != ""


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("jeda"):
		if keadaan == "":
			buka_jeda()
		elif keadaan == "jeda":
			tutup()
		elif keadaan == "yakin":
			buka_utama()
		elif keadaan == "atur":
			Pengaturan.simpan()
			if _kembali_ke == "utama":
				buka_utama()
			else:
				keadaan = ""
				buka_jeda()
		get_viewport().set_input_as_handled()
