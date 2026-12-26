# MISCAST: Game Design Document

**Version:** 0.3 · **Updated:** 2026-11-27 · [Features](#feature-index) · [Decisions](#decisions) · [Change log](#change-log) · [Architecture](ARCHITECTURE.md)

## Summary
Tujuh sahabat yang sedang nongkrong di kafe terpanggil ke Kerajaan Aldris. Enam mendapat kelas berguna, sedangkan karakter utama mendapat kelas "???" (Error) dengan dua elemen bertolak belakang, lalu dibuang ke Labirin Abyss. Pemain bertarung naik dari dasar labirin ke istana, berganti stance api (Kitsune) dan air (Koi), mengumpulkan kontrak roh di setiap run. Saat mati, jiwanya ditarik kembali ke kemah teman-teman di dasar Abyss, lalu run dimulai lagi dengan opsi baru yang terbuka.

| | |
|---|---|
| Genre and camera | Action roguelite, kamera tetap atas tiga perempat (isometrik) |
| Audience | Remaja dan dewasa, pemain core yang suka action cepat |
| Platforms and input | PC, keyboard + mouse dan gamepad [ASSUMPTION] |
| Session | Satu run 30 sampai 40 menit kalau tamat; kematian pertama pemain baru di menit 5 sampai 15 |
| Engine | Unity 6000.6.10f1, proyek `MISCAST`; game 2D dengan sprite pra-render dari model 3D, seperti Hades (D-007) |
| Scope | Proyek pribadi atau tim kecil, tanpa deadline [ASSUMPTION] |
| References | Hades: struktur run, boon dari banyak sumber, hub yang hidup, cerita maju lewat kematian. Persona: gaya visual dan cut-in kritikal. Isekai "dibuang karena kelas lemah": premis cerita |

## Pillars
1. **Setiap kematian memajukan cerita.** Kembali ke kemah selalu membuka dialog, item, atau opsi baru. Tidak ada kematian yang hanya berarti "ulang dari awal".
2. **Dua stance, satu keputusan setiap detik.** Identitas combat adalah kapan berganti api dan air. Fitur yang tidak berinteraksi dengan stance tidak masuk MVP.
3. **Teman adalah sistem.** Setiap fungsi hub dipegang satu sahabat dari foto. Tidak ada vendor tanpa wajah.
4. **Bahaya selalu terbaca.** Gaya Persona yang berani (marun, navy, hitam, emas) tidak boleh menutupi telegraf serangan musuh. Kalau efek visual dan keterbacaan bentrok, keterbacaan menang.

## Core loop
```
Masuk labirin → bertarung per ruangan → pilih hadiah di pintu → kontrak roh menumpuk
→ mati atau menang → kembali ke kemah → belanja upgrade permanen dan bicara dengan teman → run baru
```
- **Seconds:** [player-combat](features/player-combat/design.md), [dual-stance](features/dual-stance/design.md)
- **Minutes:** ruangan, pilihan hadiah, boss per biome ([run-structure](features/run-structure/design.md))
- **Session and between sessions:** kemah, upgrade permanen, dialog teman, Ujian Pahlawan setelah tamat

## Feature index

| Feature | Status | Scope | Summary | Docs |
|---|---|---|---|---|
| Player combat | designed | MVP | Gerak, dash dengan i-frame, combo serangan, skill khusus | [design](features/player-combat/design.md) |
| Dual stance | designed | MVP | Ganti stance Kitsune (api, agresif) dan Koi (air, bertahan); ganti setelah dash memicu ledakan | [design](features/dual-stance/design.md) |
| Run structure | designed | MVP | 4 biome berisi ruangan, hadiah terlihat di pintu, boss per biome, mati kembali ke kemah | [design](features/run-structure/design.md) |
| Spirit contracts | designed | MVP | Boon dari roh hewan Jepang (M2: Karasu angin, Raiju petir, Komainu perlindungan; nanti: Okami, Tanuki) | [design](features/spirit-contracts/design.md) |
| Enemies | designed | MVP | 3 arketipe musuh (Swarm, Zoner, Bruiser) dan 1 Boss per biome dengan telegraf jelas | [design](features/enemies/design.md) |
| Hub camp | idea | MVP | Kemah di dasar Abyss di sekitar meja kafe; titik awal setiap run | - |
| Merchant | designed | MVP | Pedagang (pengambil selfie): toko keliling di ruangan ke-9 sebelum Boss dan ensiklopedia monster | [design](features/merchant/design.md) |
| Weapon forge | idea | later | Pandai Besi (hoodie cokelat): upgrade dan varian senjata | - |
| Rune tree | idea | later | Ahli Rune (sweater abu-abu): pohon skill permanen | - |
| Death keeper | idea | later | Necromancer (kaos tengkorak): rekap kematian, nyawa cadangan, ruang tawar-menawar | - |
| Quest board | idea | later | Koki Petualang (sweater biru): papan misi dan pos istirahat | - |
| Hero trials | idea | later | Pahlawan (jaket hijau): tingkat kesulitan bertumpuk setelah tamat, juga rival dan mid-boss | - |
| Weapons | idea | later | Pedang, tombak, gauntlet, busur, tongkat sihir | - |
| Koi to Ryu evolution | idea | later | Roh Koi berubah menjadi naga Ryu setelah upgrade besar | - |
| Story and dialogue | designed | later | Alur 4 babak, twist Pahlawan wadah pengorbanan, 7 kemenangan pembuka segel pulang, dan dialog reaktif di kemah | [design](features/story-and-dialogue/design.md) |
| Sprite baker | designed | MVP | Alat Editor Unity yang merekam animasi model 3D dari kamera tetap ke beberapa arah dan menyimpannya sebagai sprite sheet | [design](features/sprite-baker/design.md) |

## Direction
- **Cerita:** komedi persahabatan dengan misteri kerajaan. Nada ringan di kemah, serius di labirin.
- **Art:** Ilustrasi fantasi gelap dengan goresan pena tinta *sumi* bertaper, sapuan *gouache/watercolor* bertekstur kertas, dan pencahayaan *chiaroscuro* (70% bayangan gelap menyatu ke latar, 25% warna kain membumi marun kusam dan navy gelap, 5% aksen cahaya fokus; tanpa garis tepi stiker putih atau tempelan *halftone* instan). Dunia bergaya high fantasy Barat; roh kontrak bergaya hewan Jepang dengan ornamen *shimenawa*. Setiap biome punya satu warna dominan.
- **Pipeline grafis (seperti Hades):**
  - *Karakter dan musuh:* model 3D dengan tekstur dicat tangan (warna datar, garis tinta, tanpa pencahayaan real-time), dianimasikan, lalu di-render menjadi sprite sheet dari kamera atas tiga perempat. Di dalam game hanya sprite 2D yang tampil.
  - *Lingkungan:* lukisan 2D digital di atas geometri sederhana untuk tabrakan dan urutan gambar.
  - *Potret dialog dan cut-in kritikal:* ilustrasi 2D murni.
  - *Efek skill, stance, dan boon:* partikel dan sprite efek real-time di atas sprite karakter. Perbedaan stance dan boon ditampilkan lewat efek, bukan lewat sprite karakter, agar jumlah sprite tidak berlipat.
  - Arah render 8 arah, animasi direkam pada 30 fps [ASSUMPTION].
- **Game feel:** serangan kritikal memunculkan cut-in close-up mata karakter utama, maksimal satu kali per 10 detik agar tidak melelahkan [ASSUMPTION].

## Milestones
1. **M1, greybox core loop:** player combat, dual stance, run 5 ruangan dengan 1 jenis musuh, mati kembali ke kemah kosong · done when: pemain bisa mulai run, mati, dan mulai run baru dalam kurang dari 10 detik tanpa restart game.
2. **M2, biome pertama:** Hutan Peri yang Layu penuh, 3 roh kontrak, mid-boss dan boss · done when: run biome 1 selesai dalam 8 sampai 12 menit.
3. **M3, kemah hidup:** pedagang, pandai besi, rune tree, satu mata uang meta · done when: setiap kematian memberi minimal satu hal untuk dibelanjakan.
4. **M4, run penuh:** biome 2 sampai 4, boss terakhir Raja Pemanggil.

## Decisions

| ID | Date | Decision | Alternatives considered | Why | Affects |
|---|---|---|---|---|---|
| D-001 | 2026-11-27 | Tema isekai fantasy | alam gaib Nusantara | permintaan pemilik proyek | semua |
| D-002 | 2026-11-27 | Enam teman jadi NPC fungsional, bukan karakter yang bisa dimainkan | semua playable | fokus pada satu karakter utama dan hub yang hidup seperti Hades | hub camp, merchant, weapon forge, rune tree, death keeper, quest board, hero trials |
| D-003 | 2026-11-27 | Gaya visual JRPG anime ala Persona | ilustrasi lukis, anime umum, chibi | pilihan pemilik proyek | direction |
| D-004 | 2026-11-27 | Roh stance: Kitsune (api) dan Koi yang berevolusi jadi Ryu (air) | Phoenix dan Leviathan; Nekomata; Kawauso | hewan lebih akrab dan bergaya Jepang | [dual-stance](features/dual-stance/design.md) |
| D-005 | 2026-11-27 | Boss terakhir: Raja Pemanggil | twist yang lebih besar (misalnya Raja Iblis ternyata pihak baik) | pilihan pemilik proyek; cocok dengan premis "dibuang lalu kembali" | [run-structure](features/run-structure/design.md) |
| D-006 | 2026-11-27 | Roh pemberi boon: Karasu, Okami, Raiju, Tanuki, Komainu | Sylph, Fenrir, Raiju, Golem, Seraph; Tsuki no Usagi (cahaya, heal) | selaras dengan roh stance bergaya Jepang; Komainu dipilih pemilik proyek sebagai roh perlindungan ala Athena | spirit contracts |
| D-007 | 2026-11-27 | Pipeline grafis penuh seperti Hades: model 3D di-render jadi sprite 2D, lingkungan dilukis 2D, potret 2D | 3D toon real-time; campuran 3D real-time dan lukisan 2D | pilihan pemilik proyek: genre dan tampilan serupa Hades | direction, sprite baker, weapons |
| D-008 | 2026-11-27 | Judul game: MISCAST | Error Class, Class: Null, Table for Seven | pilihan pemilik proyek; merangkum mantra pemanggilan yang meleset sekaligus pahlawan buangan | semua |
| D-009 | 2026-11-27 | Perombakan arah art anti-slop: tinta sumi, gouache bertekstur, dan chiaroscuro 70/25/5 | panel diagonal halftone dengan tepi stiker putih dan maskot simetris | draf sebelumnya terlihat seperti AI slop; arah baru memberi bobot lukisan tangan dan atmosfer dungeon yang menyatu | direction |
| D-010 | 2026-11-27 | Alur cerita 4 babak: twist Pahlawan sebagai wadah pengorbanan raja dan syarat 7 kemenangan untuk True Ending | tamat penuh dalam 1 kemenangan; tanpa alasan naratif untuk run pasca-tamat | menyatukan siklus roguelite ala Hades dengan jumlah 7 sahabat di foto serta menjaga endgame tetap masuk akal | [story-and-dialogue](features/story-and-dialogue/design.md) |
| D-011 | 2026-11-27 | Pembeda Komainu vs Koi: Koi berupa tangkisan aktif manual (pantulan 200%), sedangkan Komainu berupa pantulan pasif tebasan/dash (100%) dan Perisai Gerbang 1 pukulan per ruangan | keduanya memakai tombol parry aktif yang sama | menjaga identitas stance Koi sekaligus membuat boon Komainu tetap bernilai di stance Kitsune maupun Koi | [spirit-contracts](features/spirit-contracts/design.md), [dual-stance](features/dual-stance/design.md) |

## Open questions
- **Assumptions to confirm:** platform PC dan input; 8 arah render dan 30 fps; scope tanpa deadline; batas cut-in kritikal; nama panggilan ketujuh karakter di dalam game.
- **Risks:** apakah kombinasi 3 roh kontrak di Biome 1 sudah menghasilkan variasi build yang terasa berbeda, diuji pada M2. Jumlah sprite berlipat (animasi × arah × senjata), diuji dengan membuat satu karakter utama dengan satu senjata lengkap lewat sprite baker sebelum karakter lain. Setiap perubahan animasi butuh render ulang, jadi sprite baker harus bisa merender satu karakter dengan satu klik.

## Change log
**0.1 (2026-11-27):** draf pertama dari sesi perencanaan; D-001 sampai D-009 dicatat.
**0.2 (2026-11-27):** [enemies](features/enemies/design.md) dan [story-and-dialogue](features/story-and-dialogue/design.md) dirancang; D-010 dicatat.
**0.3 (2026-11-27):** [spirit-contracts](features/spirit-contracts/design.md), [merchant](features/merchant/design.md), dan [ARCHITECTURE.md](ARCHITECTURE.md) ditambahkan untuk Milestone 2; D-011 dicatat.
