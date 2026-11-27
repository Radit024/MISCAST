# Story and dialogue

**Status:** designed · **Updated:** 2026-11-27 · [GDD](../../GDD.md)

Sistem cerita dan dialog yang mengikat siklus mati-hidup roguelite dengan persahabatan ketujuh karakter. Fitur ini menjalankan pilar **Setiap kematian memajukan cerita** dan **Teman adalah sistem**: tidak ada *cutscene* panjang yang memotong tempo aksi, melainkan percakapan singkat yang bereaksi langsung terhadap cara pemain mati, boss yang baru dihadapi, serta progres pembukaan segel pulang.

## Story acts

| Babak | Pemicu | Inti Cerita & Konsekuensi Gameplay |
|---|---|---|
| **Babak 0: Prolog ("Kilatan Terakhir")** | Mulai profil baru (sekali saja) | Kilatan *flash* kamera selfie di kafe lereng gunung bertabrakan dengan lingkaran sihir pemanggilan Kerajaan Aldris. Enam teman mendapat kelas unggulan; karakter utama berlabel `CLASS: [MISCAST]` karena menampung api dan air, lalu dibuang ke Abyss. Lima teman melompat menyusul dan Necromancer menancapkan Jangkar Jiwa ke meja kafe; sahabat ke-6 (Jaket Hijau / Pahlawan Kerajaan) tertahan di istana. Lanjut langsung ke tutorial tempur di dasar Abyss. |
| **Babak 1: Misteri Empat Lapis Kuburan** | Run ke-1 s.d. kemenangan pertama atas Raja Aldris | Tiap kematian menarik jiwa pemain kembali ke meja kafe. Empat biome menyingkap kejahatan raja: (1) Hutan Peri dikeringkan paksa untuk bahan bakar mantra pemanggilan, (2) Kristal tambang berasal dari jiwa perantau gagal terdahulu yang membatu, (3) Pertemuan dengan Si Jaket Hijau dan naga tulang Ignivar membongkar bahwa "Pahlawan Resmi" hanyalah wadah pengorbanan untuk memperpanjang umur Raja Aldris, sedangkan tubuh karakter utama (`MISCAST`) beracun bagi sang raja, (4) Kemenangan pertama atas Raja Aldris memecahkan Segel Mahkota ke-1. |
| **Babak 2: Tujuh Segel untuk Tujuh Sahabat** | Kemenangan ke-1 s.d. ke-6 atas Raja Aldris | Lingkaran pemulangan membutuhkan 7 Segel Mahkota yang dihancurkan satu per satu agar ketujuh sahabat dan meja kafe bisa pulang utuh. Tiap kemenangan memutus satu rantai sihir pada Si Jaket Hijau sehingga ia mulai turun diam-diam ke Kemah, mengisi bangku meja kafe, dan membuka fitur *Ujian Pahlawan* (lihat [run-structure](../run-structure/design.md)). Roh Koi juga berevolusi menjadi naga air Ryu pada babak ini. |
| **Babak 3: Klimaks & Epilog Endgame** | Kemenangan ke-7 dan seterusnya | Segel ke-7 hancur, Raja Aldris tumbang permanen, dan ketujuh sahabat kembali ke kafe di Bumi tepat sedetik setelah foto diambil. Meja kayu dan kamera artefak si Pedagang tetap terhubung sebagai jembatan rahasia dua dunia; roh-roh kontrak meminta bantuan mereka membersihkan gema sihir liar di Abyss sehingga *run endgame* tetap berjalan alami dengan formasi 7 sahabat lengkap di kemah. |

## Rules
1. Setiap kepulangan ke Kemah (mati maupun menang) memilih percakapan dari **antrean prioritas bersyarat** (*priority queue*): progres babak utama didahulukan, diikuti reaksi atas penyebab kematian terakhir (mis. terbunuh Boss tertentu), lalu obrolan santai persahabatan.
2. Maksimal sejumlah NPC tertentu yang menampilkan penanda dialog penting (`!`) dalam satu kali kepulangan ke kemah, agar pemain tidak kelelahan membaca sebelum memulai run berikutnya.
3. Pertemuan dengan Boss dan mid-boss Pahlawan Kerajaan menampilkan adu mulut singkat sebelum pertarungan dimulai yang tidak mengulang dialog yang sudah pernah muncul.
4. Lore disusun dalam **3 lapis** agar alur utama tetap jelas tanpa wajib membaca ensiklopedia:
   - *Lapis 1 (Wajib/Permukaan):* prolog, dialog utama meja kafe, dan dialog sebelum Boss.
   - *Lapis 2 (Eksplorasi):* percakapan opsional dengan teman di kemah dan roh pemberi boon.
   - *Lapis 3 (Mendalam):* catatan sejarah tiap monster, Boss, dan roh di **Album Kamera Pedagang** yang terbuka bertahap sesuai jumlah pertemuan/kemenangan.
5. Seluruh dialog bisa dilewati (*skip*) per baris maupun sekaligus tanpa membatalkan hadiah atau pembukaan fitur yang terikat pada percakapan tersebut.

## Numbers
| Name | Value | Unit | What to watch in playtests |
|---|---|---|---|
| Kemenangan atas Raja Aldris untuk True Ending | 7 | kemenangan | Terasa pas dengan 7 sahabat, tidak terlalu panjang untuk tamat cerita |
| Panjang satu percakapan NPC di kemah | 4 sampai 6 [ASSUMPTION] | baris | Selesai dibaca dalam 20 sampai 35 detik per NPC |
| Batas NPC berpenanda dialog baru per kepulangan | 3 [ASSUMPTION] | NPC | Pemain kembali bertarung dalam kurang dari 2 menit di kemah |
| Panjang adu mulut sebelum Boss | 2 sampai 3 [ASSUMPTION] | baris | Menjaga ketegangan tanpa memperlambat ulangan Boss |
| Durasi maksimal Prolog sebelum kontrol penuh | 90 [ASSUMPTION] | s | Pemain baru langsung menggerakkan karakter sebelum bosan |

## Edge cases
- Pemain veteran menang di run pertama atau sangat awal sebelum dialog pengungkapan Biome 1 sampai 3 habis: dialog kunci bab utama diprioritaskan otomatis di kemah dan di pertemuan Boss berikutnya tanpa merusak urutan logika cerita.
- Pemain mati berkali-kali oleh musuh yang sama: dialog ledekan spesifik hanya muncul sekali, lalu turun ke kolam respons umum agar tidak terdengar berulang.
- Pertarungan melawan Raja Aldris sesudah kemenangan ke-7 (fase Epilog): wujud Raja Aldris digantikan **Gema Mahkota Aldris** (manifestasi sisa lingkaran sihir) sehingga kemenangan permanen di cerita utama tidak batal.

## Open questions
- [ASSUMPTION] Nama panggilan ketujuh karakter di dalam dialog akan diisi sesuai nama panggilan yang ditentukan pemilik proyek sebelum penulisan naskah dialog penuh.
- Apakah dialog menggunakan teks + suara ekspresi singkat (*voice grunts* per karakter), atau teks murni?

## History
- 2026-11-27: designed.
