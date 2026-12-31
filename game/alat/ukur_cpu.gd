## Ukur beban sisi CPU per frame di beberapa posisi: draw call, objek, segitiga, waktu CPU render
## (menyusun perintah gambar untuk layar + pantulan), dan waktu semua _process skrip.
##   godot --rendering-method mobile --resolution 1600x720 --script res://alat/ukur_cpu.gd -- x=250,990 frame=120
## Angka ini tidak bergantung pada kecepatan GPU, jadi bisa dibandingkan sebelum/sesudah di komputer mana pun.
extends SceneTree

var _xs: Array[float] = [250.0, 620.0, 990.0, 1500.0]
var _frame := 120
var _mulai := 0
var _skrip_us := 0
var _lokasi := ""


class Penanda extends Node:
	var aksi: Callable
	func _process(_d: float) -> void:
		aksi.call()


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("x="):
			_xs.clear()
			for s in a.substr(2).split(","):
				_xs.append(float(s))
		elif a.begins_with("frame="):
			_frame = a.substr(6).to_int()
		elif a.begins_with("lokasi="):
			_lokasi = a.substr(7)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var adegan: Node = load("res://adegan/utama.tscn").instantiate()
	root.add_child(adegan)
	var awal := Penanda.new()
	awal.process_priority = -1000000
	awal.aksi = func() -> void: _mulai = Time.get_ticks_usec()
	root.add_child(awal)
	var akhir := Penanda.new()
	akhir.process_priority = 1000000
	akhir.aksi = func() -> void: _skrip_us += Time.get_ticks_usec() - _mulai
	root.add_child(akhir)
	_jalan.call_deferred(adegan)


func _jalan(adegan: Node) -> void:
	if _lokasi != "" and adegan.has_node("Lokasi"):        # sesudah _ready Utama (yang memasang lokasi awal)
		adegan.get_node("Lokasi").pasang(_lokasi)
	var kam := adegan.get_node("Kamera")
	var pemain := adegan.get_node("Pemain") as Node3D
	pemain.process_mode = Node.PROCESS_MODE_DISABLED
	var vps: Array[RID] = [root.get_viewport_rid()]
	for nama in ["viewport_pantul", "viewport_coret"]:
		var v = kam.get(nama)
		if v is SubViewport:
			vps.append((v as SubViewport).get_viewport_rid())
	for v in vps:
		RenderingServer.viewport_set_measure_render_time(v, true)
	print("UKURCPU layar ", root.get_visible_rect().size, " lokasi ", DataJalan.lokasi)
	print("UKURCPU     x  draw  objek  segitiga  cpu_render  skrip   frame (ms)")
	for x in _xs:
		pemain.global_position.x = x
		kam.lompat()
		for i in 40:
			await process_frame
		var draw := 0.0
		var objek := 0.0
		var segi := 0.0
		var cpu := 0.0
		_skrip_us = 0
		var t0 := Time.get_ticks_usec()
		for i in _frame:
			await process_frame
			draw += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
			objek += Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)
			segi += Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
			for v in vps:
				cpu += RenderingServer.viewport_get_measured_render_time_cpu(v)
		var n := float(_frame)
		print("UKURCPU %5d %5d %6d %9d %10.2f %6.2f %7.2f" % [x, draw / n, objek / n, segi / n, cpu / n,
				_skrip_us / 1000.0 / n, (Time.get_ticks_usec() - t0) / 1000.0 / n])
	quit()
