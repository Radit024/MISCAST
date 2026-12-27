# Gaya art karakter 3D

Turunan dari arah art di [GDD](GDD.md) (D-007, D-009): tampilan serupa Hades, dengan identitas tinta *sumi* milik MISCAST. Yang ditiru adalah tekniknya, bukan karakter atau desain milik Supergiant.

Tokoh manusia (hero dan pedagang) memakai gaya anime sesuai D-003. Monster dan boss, termasuk Titania, memakai gaya tinta di bawah.

## Yang dipelajari dari Hades

| Aspek | Temuan | Sumber |
|---|---|---|
| Arah | Pena dan tinta, bukan lukisan halus. Pengaruh: Mike Mignola dan Fred Taylor | Supergiant (MCV) |
| Tekstur | Lampu dimatikan, blok warna datar per bagian, lalu garis hitam dilukis tangan di atasnya | Supergiant (Game Developer) |
| Nada warna | 2 sampai 3 warna per material: bayangan, dasar, sorot. Gradasi berlebih menghilangkan kesan komik | Pembuatan ulang Ares (80.lv) |
| Bayangan | Area tertutup diisi hitam pekat. Bentuk muncul dari cahaya, bukan dari garis tepi | Pembuatan ulang Ares dan Chronos (80.lv) |
| Bentuk | Bidang bersudut dan segitiga, anggota tubuh memanjang, tepi tajam | Pembuatan ulang Ares, Chronos, dan Zagreus (80.lv) |
| Animasi | Mocap menjadi dasar banyak gerakan, lalu diolah animator | Supergiant (MCV) |
| Efek serangan | Sabetan tampil sebagai bulan sabit terang berinti putih, lebih besar dari pedangnya | Pengamatan tangkapan layar di Steam |

Supergiant tidak memublikasikan palet, shader, atau jumlah frame per serangan. Angka di bawah adalah pilihan MISCAST.

## Aturan untuk tokoh manusia (anime)

- Kepala sedikit lebih besar dari proporsi nyata, badan ramping, kaki panjang.
- Permukaan halus tanpa bidang datar. Normal dihaluskan, karena bayangan dua warna mengubah tonjolan kecil menjadi bercak.
- Lipatan kain, jahitan, dan helai rambut dilukis di tekstur, lalu warnanya diratakan menjadi 3 sampai 4 nada.
- Mata besar dengan iris berwarna, pupil, dan kilau. Hidung dan mulut hanya garis kecil. Dagu runcing, tanpa kerutan.
- Kacamata hero hanya bingkai tipis tanpa permukaan lensa, supaya matanya selalu terlihat.
- Rambut berupa helai berbentuk daun yang berlapis, poni runcing dengan celah kulit di antaranya, dan satu cincin kilau.
- Setiap material hanya punya dasar, satu bayangan, dan sorot tipis. Tanpa goresan pena dan tanpa bidang hitam.
- Wajah selalu terang. Bayangan yang jatuh ke wajah hanya bayangan poni.
- Kontur tipis dan rata.
- Di sprite, kepala hero didongakkan 24° (`chin` di `render_sprites.py`) karena kamera game melihat dari atas.

Dasar aturan ini:

| Temuan | Sumber |
|---|---|
| Karakter Guilty Gear Xrd sekitar 40.000 poligon, tanpa normal map; wajah punya cahaya sendiri dan selalu terang | Game Watch, liputan GDC 2015 |
| Garis dalam butuh cara khusus karena garis di tekstur tampak bergerigi dari dekat | Famitsu, liputan GDC 2015 |
| Area di bawah poni dan kelopak mata dijaga tetap gelap; warna bayangan digeser, bukan sekadar digelapkan; tebal kontur diatur per bagian | Blog Tian (rendering karakter bergaya) |

Kedua tokoh dibangun di atas model dasar VRoid `HairSample_Male` (CC0, catatan lisensi di `ArtSource/Blender/Anime/Source/README.md`): wajah, tubuh, tangan, rambut, dan rangka tulang berasal dari sana. Pakaian dan perlengkapan diubah atau dibuat baru lewat skrip.

```
blender -b --factory-startup --python build_hero_anime.py
blender -b --factory-startup --python build_merchant_anime.py
```

Hasilnya masuk ke `ArtSource/Blender/Anime`, lengkap dengan animasinya. `miscast_anime.py` dan versi manusia di `Hades/` adalah percobaan lama yang sudah digantikan.

