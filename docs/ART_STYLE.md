# Gaya art karakter 3D

Turunan dari arah art di [GDD](GDD.md) (D-007, D-009): tampilan serupa Hades, dengan identitas tinta *sumi* milik MISCAST. Yang ditiru adalah tekniknya, bukan karakter atau desain milik Supergiant.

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

## Aturan untuk MISCAST

**Bentuk**
- Tokoh manusia sekitar 7,5 sampai 8 kepala: kepala kecil, kaki panjang, pinggang ramping, tangan sedikit besar.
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

Jalankan `build_*.py` di `ArtSource/Blender` dengan `-- --hades`. Hasilnya masuk ke `ArtSource/Blender/Hades`.

Sprite 8 arah untuk game (hero, Rootcrawler, Spore Spitter, Blighted Sentinel, Elder Sentinel, Titania):

```
blender --background Hades/Hero_Miscast.blend --python render_sprites.py -- <folder sementara>
python render_sprites.py Hero_Miscast <folder sementara>
```

Ukuran sel dan daftar klip tiap karakter ada di `CHARACTERS` pada `render_sprites.py`. Langkah kedua butuh Pillow. Setelah itu bangun ulang scene dari menu MISCAST di Unity. Rinciannya ada di [sprite-baker](features/sprite-baker/design.md).

## Sumber
- [Game Developer: karakter lukis tangan Hades](https://gamedeveloper.com/art/learn-how-supergiant-brought-i-hades-i-hand-painted-characters-to-life)
- [MCV: Behind the art of Hades](https://mcvuk.com/business-news/behind-the-art-of-hades-we-value-artistic-integrity-and-excellence-in-artistic-craft-at-supergiant-however-were-first-and-foremost-a-game-design-lead-team/)
- 80.lv, karya penggemar: [Ares](https://80.lv/articles/ares-from-hades-recreated-in-stunning-hand-painted-3d), [Chronos](https://80.lv/articles/creating-hand-painted-3d-fan-art-of-chronos-from-hades-2), [Zagreus](https://80.lv/articles/how-to-sculpt-zagreus-from-hades-in-3d/)
- [Hades di Steam](https://store.steampowered.com/app/1145360/Hades/)
