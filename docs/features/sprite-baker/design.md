# Sprite Baker

**Status:** designed · **Scope:** MVP · **GDD:** [GDD.md](../../GDD.md)

## Overview
Alat Editor Unity satu-klik (`MISCAST > Art Pipeline > 8-Direction Sprite Baker`) yang merekam model atau *prefab* karakter 3D ber-*shader* tinta *sumi* dari sudut kamera isometrik tetap (`38°` pitch) ke **8 arah mata angin** pada **30 fps**, lalu mengekspornya sebagai *sprite sheet* PNG berlatar transparan beserta konfigurasi pemotongan *sprite* otomatis sesuai keputusan pipeline `D-007`.

## Player experience
1. *Artist* atau pengembang membuka jendela **8-Direction Sprite Baker**, memilih *prefab* karakter 3D (misalnya `Hero_Miscast`), lalu menekan satu tombol **Bake 8-Direction Sprite Sheets**.
2. Alat merender setiap klip animasi (`Idle`, `Run`, `Slash`, `Dash`) dari 8 sudut putar tanpa perlu memutar kamera atau memotong *atlas* secara manual.
3. Hasil *sprite sheet* siap dipakai di dalam Unity dengan titik tumpu (*pivot*) kaki yang konsisten dan tepi transparan bersih tanpa bocor warna latar.

## Rules
1. **Sudut Kamera Tetap:** Kamera perekam menggunakan proyeksi *orthographic*, sudut tunduk (*pitch*) `38°`, dan memutar subjek pada 8 arah *yaw* (`0°, 45°, 90°, 135°, 180°, 225°, 270°, 315°` searah jarum jam dimulai dari menghadap Selatan/bawah layar).
2. **Laju Frame & Ukuran Sel:** Perekaman baku berjalan pada `30 fps` [ASSUMPTION] dengan resolusi per sel `256x256 px` [ASSUMPTION] (dapat diubah di jendela alat antara `128` sampai `512 px`) serta batas aman transparan minimal `8 px` dari tepi sel agar garis tinta *outline* tidak terpotong.
3. **Tata Letak Lembar (*Atlas Layout*):** Setiap klip animasi menghasilkan 1 berkas PNG bernama `<CharacterId>_<ClipName>_8dir.png` dengan **8 baris** (1 baris per arah) dan **N kolom** (1 kolom per *frame* sampel), ditambah berkas metadata `<CharacterId>_bake_manifest.json`.
4. **Pengaturan Impor Otomatis:** Saat PNG disimpan di bawah `Assets/_Game/Art/BakedSprites/`, alat otomatis mengatur `TextureImporter` menjadi `Sprite (2D and UI)`, `SpriteImportMode.Multiple`, `alphaIsTransparency = true`, `mipmapEnabled = false`, `FilterMode.Bilinear`, kompresi `BC7` / *High Quality*, serta memotong setiap sel dengan *pivot* di tengah telapak kaki `(0.5, 0.08)` [ASSUMPTION].
5. **Isolasi Pencahayaan Perekaman:** Perekaman dilakukan pada *layer* pratinjau terisolasi menggunakan `RenderTexture` `ARGB32` berlatar `Color(0, 0, 0, 0)` dan lampu arah tetap agar objek yang sedang berada di scene aktif tidak ikut terekam.

## Jalur Blender untuk karakter bergaya tinta
Karakter dengan gaya [ART_STYLE.md](../../ART_STYLE.md) direkam langsung di Blender, karena catnya berupa node Blender. Alat Unity di atas tetap untuk *prefab* 3D.

