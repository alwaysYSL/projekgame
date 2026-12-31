## Uji alur cerita berbasis data: dialog dengan pilihan, efek uang/flag, pejalan berhenti saat diajak bicara,
## pindah lokasi (Gang Melati <-> Jalan Pasar), jam dan cuaca, simpan/muat, menu jeda, dan preset kualitas.
##   godot --script res://alat/uji_cerita.gd -- keluar=/jalur/folder
## Mencetak "UJI CERITA: LULUS" bila semua pemeriksaan benar.
extends SceneTree

var _keluar := ""
var _ok := true
var _adegan: Node


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("keluar="):
			_keluar = a.substr(7)
	Status.hapus_simpanan()
	_adegan = load("res://adegan/utama.tscn").instantiate()
	root.add_child(_adegan)
	_uji.call_deferred()


func _tunggu(n: int) -> void:
	for i in n:
		await process_frame


func _cek(nama: String, benar: bool) -> void:
	print("%s %s" % ["  ok " if benar else "GAGAL", nama])
	_ok = _ok and benar


func _foto(nama: String) -> void:
	if _keluar == "":
		return
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(_keluar)
	root.get_texture().get_image().save_png("%s/%s.png" % [_keluar, nama])


## Titik interaksi dengan id tertentu di lokasi aktif.
func _titik(id: String) -> Interaktif:
	for n in get_nodes_in_group("interaktif"):
		if (n as Interaktif).id == id:
			return n
	return null


## Taruh pemain tepat di titik itu lalu buka dialog.
func _bicara(id: String) -> bool:
	var it := _titik(id)
	if it == null:
		print("   (titik %s tidak ada)" % id)
		return false
	var p: Pemain = _adegan.get_node("Pemain")
	p.position.x = it.global_position.x - 4.0
	await _tunggu(3)
	var d: Dialog = _adegan.get_node("Dialog")
	d.tekan()
	await _tunggu(2)
	if it.jenis() == "pintu":
		return (_adegan.get_node("Lokasi") as Lokasi).sedang_pindah
	return d.aktif and d._lawan == it


## Pejalan di lokasi aktif dihentikan dan dijauhkan, supaya tidak lewat dan merebut sasaran bicara di tengah uji.
func _singkirkan_pejalan() -> void:
	for n in _adegan.get_children():
		if n.name.begins_with("Pejalan"):
			n.process_mode = Node.PROCESS_MODE_DISABLED
			(n as Node3D).position.x = -5000.0


## Tekan terus sampai muncul pilihan atau dialog selesai.
func _lewati(d: Dialog) -> void:
	for k in 60:
		if not d.aktif or d._pilih >= 0:
			return
		d.tekan()
		await _tunggu(2)


