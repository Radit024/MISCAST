# MISCAST

MISCAST adalah game *action roguelite* isometrik di Unity 6 tentang tujuh sahabat yang tersedot ritual pemanggilan Kerajaan Aldris saat sedang berfoto bersama di meja kafe. Enam orang di antaranya memperoleh kelas tempur resmi dari kerajaan. Karakter utama justru menerima status cacat ritual karena tubuhnya menampung elemen api dan air secara bersamaan, lalu dibuang ke dasar Labirin Abyss.

Repositori ini saat ini memuat dokumen desain permainan ([docs/GDD.md](docs/GDD.md)) dan prototipe *greybox* Milestone 1 ([prototypes/m1-core-loop/BRIEF.md](prototypes/m1-core-loop/BRIEF.md)) untuk menguji putaran tempur dasar sebelum produksi aset penuh dimulai.

## Status pengembangan saat ini

Fitur yang sudah berjalan dan dapat dimainkan pada prototipe M1 (`Assets/Prototypes/M1_CoreLoop/`):

- Gerak 8 arah mengikuti sudut pandang kamera isometrik tiga perempat dengan kamera *smooth follow* yang bebas ketergantungan *frame rate*.
- *Dash* lurus sejauh 4 meter dengan *invulnerability frame*, pembatalan animasi pemulihan serangan, serta penahan tepi arena.
- Serangan dasar kombo 3 tahap dengan *input buffer* dan *skill* khusus sesuai *stance* aktif.
- Pergantian *stance* antara Kitsune (api: serang lebih cepat, menumpuk *Kitsunebi* hingga memicu ledakan bakar) dan Koi (air: meredam 25% kerusakan masuk, mendorong musuh, dan membuka jendela tangkisan pemantul proyektil sebesar 200% kerusakan).
- *Ledakan Stance* area apabila pemain mengganti *stance* dalam jeda 0,25 detik seusai *dash*.
- Siklus pendakian 5 ruangan dengan *sub-seed* deterministik, tiga variasi musuh *greybox* berpola *state machine* dan indikator telegraf serangan, pilihan pintu hadiah, serta kepulangan ke meja kafe Kemah Dasar Abyss saat gugur atau menyelesaikan ruangan ke-5.

Fitur yang masih berada pada tahap rancangan dokumen di folder [docs/features/](docs/features/) dan belum dibangun ke dalam kode:

- Empat biome penuh beserta pertarungan melawan para Boss Biome dan Raja Aldris ([docs/features/enemies/design.md](docs/features/enemies/design.md), [docs/features/run-structure/design.md](docs/features/run-structure/design.md)).
- Sistem kontrak *boon* dari lima roh hewan Jepang: Karasu, Okami, Raiju, Tanuki, dan Komainu.
- Fungsi keenam sahabat sebagai NPC di kemah (Pedagang, Pandai Besi, Ahli Rune, Necromancer, Koki Petualang, dan Pahlawan Kerajaan).
- Alur cerita empat babak dengan syarat 7 kemenangan pembuka segel pemulangan ([docs/features/story-and-dialogue/design.md](docs/features/story-and-dialogue/design.md)).
- Alat *Sprite Baker* di Unity Editor untuk merekam animasi model 3D bertekstur tinta ke *sprite sheet* 2D 8 arah.

## Cara menjalankan prototipe M1

Proyek ini menggunakan Unity `6000.6.10f1` dengan Universal Render Pipeline (`17.6.0`) dan paket Input System (`1.20.1`).

1. Buka Unity Hub, pilih **Add > Add project from disk**, lalu arahkan ke folder repositori ini.
2. Buka scene [Assets/Prototypes/M1_CoreLoop/M1_CoreLoop.unity](Assets/Prototypes/M1_CoreLoop/M1_CoreLoop.unity), atau jalankan menu **MISCAST > Prototype M1 > Build and Open M1 Scene** dari bilah menu atas Editor untuk membangun ulang scene secara otomatis.
3. Tekan tombol **Play**, lalu arahkan karakter dari samping meja kafe kayu menuju lingkaran sian Gerbang Abyss di sisi utara untuk memulai pendakian 5 ruangan.

### Kontrol permainan

