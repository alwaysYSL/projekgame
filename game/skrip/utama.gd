## Adegan utama: menyiapkan kontrol, memasang lokasi awal, menerapkan pengaturan, lalu membuka menu utama.
## Esc / P / tombol kembali Android = jeda.
extends Node3D

static var _status_siap := false


func _ready() -> void:
	_aksi("kiri", [KEY_A, KEY_LEFT])
	_aksi("kanan", [KEY_D, KEY_RIGHT])
	_aksi("atas", [KEY_W, KEY_UP])
	_aksi("bawah", [KEY_S, KEY_DOWN])
	_aksi("bicara", [KEY_E, KEY_ENTER, KEY_SPACE])
	_aksi("jeda", [KEY_ESCAPE, KEY_P])
	get_tree().quit_on_go_back = false
	if not _status_siap:
		_status_siap = true
		Status.baru()
	var lok := get_node_or_null("Lokasi") as Lokasi
	if lok:
		lok.pasang(Status.lokasi, "", Status.x)
		lok.berganti.connect(_lokasi_berganti)
	Pengaturan.terapkan(self)
	_suara_3d_tanpa_area()
	var menu := get_node_or_null("Menu") as Menu
	if menu:
		if get_tree().current_scene == self:
			menu.buka_utama()
		else:
			menu.tutup()                      # skrip uji memasang adegan ini langsung: tanpa menu


func _aksi(nama: StringName, tombol: Array) -> void:
	if InputMap.has_action(nama):
		return
	InputMap.add_action(nama)
	for k in tombol:
		var ev := InputEventKey.new()
		ev.physical_keycode = k
		InputMap.action_add_event(nama, ev)


## Tidak ada Area3D pengatur gema: suara 3D tidak perlu menanyai mesin fisika setiap langkah.
func _suara_3d_tanpa_area() -> void:
	for s in find_children("*", "AudioStreamPlayer3D", true, false):
		(s as AudioStreamPlayer3D).area_mask = 0


func _lokasi_berganti(_id: String, pindah: bool) -> void:
	_suara_3d_tanpa_area()
	var panel := get_node_or_null("PanelDebug")
	if panel and panel.has_method("terapkan_ulang"):
		panel.terapkan_ulang()
	var w := get_node_or_null("Waktu")
	if w and w.has_method("segarkan"):
		w.segarkan()
	# simpan otomatis hanya saat pemain pindah lokasi lewat pintu. Lokasi yang dipasang oleh "Mulai baru" atau
	# "Lanjutkan" tidak menyimpan, supaya simpanan lama tidak langsung tertimpa.
	var p := get_node_or_null("Pemain") as Node3D
	if pindah and p:
		Status.simpan(p.position.x)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		var menu := get_node_or_null("Menu") as Menu
		if menu == null or menu.keadaan == "utama":
			get_tree().quit()
		elif menu.keadaan == "yakin":
			menu.buka_utama()
		elif menu.keadaan == "":
			menu.buka_jeda()
		else:
			menu.tutup()
