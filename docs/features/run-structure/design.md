# Run structure

**Status:** designed · **Updated:** 2026-11-27 · [GDD](../../GDD.md)

Satu run adalah pendakian dari dasar Labirin Abyss ke Istana Aldris melewati 4 biome. Setiap ruangan adalah arena tertutup; setelah musuh habis, pintu-pintu terbuka dengan ikon hadiah di atasnya, dan pemain memilih jalan berdasarkan hadiah itu. Mati mengembalikan pemain ke kemah dengan mata uang meta yang tetap tersimpan, sesuai pilar "Setiap kematian memajukan cerita".

## Rules
1. Urutan biome tetap: Hutan Peri yang Layu, Tambang Kristal Kurcaci, Sarang Naga, Istana Aldris.
2. Setiap biome berisi sejumlah ruangan, satu ruangan mid-boss di tengah, dan ruangan boss di akhir. Boss biome 4 adalah Raja Pemanggil.
3. Ruangan combat berisi 2 sampai 3 gelombang musuh. Pintu terkunci sampai gelombang terakhir habis.
4. Setiap ruangan yang selesai menawarkan 1 sampai 3 pintu. Ikon di atas pintu menunjukkan hadiahnya: kontrak roh, koin, pemulihan HP, mata uang meta, atau ruangan NPC (toko pedagang, pos istirahat, ruang tawar-menawar).
5. Ruangan toko muncul minimal sekali per biome sebelum boss.
6. Mati: koin dan semua kontrak roh dari run itu hilang; mata uang meta tetap. Layar kematian menampilkan seed, biome dan ruangan, penyebab kematian, dan apa yang terbuka.
7. Satu seed per run. Setiap biome dan setiap kegunaan (tata letak, musuh, hadiah) memakai sub-seed sendiri, jadi seed yang sama selalu menghasilkan ruangan yang sama walau pemain bermain berbeda.
8. Ruangan pertama setiap biome aman selama 2 detik pertama [ASSUMPTION]: musuh baru menyerang setelah itu.

## Numbers
| Name | Value | Unit | What to watch in playtests |
|---|---|---|---|
| Jumlah biome | 4 | biome | |
| Ruangan per biome (termasuk mid-boss, tanpa boss) | 10 [ASSUMPTION] | ruangan | Satu biome selesai dalam 8 sampai 12 menit |
| Posisi mid-boss | ruangan 5 [ASSUMPTION] | ruangan | |
| Gelombang per ruangan combat | 2 sampai 3 [ASSUMPTION] | gelombang | |
| Pilihan pintu | 1 sampai 3 [ASSUMPTION] | pintu | |
| Target waktu run penuh | 30 sampai 40 | menit | |
| Target kematian pertama pemain baru | 5 sampai 15 | menit | |
| Pemulihan HP dari ruangan heal | 30 [ASSUMPTION] | % HP maks | |

## Edge cases
- Keluar game di tengah run: run disimpan di awal setiap ruangan [ASSUMPTION]; melanjutkan memulai ulang ruangan itu.
- Mati saat boss sudah 0 HP di frame yang sama: kemenangan dihitung.
- Semua pintu hadiah sama jenis: diizinkan, tapi maksimal 2 pintu dengan jenis yang sama [ASSUMPTION].
- Data run dan data profil (meta) disimpan terpisah, supaya mati tidak menghapus progres permanen.

## Open questions
- [ASSUMPTION] Ruangan dibuat dari kumpulan tata letak buatan tangan per biome, bukan generasi prosedural penuh.
- Perlu ruangan rahasia atau jalur bercabang antarbiome?

## History
- 2026-11-27: designed.
- 2026-12-27: gerbang boss memakai sprite bertema Titania, dan kelima pos di kemah punya bentuk sesuai peran teman. Gerbang kemah dan meja kafe ikut diganti. Pos dan meja menahan pemain.
- 2026-12-27: pintu hadiah memakai gerbang batu dengan lambang hadiah di tabirnya (bulu, petir, perisai, tetes air, koin, kamera). Pilar, semak duri, dinding, dan lantai ikut diganti; ukuran tabrakannya tidak berubah.