| Aksi | Keyboard & Mouse | Gamepad |
|---|---|---|
| Gerak 8 arah | `WASD` atau Tombol Panah | Stik Kiri |
| Arah bidikan serangan | Kursor Mouse | Stik Kanan |
| Serangan kombo 3 tahap | Klik Kiri atau `J` | Tombol Barat (`X` / Kotak) |
| Skill khusus (Tebasan Api atau Tangkisan Air) | Klik Kanan atau `K` | Tombol Timur (`B` / Bulat) |
| Dash | `Spasi` atau `Shift Kiri` | Tombol Selatan (`A` / Silang) |
| Ganti stance (tekan seusai dash untuk Ledakan Stance) | `Q` atau `Tab` | `RB` / `R1` |
| Interaksi pintu atau bangkit cepat di kemah | `E` atau `Enter` | Tombol Utara (`Y` / Segitiga) |
| Kembali paksa ke kemah | `R` | `Select` / `Back` |

Seluruh angka penyeimbang tempur (HP, jarak *dash*, durasi jendela tangkis, kerusakan kombo, dan *cooldown*) disimpan terpusat di [Assets/Prototypes/M1_CoreLoop/Runtime/M1TuningConfig.cs](Assets/Prototypes/M1_CoreLoop/Runtime/M1TuningConfig.cs) dan dapat diubah langsung lewat panel Inspector pada objek `Player_Miscast`.

## Menjalankan pengujian otomatis

Prototipe M1 dilengkapi 2 pengujian *EditMode* (kecocokan angka konfigurasi terhadap GDD serta konsistensi *sub-seed* pada 500 *seed*) dan 4 pengujian *PlayMode* (jendela *Ledakan Stance*, tumpukan bakar *Kitsunebi*, redaman serta pantulan proyektil *Koi*, dan putaran penuh mulai-gugur-ulang di bawah 10 detik).

Anda dapat menjalankannya lewat jendela **Window > General > Test Runner** di dalam Unity Editor, atau melalui PowerShell saat Editor sedang ditutup:

```powershell
$unity = "D:\Unity\6000.6.10f1\Editor\Unity.exe"

# EditMode tests
$p = Start-Process -FilePath $unity -ArgumentList @(
    '-batchmode', '-nographics', '-projectPath', '.',
    '-runTests', '-testPlatform', 'EditMode',
    '-assemblyNames', 'Miscast.Prototypes.M1.EditModeTests',
    '-testResults', 'Logs\editmode-results.xml'
) -PassThru
while (-not $p.HasExited) { Start-Sleep -Seconds 2 }

# PlayMode tests
$p = Start-Process -FilePath $unity -ArgumentList @(
    '-batchmode', '-nographics', '-projectPath', '.',
    '-runTests', '-testPlatform', 'PlayMode',
    '-assemblyNames', 'Miscast.Prototypes.M1.PlayModeTests',
    '-testResults', 'Logs\playmode-results.xml'
) -PassThru
while (-not $p.HasExited) { Start-Sleep -Seconds 2 }
```

Sesuaikan variabel `$unity` dengan lokasi instalasi Unity `6000.6.10f1` di mesin Anda.

## Struktur direktori

| Jalur | Isi |
|---|---|
| [docs/GDD.md](docs/GDD.md) | Dokumen desain utama satu halaman, daftar fitur, milestone, dan catatan keputusan (`D-001` s.d. `D-010`) |
| [docs/features/](docs/features/) | Spesifikasi aturan dan angka awal untuk tiap fitur yang sudah dirancang (`player-combat`, `dual-stance`, `run-structure`, `enemies`, `story-and-dialogue`) |
| [prototypes/m1-core-loop/BRIEF.md](prototypes/m1-core-loop/BRIEF.md) | Pertanyaan uji coba, kriteria *keep/kill*, dan cakupan prototipe M1 |
| [Assets/Prototypes/M1_CoreLoop/Runtime/](Assets/Prototypes/M1_CoreLoop/Runtime/) | Kode runtime prototipe M1 dalam rakitan terisolasi `Miscast.Prototypes.M1` |
| [Assets/Prototypes/M1_CoreLoop/Editor/](Assets/Prototypes/M1_CoreLoop/Editor/) | Pembangun otomatis scene `M1_CoreLoop.unity` |
| [Assets/Prototypes/M1_CoreLoop/Tests/](Assets/Prototypes/M1_CoreLoop/Tests/) | Pengujian otomatis NUnit untuk *EditMode* dan *PlayMode* |
| `Assets/SourceFiles/` | Aset sampel bawaan template awal Unity (tidak diimpor oleh kode prototipe M1) |