func _uji() -> void:
	var d: Dialog = _adegan.get_node("Dialog")
	var lok: Lokasi = _adegan.get_node("Lokasi")
	var waktu: Waktu = _adegan.get_node("Waktu")
	var pemain: Pemain = _adegan.get_node("Pemain")
	await _tunggu(5)
	_cek("lokasi awal gang", lok.aktif == "gang" and _adegan.has_node("Dunia"))
	var uang0 := Status.uang

	# --- penanda pintu ke Jalan Pasar tampil walau pintunya jauh di luar layar
	await _tunggu(3)
	var layar := root.get_visible_rect().size
	var pn: Control = d._penanda[0] if d._penanda.size() > 0 else null
	_cek("penanda pintu tampil di layar", pn != null and pn.visible and pn.position.x >= 0.0
			and pn.position.x + pn.size.x <= layar.x and (pn.get_child(0) as Label).text == "Jalan Pasar >")
	await _foto("cerita_penanda")

	# --- NPC jauh di belakang (anak di gang samping, z 300) tidak bisa diajak bicara walau sejajar
	var anak := _titik("anak")
	pemain.position.x = anak.global_position.x
	await _tunggu(3)
	_cek("NPC jauh di belakang tidak terjangkau", d.skor(anak) == INF and d._sasaran != anak)

	# --- dua NPC dekat: yang di depan arah hadap pemain yang dipilih
	var ibu_p := _adegan.get_node_or_null("Pejalan_00_ibu_payung") as Node3D
	var sari := _titik("bu_sari")
	if ibu_p:
		var kec0: float = ibu_p.get("kecepatan")
		ibu_p.set("kecepatan", 0.0)
		ibu_p.position.x = sari.global_position.x + 30.0
		pemain.position.x = sari.global_position.x + 15.0
		pemain.arah = 1.0
		d._sasaran = null
		await _tunggu(3)
		_cek("dua NPC: pilih yang di depan (kanan)", d._sasaran != null and d._sasaran.id == "ibu_payung")
		pemain.arah = -1.0
		d._sasaran = null
		await _tunggu(3)
		_cek("dua NPC: pilih yang di depan (kiri)", d._sasaran == sari)
		await _foto("cerita_dua_npc")
		ibu_p.set("kecepatan", kec0)
		ibu_p.position.x = 600.0
	_cek("ikon bicara dekat kepala", sari.tinggi_ikon > 60.0 and sari.tinggi_ikon < 95.0)

	# --- Bu Sari: pilihan beli teh (sentuh: menyala saat ditekan, dipilih saat jari diangkat di tombol yang sama)
	_cek("dialog Bu Sari terbuka", await _bicara("bu_sari"))
	await _lewati(d)
	_cek("pilihan muncul", d._pilih == 0 and d._pilihan.size() == 2)
	var o0: Control = d._opsi[0]
	var o1: Control = d._opsi[1]
	_cek("pilihan di atas kotak dialog, rata kanan", o1.position.y + o1.size.y < d._kotak.position.y
			and absf(o0.position.x + o0.size.x - (d._kotak.position.x + d._kotak.size.x)) < 1.0
			and o0.size.y >= 30.0)
	await _tunggu(20)
	await _foto("cerita_pilihan")
	var tengah1 := o1.position + o1.size / 2.0
	d.ketuk(tengah1, true)
	_cek("sentuh menyalakan pilihan", d._pilih == 1)
	d.ketuk(Vector2(10, 10), false)
	_cek("jari lepas di luar: belum memilih", d._pilih == 1 and d.aktif)
	d.ketuk(Vector2(10, 10), true)
	_cek("sentuh di luar tombol tidak memilih", d._pilih == 1)
	d._geser_pilihan(1)
	_cek("geser pilihan", d._pilih == 0)
	var tengah0 := o0.position + o0.size / 2.0
	d.ketuk(tengah0, true)
	d.ketuk(tengah0, false)
	await _tunggu(2)
	await _lewati(d)
	_cek("dialog selesai", not d.aktif and pemain.bisa_gerak)
	_cek("uang berkurang 3000", Status.uang == uang0 - 3000)
	_cek("flag beli_teh", Status.flag.get("beli_teh", false) and Status.flag.get("bicara_bu_sari", false))
	_cek("simpul berikutnya 'lagi'", Cerita.simpul_awal("bu_sari") == "lagi")

	# --- Pak RT: terima titipan pesan
	_cek("dialog Pak RT terbuka", await _bicara("pak_rt"))
	await _lewati(d)
	d.tekan()
	await _tunggu(2)
	await _lewati(d)
	_cek("flag pesan_rt", Status.flag.get("pesan_rt", false))

	# --- jam berjalan saat bebas, berhenti saat dialog
	var m0 := Status.menit
	await _tunggu(30)
	_cek("jam berjalan", Status.menit > m0)
	await _bicara("mbah")
	var m1 := Status.menit
	await _tunggu(20)
	_cek("jam berhenti saat dialog", absf(Status.menit - m1) < 0.001)
	await _lewati(d)

	# --- pejalan berhenti saat diajak bicara
	var ibu := _adegan.get_node_or_null("Pejalan_00_ibu_payung") as Node3D
	if ibu:
		ibu.position.x = 600.0
		await _tunggu(2)
		var buka := await _bicara("ibu_payung")
		var x0 := ibu.position.x
		await _tunggu(20)
		_cek("pejalan berhenti saat bicara", buka and absf(ibu.position.x - x0) < 0.01)
		await _lewati(d)
		await _tunggu(10)
		_cek("pejalan jalan lagi", absf(ibu.position.x - x0) > 1.0)
	else:
		_cek("pejalan ibu payung ada", false)

	# --- pindah ke Jalan Pasar lewat titik pintu
	_cek("pintu ke pasar", await _bicara("ke_pasar"))
	for k in 120:
		await process_frame
		if lok.aktif == "pasar" and not lok.sedang_pindah:
			break
	_cek("lokasi pasar terpasang", lok.aktif == "pasar" and _adegan.has_node("Dunia") and DataJalan.lokasi == "pasar")
	_cek("hanya satu Dunia", _adegan.find_children("Dunia", "", false, false).size() == 1)
	_cek("pemain di titik kiri pasar", absf(pemain.position.x - float(DataJalan.info().titik.kiri)) < 1.0)
	_cek("bidang pantul pasar", _adegan.get_node("Kamera").get_node_or_null("BidangPantul") != null)
	await _tunggu(20)
	await _foto("cerita_pasar")

	# --- hansip menerima pesan, memberi upah
	var uang1 := Status.uang
	_cek("dialog hansip", await _bicara("hansip"))
	await _foto("cerita_hansip")
	await _lewati(d)
	_cek("pesan sampai + upah", Status.flag.get("pesan_sampai", false) and Status.uang == uang1 + 10000)

	# --- warga dekorasi: satu kalimat dari entri jenisnya
	var pejalan_dekor := ""
	for n in get_nodes_in_group("interaktif"):
		if (n as Interaktif).id.begins_with("warga_jas_hujan"):
			pejalan_dekor = (n as Interaktif).id
			break
	_cek("warga dekorasi punya kalimat", pejalan_dekor != "" and Cerita.simpul(pejalan_dekor, "awal").baris.size() == 1)

	# --- cuaca dan fajar mengikuti jam
	var h_awal := Cerita.jadwal(Cerita.waktu().hujan, 20.5)
	var h_subuh := Cerita.jadwal(Cerita.waktu().hujan, 28.6)
	_cek("jadwal hujan reda menjelang subuh", h_awal > 0.9 and h_subuh < 0.01)
	waktu.majukan(29.0 * 60.0 - Status.menit)
	await _tunggu(10)
	_cek("fajar menerangi suasana", waktu.terang > 0.5 and waktu._terang_lalu > 0.5)
	await _foto("cerita_subuh")
	waktu.majukan(29.6 * 60.0 - Status.menit)
	await _tunggu(5)
	_cek("penutup malam tampil", d.aktif and d._lawan == null and Status.flag.get("malam_selesai", false))
	await _foto("cerita_penutup")
	await _lewati(d)
	_cek("penutup malam selesai", not d.aktif and pemain.bisa_gerak)
	Status.hujan_paksa = 1.0
	waktu.majukan(0.0)
	await _tunggu(3)
	_cek("hujan paksaan cerita", absf(waktu.hujan - 1.0) < 0.01)
	Status.hujan_paksa = -1.0

	# --- simpan, ubah, muat
	_cek("simpan", Status.simpan(pemain.position.x))
	var simpan_uang := Status.uang
	Status.uang = 1
	Status.flag.clear()
	_cek("muat", Status.muat() and Status.uang == simpan_uang and Status.flag.get("pesan_sampai", false)
			and Status.lokasi == "pasar")

	# --- kembali ke gang
	_cek("pintu ke gang", await _bicara("ke_gang"))
	for k in 120:
		await process_frame
		if lok.aktif == "gang" and not lok.sedang_pindah:
			break
	_cek("kembali di gang, sisi kanan", lok.aktif == "gang" and pemain.position.x > 1500.0 and pemain.arah < 0.0)

	# --- menu jeda dan preset kualitas
	var menu: Menu = _adegan.get_node("Menu")
	_cek("dialog Mbah terbuka lagi", await _bicara("mbah"))
	menu.buka_jeda()
	await _tunggu(2)
	menu.tutup()
	await _tunggu(2)
	_cek("tutup jeda saat dialog: pemain tetap diam", d.aktif and not pemain.bisa_gerak)
	await _lewati(d)
	menu.buka_jeda()
	await _tunggu(3)
	_cek("jeda menghentikan adegan", paused and menu.keadaan == "jeda")
	await _foto("cerita_jeda")
	menu.tutup()
	await _tunggu(2)
	_cek("lanjut", not paused and pemain.bisa_gerak)
	var panel := _adegan.get_node("PanelDebug")
	Pengaturan.kualitas = "rendah"
	Pengaturan.terapkan(_adegan)
	await _tunggu(3)
	_cek("preset rendah", not panel.sakelar_nyala("Glow") and panel.sakelar_nyala("Pantulan 30Hz"))
	Pengaturan.kualitas = "tinggi"
	Pengaturan.terapkan(_adegan)
	await _tunggu(3)
	_cek("preset tinggi", panel.sakelar_nyala("Glow") and not panel.sakelar_nyala("Pantulan 1/2"))
	# --- menu utama: tampil di atas dunia, Mulai baru menutup menu dan mengembalikan kendali
	menu.buka_utama()
	await _tunggu(4)
	_cek("menu utama: pemain diam, jam berhenti", menu.keadaan == "utama" and not pemain.bisa_gerak and not waktu.jalan)
	await _foto("cerita_menu")
	menu._buka_atur()
	await _tunggu(3)
	await _foto("cerita_atur")
	_cek("halaman pengaturan", menu.keadaan == "atur" and menu._isi.get_child_count() == 5)
	menu.buka_utama()
	await _tunggu(2)
	menu._mulai_baru()
	await _tunggu(4)
	_cek("mulai baru", menu.keadaan == "" and pemain.bisa_gerak and waktu.jalan and Status.uang == 20000
			and Status.flag.is_empty() and lok.aktif == "gang")

	# --- sasaran bicara dilepas saat pemain menjauh (dulu ikon menempel pada NPC yang sudah ditinggalkan)
	_singkirkan_pejalan()
	var bu_sari := _titik("bu_sari")
	pemain.position.x = bu_sari.global_position.x - 4.0
	await _tunggu(3)
	_cek("sasaran: Bu Sari saat dekat", d._sasaran == bu_sari)
	var lepas := true
	while pemain.position.x < bu_sari.global_position.x + 420.0:
		pemain.position.x += 2.5
		await process_frame
		var sasaran := d._sasaran
		if sasaran != null and absf(sasaran.global_position.x - pemain.position.x) >= sasaran.jarak:
			lepas = false
	_cek("sasaran tidak pernah di luar jangkauan saat berjalan menjauh", lepas)

	# --- "Mulai baru" tidak menimpa simpanan, dan menanyakan dulu bila ada simpanan
	Status.uang = 777
	Status.flag = {"beli_teh": true}
	_cek("simpan sebelum mulai baru", Status.simpan(pemain.position.x))
	menu.buka_utama()
	await _tunggu(2)
	menu._tekan_mulai_baru()
	await _tunggu(2)
	_cek("mulai baru dengan simpanan: tanya dulu", menu.keadaan == "yakin" and Status.uang == 777)
	menu.buka_utama()
	await _tunggu(2)
	_cek("batal: kembali ke menu utama, keadaan utuh", menu.keadaan == "utama" and Status.uang == 777)
	menu._tekan_mulai_baru()
	await _tunggu(2)
	menu._mulai_baru()
	await _tunggu(4)
	_cek("mulai baru: keadaan baru", menu.keadaan == "" and Status.uang == 20000 and Status.flag.is_empty())
	var isi = JSON.parse_string(FileAccess.get_file_as_string(Status.BERKAS))
	_cek("simpanan lama belum tertimpa", isi is Dictionary and int(isi.uang) == 777)
	_cek("pintu ke pasar setelah mulai baru", await _bicara("ke_pasar"))
	for k in 120:
		await process_frame
		if lok.aktif == "pasar" and not lok.sedang_pindah:
			break
	isi = JSON.parse_string(FileAccess.get_file_as_string(Status.BERKAS))
	_cek("simpan otomatis saat pindah lokasi", isi is Dictionary and int(isi.uang) == 20000 and isi.lokasi == "pasar")

	# --- dialog terbuka -> jeda -> menu utama -> lanjutkan: dialog ditutup, pemain tidak terkunci
	_singkirkan_pejalan()
	_cek("dialog hansip terbuka", await _bicara("hansip"))
	menu.buka_jeda()
	await _tunggu(2)
	menu.buka_utama()
	await _tunggu(2)
	_cek("ke menu utama menutup dialog", not d.aktif and not d._kotak.visible and menu.keadaan == "utama")
	menu._lanjutkan()
	await _tunggu(4)
	_cek("lanjutkan: pemain bebas di lokasi simpanan", not d.aktif and pemain.bisa_gerak and lok.aktif == "pasar")
	_singkirkan_pejalan()
	_cek("dialog bisa dibuka lagi", await _bicara("hansip"))
	lok.pasang("gang")                     # lokasi dipasang ulang saat dialog terbuka (lawan bicara dibuang)
	await _tunggu(3)
	_cek("pasang lokasi menutup dialog", not d.aktif and pemain.bisa_gerak)
	_singkirkan_pejalan()
	pemain.position.x = _titik("bu_sari").global_position.x - 4.0
	await _tunggu(3)
	d.tekan()
	await _tunggu(2)
	_cek("dialog baru di lokasi baru", d.aktif and d._lawan == _titik("bu_sari"))
	await _lewati(d)
	Status.hapus_simpanan()
	print("UJI CERITA: ", "LULUS" if _ok else "GAGAL")
	quit(0 if _ok else 1)
