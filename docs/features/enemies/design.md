# Enemies

**Status:** designed · **Updated:** 2026-11-27 · [GDD](../../GDD.md)

Musuh dan boss di keempat biome dirancang untuk menguji dua pilar inti: **Bahaya selalu terbaca** (setiap musuh punya siluet peran yang berbeda dan telegraf serangan yang kontras sebelum mengenai pemain) serta **Dua stance, satu keputusan setiap detik** (komposisi musuh di tiap ruangan memaksa pemain berganti antara agresi Kitsune dan tangkisan/dorongan Koi; lihat [dual-stance](../dual-stance/design.md)).

## Rules
1. Setiap biome memiliki minimal 3 arketipe musuh biasa dengan siluet ukuran yang langsung terbaca dari kamera isometrik:
   - **Pengejar (Swarm):** kecil dan cepat, muncul berkelompok untuk menekan ruang gerak dan mendorong pemain memakai serangan cepat/area Kitsune.
   - **Penembak (Zoner):** ramping dengan inti cahaya pada tubuhnya yang menyala terang sebelum menembakkan proyektil, memberi umpan jelas untuk dipantulkan dengan tangkisan Koi.
   - **Penghancur (Bruiser):** lebar dan berlapis pelindung depan atau ayunan berat; kebal *stagger* dari depan sehingga mendorong pemain melakukan *dash* ke belakang lalu memicu *Ledakan Stance* atau tumpukan bakar Kitsunebi.
2. Setiap serangan musuh wajib memiliki fase **telegraf** (cahaya inti + pose ancang-ancang, disertai indikator area di lantai untuk serangan AoE) sebelum *hitbox* aktif. Musuh tidak boleh melukai pemain lewat sentuhan badan pasif (*contact damage*) saat diam.
3. Arsitektur AI memakai *Hierarchical FSM* (Idle, Alert, Combat, Staggered, Dead): sensor persepsi memperbarui posisi target ke *Blackboard* pada 8 Hz [ASSUMPTION] dengan jeda reaksi awal agar AI tidak terasa curang saat baru muncul.
4. Setiap biome ditutup oleh 1 **Boss Biome** berukuran 1,8 sampai 2,5 kali tinggi karakter utama dengan 2 fase pola serangan (berubah saat HP boss menyentuh 50% [ASSUMPTION]). Boss tidak bisa terkena *stagger* biasa, tetapi tetap menerima tumpukan Kitsunebi dan pantulan proyektil.

## Roster per Biome

| Biome | Pengejar (Swarm) | Penembak (Zoner) | Penghancur (Bruiser) | Boss Biome |
|---|---|---|---|---|
| 1. Hutan Peri yang Layu | Rootcrawler (anjing akar bertopeng porselen retak) | Spore-Spitter Dryad (batang kayu berongga penyembur spora) | Blighted Sentinel (patung elf marmer berahang tanaman karnivora) | **Titania, Arch-Dryad yang Layu** |
| 2. Tambang Kristal Kurcaci | Tunnel Stalker (penambang liar berkepak kristal kembar) | Prism Weaver (automaton cincin perunggu penembak kristal) | Slag Crusher Golem (golem batu berperekat urat kristal ungu) | **Forgelord Durgan, Raja Terkristalisasi** |
| 3. Sarang Naga | Cinder Whelp (anjing naga obsidian bercelah magma) | Ash-Throat Wyvern (wyvern penembak bola lahar) | Hoardclad Drake-Knight (kerangka naga berlapis lelehan emas) | **Ignivar, Wyrm Tulang & Obsidian** |
| 4. Istana Aldris | Royal Thrall (pembunuh berantai emas dengan belati kembar) | Arcane Summoner-Priest (pendeta berastrolab emas geometris) | Aegis Royal Guard (algojo zirah putih-emas berperisai menara) | **Raja Aldris, Sang Pemanggil Palsu** |

## Numbers
| Name | Value | Unit | What to watch in playtests |
|---|---|---|---|
| Jeda reaksi awal saat musuh melihat pemain | 0.3 [ASSUMPTION] | s | Pemain punya waktu membaca ruangan saat gelombang muncul |
| Durasi telegraf serangan melee biasa | 0.45 [ASSUMPTION] | s | Terbaca jelas tanpa terasa lamban |
| Durasi telegraf proyektil Penembak | 0.6 [ASSUMPTION] | s | Cukup waktu bagi pemain mengganti ke stance Koi untuk menangkis |
| Durasi telegraf hantaman berat Bruiser / Boss | 0.85 [ASSUMPTION] | s | Pemain sempat melakukan 1 kali dash keluar area |
| HP musuh Biome 1 (Swarm / Zoner / Bruiser) | 35 / 50 / 120 [ASSUMPTION] | HP | Swarm habis dalam 2 sampai 3 hit; Bruiser butuh kombinasi stance |
| HP Boss Biome 1 (Titania) | 900 [ASSUMPTION] | HP | Pertarungan boss pertama selesai dalam 90 sampai 150 detik |
| Pengali HP musuh per biome berikutnya | 1.45 [ASSUMPTION] | kali/biome | Mengimbangi pertumbuhan boon pemain |
| Ambang fase 2 Boss | 50 [ASSUMPTION] | % HP | Transisi fase terasa dramatis tepat di tengah pertarungan |

## Edge cases
- Musuh terlempar (*knockback* Koi) ke jurang atau sungai lava: musuh non-terbang menerima damage lingkungan per detik atau langsung hancur di jurang [ASSUMPTION]; item drop tetap muncul di tepi lantai terdekat yang bisa diinjak.
- Musuh terjebak di balik pilar lebih dari 2 detik tanpa kemajuan gerak: jalankan *repath*; jika gagal dua kali, batalkan target sementara agar ruangan tidak macet.
- Proyektil musuh yang dipantulkan tangkisan Koi berubah kepemilikan dan melukai musuh dengan 200% damage asli [ASSUMPTION].

## Open questions
- [ASSUMPTION] Mid-boss tiap biome memakai varian *elite* dari Bruiser biome tersebut (kecuali kemunculan Pahlawan Kerajaan sebagai rival mid-boss).
- Apakah Raja Aldris memiliki fase ke-3 khusus pada tingkat kesulitan *Ujian Pahlawan*?

## History
- 2026-11-27: designed.
- 2026-12-27: genangan spora (ruangan hutan dan fase 2 Titania) memakai permukaan berbuih. Tepinya mengikuti radius damage, dan genangan tampak samar selama 0,65 detik sebelum mulai melukai.
- 2026-12-27: lingkaran bahaya melee dilukis berduri dan terisi dari tengah sampai tepi tepat saat serangan keluar. Proyektil spora punya ekor searah gerak; warnanya biru saat dipantulkan Koi dan emas saat dipantulkan Komainu.
