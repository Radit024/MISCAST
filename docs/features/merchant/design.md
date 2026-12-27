# Merchant

**Status:** designed · **Updated:** 2026-11-27 · [GDD](../../GDD.md)

Toko keliling milik sahabat pemegang kamera (kelas Pedagang / *Item Box*) yang muncul di tengah pendakian sebelum Boss Biome. Fitur ini mewujudkan pilar **Teman adalah sistem** sekaligus memberi tempat belanja untuk **Koin Gaib** yang dikumpulkan selama *run* (lihat [run-structure](../run-structure/design.md)).

## Rules
1. Ruangan toko dijamin muncul tepat satu kali menjelang akhir biome sebelum ruangan Boss (pada Biome 1 muncul di ruangan ke-9 sebelum Boss Titania di ruangan ke-10 [ASSUMPTION]).
2. Ruangan toko bebas dari musuh; pintu menuju ruangan Boss langsung terbuka sehingga pemain bebas berbelanja atau langsung lewat.
3. Meja dagang menyediakan **3 barang** yang dibeli menggunakan **Koin Gaib** (*Run Coins*):
   - **Kopi Hangat Kemah:** memulihkan `40%` HP maksimal secara instan.
   - **Gulungan Kontrak Roh:** langsung membuka antarmuka pemilihan 1-dari-3 *Boon* acak dari [spirit-contracts](../spirit-contracts/design.md).
   - **Batu Asah Kilat:** meningkatkan kerusakan dasar serangan sebesar `+20%` hingga akhir *run*.
4. Setiap slot barang hanya dapat dibeli **1 kali** per kunjungan toko. Jika koin tidak cukup, interaksi menampilkan pesan jelas berapa kekurangan koinnya tanpa memotong koin pemain.
5. Pedagang selalu menghadap pemain. Ia melambai saat pemain masuk ke toko dan setiap kali barang terbeli.

## Numbers
| Name | Value | Unit | What to watch in playtests |
|---|---|---|---|
| Posisi kemunculan tetap di Biome 1 | ruangan 9 [ASSUMPTION] | ruangan | Pemain mengantongi cukup koin dari ruangan 1 sampai 8 |
| Harga Kopi Hangat (+40% HP) | 40 [ASSUMPTION] | koin | Terjangkau setelah membersihkan 3 sampai 4 ruangan |
| Harga Gulungan Kontrak Roh | 65 [ASSUMPTION] | koin | Pilihan menarik bila HP pemain masih penuh |
| Harga Batu Asah (+20% kerusakan) | 55 [ASSUMPTION] | koin | Rata-rata pemain bisa membeli 1 sampai 2 barang per toko |
| Perolehan koin per Swarm dan Zoner / Bruiser / mid-boss | 1 / 3 / 15 [ASSUMPTION] | koin | Total koin dari musuh sampai ruangan 9 berkisar 90 sampai 130 koin, di luar hadiah pintu koin |

## Edge cases
- HP pemain sudah penuh saat mencoba membeli *Kopi Hangat Kemah*: tolak transaksi dengan keterangan bahwa HP sudah penuh agar koin tidak terbuang sia-sia.
- Semua *Boon* di kolam M2 sudah dimiliki pemain saat membeli *Gulungan Kontrak Roh*: berikan kompensasi penguatan kerusakan `+15%` supaya pembelian tetap bernilai.

## Open questions
- [ASSUMPTION] Fitur **Album Kamera Ensiklopedia Monster** milik Pedagang di Kemah akan diaktifkan pada Milestone 3 saat kemah dihidupkan penuh.

## History
- 2026-11-27: designed.
- 2026-12-26: koin per musuh diturunkan; angka lama (6 / 20) menghasilkan sekitar 650 koin sebelum toko.
- 2026-12-27: kapsul pedagang diganti sprite 8 arah dari Blender; perilaku menyapa ditambahkan. Tenda dan meja diganti gerobak dan meja pajangan; keduanya kini menahan pemain.