## Aturan untuk monster dan boss (tinta)

**Bentuk**
- Permukaan besar dipecah menjadi bidang datar. Tidak ada bentuk seperti balon.
- Rambut berupa gumpalan runcing, bukan helai halus.

**Warna**
- Setiap material hanya punya hitam, bayangan, dasar, dan sorot, dengan batas tegas.
- Bayangan bergeser ke ungu dingin, sorot bergeser ke hangat.
- Bayangan dilukis pada model dan ikut bergerak bersamanya. Tidak ada pencahayaan real-time.
- Tanpa pola kain, pori, atau noise realistis. Detail material ditulis dengan sedikit goresan tinta.
- Patokan 70/25/5 dari GDD: gelap, warna kain, aksen cahaya.

**Garis**
- Kontur luar hitam dengan tebal tidak rata, lebih tebal di sisi bawah.
- Satu garis cahaya tipis di sisi kanan siluet, warnanya sesuai karakter.

**Animasi**
- Ancang-ancang masuk cepat lalu ditahan, tebasan selesai dalam 2 frame, lalu pose akhir ditahan sebelum kembali.
- Pose kunci harus terbaca sebagai siluet dari kamera 38°.
- Tebasan memakai *smear* berbentuk bulan sabit, tampil 3 frame.

## Cara membuat

Untuk monster dan boss, jalankan `build_*.py` di `ArtSource/Blender` dengan `-- --hades`. Hasilnya masuk ke `ArtSource/Blender/Hades`.

Sprite 8 arah untuk game (hero, pedagang, Rootcrawler, Spore Spitter, Blighted Sentinel, Elder Sentinel, Titania):

```
blender --background Anime/Hero_Miscast_Anime.blend --python render_sprites.py -- <folder sementara>
python render_sprites.py Hero_Miscast <folder sementara>
```

Pedagang memakai `Anime/NPC_Merchant_Anime.blend`. Properti (gerobak, meja toko, gerbang, pos kemah, meja kafe, pilar, semak duri, dinding) dirender dari satu sudut kamera game:

```
blender --background Hades/Prop_MerchantCart.blend --python render_props.py -- <folder sementara>
blender --background Hades/Prop_CampAndBossGate.blend --python render_props.py -- <folder sementara>
blender --background Hades/Prop_Biome1_GatesAndShrine.blend --python render_props.py -- <folder sementara>
blender --background Hades/Prop_WallsAndBriar.blend --python render_props.py -- <folder sementara>
python render_props.py <folder sementara>
blender --background --factory-startup --python paint_floor.py
blender --background --factory-startup --python paint_spore_pool.py
blender --background --factory-startup --python paint_attack_fx.py
```

Musuh dan boss dirender dari file di `Hades/`. Ukuran sel dan daftar klip tiap karakter ada di `CHARACTERS` pada `render_sprites.py`. Langkah kedua butuh Pillow. Setelah itu bangun ulang scene dari menu MISCAST di Unity. Rinciannya ada di [sprite-baker](features/sprite-baker/design.md).

## Sumber
- [Game Watch: Guilty Gear Xrd di GDC 2015](https://game.watch.impress.co.jp/docs/news/20150307_691725.html)
- [Famitsu: Guilty Gear Xrd di GDC 2015](https://www.famitsu.com/news/201503/08073525.html)
- [Tian: Stylized Character Rendering](https://tianc377.github.io/posts/StylizedCharacterRendering)
- [Game Developer: karakter lukis tangan Hades](https://gamedeveloper.com/art/learn-how-supergiant-brought-i-hades-i-hand-painted-characters-to-life)
- [MCV: Behind the art of Hades](https://mcvuk.com/business-news/behind-the-art-of-hades-we-value-artistic-integrity-and-excellence-in-artistic-craft-at-supergiant-however-were-first-and-foremost-a-game-design-lead-team/)
- 80.lv, karya penggemar: [Ares](https://80.lv/articles/ares-from-hades-recreated-in-stunning-hand-painted-3d), [Chronos](https://80.lv/articles/creating-hand-painted-3d-fan-art-of-chronos-from-hades-2), [Zagreus](https://80.lv/articles/how-to-sculpt-zagreus-from-hades-in-3d/)
- [Hades di Steam](https://store.steampowered.com/app/1145360/Hades/)