1. `render_sprites.py` di `ArtSource/Blender` menulis satu PNG per klip dan `<CharacterId>_sprites.json` ke `Assets/_Game/Art/Sprites/<CharacterId>/`.
2. Susunan baris sama: S, SW, W, NW, N, NE, E, SE dari atas. Skala `96 px` per meter. Ukuran sel mengikuti pose terlebar tiap karakter: hero 320, Rootcrawler 240, Spore Spitter 256, Blighted Sentinel 400 px. Boss memakai `72 px` per meter dengan sel 384 px, supaya memorinya sekitar separuh tetapi tetap lebih tajam dari layar 1080p.
3. Cahaya dilukis ulang untuk tiap arah, jadi punggung karakter tetap terbaca.
4. Gerak cepat direkam 30 fps; `Idle` dan langkah lambat 7,5 sampai 15 fps.
5. `MISCAST > Milestone 2 > Rebuild M2 Assets and Open Biome 1 Scene` mengimpor lembar tanpa pengecilan, membuat *prefab*, dan memasangnya di scene.
6. Di game, frame tebasan mengikuti waktu serangan sebenarnya. Efek sabit digambar real-time: tepinya sama dengan jangkauan serangan, warnanya mengikuti stance.
7. Musuh memakai klip `Idle`, `Move`, `Telegraph`, `Attack`, `Death`. Pukulan mendarat di frame `contactFrame`, lalu pose ditahan di `holdFrame` sampai musuh pulih, supaya celah untuk membalas terbaca. Selama ancang-ancang, badan musuh makin menyala dengan warna aksennya.
8. Boss bergantian memakai pukulan (`Telegraph`, `Attack`) dan tembakan (`Telegraph2`, `Attack2`). Badan Titania bernuansa hijau di fase 2.
9. Kedip putih saat musuh terkena dibatasi tiga kali per detik, supaya aman bagi pemain yang peka cahaya.
10. Pedagang dan properti belum punya sprite. Selama `spritePrefab` di definisi musuh kosong, game memakai bentuk sementara.

## Edge cases
- **Prefab tanpa `Animator` atau tanpa klip:** Alat tetap bisa merekam pose diam (*static turnaround* 1 kolom × 8 baris) dan menampilkan catatan informatif di jendela alat.
- **Model melebihi bingkai kamera:** Sebelum mulai merekam, alat menghitung `Bounds` gabungan seluruh `Renderer` pada subjek dan menyesuaikan `orthographicSize` otomatis dengan ruang aman `15%` agar ujung pedang saat mengayun tidak terpotong.
- **Rekam ulang aset yang sudah ada:** Berkas PNG dan potongan *sprite* diperbarui secara *idempotent* di jalur yang sama sehingga referensi aset tidak rusak.

## Persistence
Pengaturan terakhir jendela alat (target *prefab*, ukuran sel, `fps`, sudut *pitch*, dan folder keluaran) disimpan melalui `[SerializeField]` dan `EditorPrefs` per proyek. Hasil keluaran disimpan sebagai aset proyek di `Assets/_Game/Art/BakedSprites/<CharacterId>/`.

## Acceptance criteria
- [ ] Jendela Editor dapat dibuka lewat menu `MISCAST > Art Pipeline > 8-Direction Sprite Baker` dan menampilkan kontrol pilihan *prefab*, resolusi sel, `fps`, serta tombol rekam satu-klik.
- [ ] Menjalankan perekaman pada *prefab* karakter menghasilkan berkas PNG `ARGB32` berlatar transparan murni (alfa = `0` di luar siluet karakter) dan berkas `_bake_manifest.json`.
- [ ] Setiap berkas PNG hasil rekam terkonfigurasi otomatis sebagai `SpriteImportMode.Multiple` dengan `8 * frameCount` potongan *sprite* dan `mipmapEnabled = false`.
- [ ] Tes otomatis EditMode memverifikasi proses rekam satu-klik pada model 3D menghasilkan tekstur valid dengan piksel transparan di sudut sel dan piksel opak di tengah siluet.

## Out of scope
- Pembuatan ulang *mesh* 3D dari dalam Unity Editor (dilakukan di Blender 5.2).
- Penggabungan banyak karakter berbeda ke dalam satu *mega-atlas* lintas-biome.
