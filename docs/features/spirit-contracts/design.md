# Spirit contracts

**Status:** designed · **Updated:** 2026-11-27 · [GDD](../../GDD.md)

Kontrak roh hewan Jepang yang memberikan *Boon* pengubah gaya bertarung selama satu *run*. Fitur ini memperdalam pilar **Dua stance, satu keputusan setiap detik**: setiap *Boon* dirancang agar tetap berguna di kedua *stance* atau memperkuat sinergi pergantian antara Kitsune dan Koi (lihat [dual-stance](../dual-stance/design.md)).

## Rules
1. Menyelesaikan ruangan berpintu *Kontrak Roh* (atau membelinya di toko [merchant](../merchant/design.md)) membuka antarmuka pemilihan **1 dari 3 Boon acak** milik roh tersebut yang belum dimiliki pemain.
2. Permainan terjeda aman selama layar pemilihan *Boon* terbuka, dan pemilihan dapat dilakukan dengan klik mouse maupun navigasi tombol/gamepad (`1`, `2`, `3`, atau arah + konfirmasi).
3. Tiga roh pertama yang hadir pada Milestone 2 (Biome 1):
   - **Karasu (Angin):** kelincahan, tambahan *charge dash*, kecepatan gerak, dan hembusan pisau angin saat *dash*.
   - **Raiju (Petir):** sambaran petir berantai pada serangan kombo, penguat *Ledakan Stance*, dan kilat balasan saat menghindar.
   - **Komainu (Perlindungan):** pantulan proyektil pasif pada tebasan/*dash* dan perisai kuil penahan 1 pukulan setiap masuk ruangan baru.
4. **Pembeda tegas Komainu vs Stance Koi (D-011):**
   - *Tangkisan Air Koi* adalah aksi aktif manual lewat tombol *Skill Khusus* (jendela ketat `0.20 s`) yang memantulkan proyektil sebesar `200%` kerusakan dan memberi *stagger* balik.
   - *Boon Komainu* bersifat pasif atau otomatis menempel pada tebasan/*dash* (memantulkan proyektil sebesar `100%` kerusakan tanpa menghentikan ayunan kombo) atau berupa *Perisai Gerbang* yang menahan 1 serangan penuh di *stance* mana pun.
5. Seluruh *Boon* aktif hanya berlaku selama *run* berjalan dan dihapus bersih ketika pemain gugur atau menamatkan *run*.

## M2 Boon Catalog (3 Roh × 3 Boon)

| Roh | Nama Boon | Efek Mekanis |
|---|---|---|
| **Karasu** | Sayap Ganda Tengu | Menambah kapasitas maksimal *Dash* sebesar `+1 charge` |
| **Karasu** | Langkah Angin | Kecepatan gerak naik `+20%` dan pemulihan *Dash* lebih cepat `25%` |
| **Karasu** | Bulu Silet | Setiap kali melakukan *Dash*, menyayat musuh di sepanjang lintasan sebesar `18` kerusakan |
| **Raiju** | Cakar Kilat | Setiap serangan kombo menyambar maksimal `2` musuh terdekat lainnya sebesar `12` kerusakan petir |
| **Raiju** | Gemuruh Guntur | Kerusakan *Ledakan Stance* naik `+25` dan jangkauan areanya melebar `+1.0 m` |
| **Raiju** | Jejak Halilintar | Mengaktifkan *Skill Khusus* memanggil sambaran petir `30` kerusakan ke musuh terdekat |
| **Komainu** | Taring Penjaga (*A*) | Ayunan serangan dasar otomatis memantulkan proyektil musuh di depan sebesar `100%` kerusakan |
| **Komainu** | Langkah Suci | Melakukan *Dash* memantulkan proyektil yang bersentuhan di jalur *dash* sebesar `100%` kerusakan |
| **Komainu** | Perisai Gerbang (*Un*) | Memberi `1` lapis perisai suci setiap memasuki ruangan baru yang menyerap penuh `1` serangan musuh |

## Numbers
| Name | Value | Unit | What to watch in playtests |
|---|---|---|---|
| Jumlah pilihan Boon per kontrak | 3 | pilihan | Pemain selalu menemukan minimal 1 opsi yang cocok |
| Karasu: bonus charge dash | 1 [ASSUMPTION] | charge | Tidak membuat pemain kebal tanpa henti |
| Karasu: bonus kecepatan gerak | 20 [ASSUMPTION] | % | |
| Karasu: kerusakan Bulu Silet saat dash | 18 [ASSUMPTION] | damage | Membantu membersihkan Swarm kecil tanpa menggantikan kombo |
| Raiju: kerusakan petir berantai | 12 [ASSUMPTION] | damage | Terasa kuat terhadap kerumunan Rootcrawler |
| Raiju: jumlah pantulan petir berantai | 2 [ASSUMPTION] | target | |
| Raiju: bonus kerusakan Ledakan Stance | 25 [ASSUMPTION] | damage | Mendorong pemain rajin memicu Ledakan Stance |
| Komainu: pengali pantulan pasif proyektil | 1.0 [ASSUMPTION] | kali | Tetap di bawah pantulan manual Koi (`2.0` kali) |
| Komainu: lapis Perisai Gerbang per ruangan | 1 [ASSUMPTION] | lapis | Menyelamatkan kesalahan kecil tanpa membuat Boss terlalu mudah |

## Edge cases
- Pemain sudah memiliki hampir semua *Boon* dari satu roh sehingga sisa *Boon* kurang dari 3: tampilkan sisa *Boon* yang belum diambil; jika sudah habis semua, berikan hadiah pengganti berupa pemulihan `+15 HP` dan `+30 Koin Gaib`.
- Pemain memiliki *Taring Penjaga* (Komainu) sekaligus sedang mengaktifkan *Tangkisan Air* (Koi): prioritas diberikan pada *Tangkisan Air* Koi agar pemain tetap memperoleh pengali pantulan `200%`.
- *Perisai Gerbang* Komainu tidak menumpuk lintas ruangan (selalu disegarkan menjadi maksimal `1` lapis di awal ruangan).

## Open questions
- [ASSUMPTION] Dua roh sisanya (**Okami** es dan **Tanuki** tanah/ilusi) akan ditambahkan pada tahap pasca-M2 sesuai peta jalan GDD.
- Apakah tingkat kelangkaan (*Common / Rare / Epic*) perlu hadir sebelum M3, atau cukup satu tingkat kekuatan dulu di M2?

## History
- 2026-11-27: designed.
