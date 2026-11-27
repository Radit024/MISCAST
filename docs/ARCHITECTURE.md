# MISCAST: Architecture

**Updated:** 2026-11-27 · [GDD](GDD.md)

## 1. Stack
| | |
|---|---|
| Engine / framework | Unity `6000.6.10f1` (Universal Render Pipeline `17.6.0`) |
| Language | C# 9 (.NET Standard 2.1) |
| Target runtime | Windows PC (Keyboard + Mouse dan Gamepad) |
| Key libraries | `com.unity.inputsystem` (`1.20.1`), `com.unity.ugui` (`2.6.0`), `com.unity.test-framework` (`1.8.0`) |

## 2. Structure
```text
Kemah Dasar Abyss (InCamp)
  └─ Masuk Gerbang Abyss ─► Biome 1: Ruangan 1..4 (Combat) ─► Pilih Pintu Hadiah / Boon 1-dari-3
                              ─► Ruangan 5 (Mid-Boss Penjaga Akar) ─► Pilih Boon Roh
                              ─► Ruangan 6..8 (Combat + Jebakan Spora) ─► Ruangan 9 (Toko Pedagang)
                              ─► Ruangan 10 (Boss Titania, 2 Fase) ─► Menang / Gugur ─► Kembali ke Kemah
```
Simulasi tempur berjalan pada `Update` dengan *time scale* normal (`1.0`), dan menjeda aksi tempur (`IsOverlayOpen`) ketika panel pemilihan 1-dari-3 *Boon* atau panel ringkasan akhir terbuka.

## 3. Module map
| Module / folder | Responsibility | Used by features |
|---|---|---|
| `Assets/_Game/Runtime/Data/` | Definisi `ScriptableObject` (`CombatConfigSO`, `BoonDefinitionSO`, `EnemyDefinitionSO`, `MerchantItemSO`, `BiomeDefinitionSO`) dan kanal event `GameEventBusSO` | [player-combat](features/player-combat/design.md), [dual-stance](features/dual-stance/design.md), [spirit-contracts](features/spirit-contracts/design.md), [enemies](features/enemies/design.md), [merchant](features/merchant/design.md) |
| `Assets/_Game/Runtime/Combat/` | Input pemain (`GameInputReader`), inventaris *Boon* aktif (`PlayerBoonLoadout`), kontrol gerak/kombo/stance (`PlayerActor`), dan proyektil pantul (`CombatProjectile`) | [player-combat](features/player-combat/design.md), [dual-stance](features/dual-stance/design.md), [spirit-contracts](features/spirit-contracts/design.md) |
| `Assets/_Game/Runtime/Enemies/` | Kesehatan & status bakar/stagger (`EnemyHealth`), AI FSM reguler & Mid-boss, pola 2 fase Boss Titania (`EnemyBrain`), serta jebakan spora lantai (`SporeHazardZone`) | [enemies](features/enemies/design.md) |
| `Assets/_Game/Runtime/Run/` | Pengarah 10 ruangan Biome 1, tata letak rintangan deterministik, pintu hadiah, dan meja toko Pedagang (`BiomeRunDirector`, `MerchantShopStation`) | [run-structure](features/run-structure/design.md), [merchant](features/merchant/design.md) |
| `Assets/_Game/Runtime/Presentation/` | Kamera isometrik (`IsometricFollowCamera`) dan antarmuka event-driven: HUD, bar HP Boss, pemilih 1-dari-3 *Boon*, dan toko Pedagang (`M2GameUiController`) | semua fitur MVP |
| `Assets/_Game/Editor/` | Generator otomatis aset `ScriptableObject`, material URP, dan scene `M2_Biome1_WitheredForest.unity` (`M2AssetAndSceneBuilder`) | perkakas Editor |
| `Assets/Prototypes/M1_CoreLoop/` | Kotak pasir prototipe M1 terisolasi (dipertahankan sebagai arsip acuan, tidak diimpor oleh `Miscast.Game`) | arsip M1 |

## 4. Cross-cutting conventions
- **Events / messaging:** Sistem lintas domain berkomunikasi lewat `GameEventBusSO` (`ScriptableObject` dengan event C# `[NonSerialized]` yang dibersihkan saat keluar Play Mode) sehingga HUD, pemilih *Boon*, kamera, dan pengarah ruangan tidak saling memegang ketergantungan statis.
- **Config and tuning:** Seluruh angka desain disimpan di aset `ScriptableObject` pada `Assets/_Game/Data/` dan tidak mengubah nilai aset saat Play Mode berjalan.
- **Randomness:** Satu `RunSeed` per pendakian; setiap nomor ruangan dan tujuan (tata letak rintangan, komposisi gelombang, pintu hadiah, maupun tawaran 3 *Boon*) menurunkan *sub-seed* terpisah lewat fungsi hash deterministik.
- **Rendering / UI layering:** `CanvasScaler` pada resolusi acuan `1920x1080` (`match = 0.5`), memakai token permukaan gelap terkalibrasi (`#121212` dan `#1E1E1E`), titik status geometris `6px` tanpa *pill badge* pada status non-interaktif, serta mendukung klik mouse dan pintasan tombol (`1`, `2`, `3`, `E`).

## 5. File layout
```text
Assets/
  _Game/
    Data/          # Aset .asset hasil pembangkitan Editor (Config, 9 Boon, 5 Enemy, 3 Shop Item, Biome 1)
    Materials/     # Material URP untuk lingkungan Hutan Peri, Kemah, Karakter, dan Musuh
    Scenes/        # Scene utama M2: M2_Biome1_WitheredForest.unity
    Runtime/       # Rakitan Miscast.Game
    Editor/        # Rakitan Miscast.Game.Editor (pembangun aset & scene otomatis)
    Tests/         # Pengujian otomatis NUnit EditMode dan PlayMode untuk M2
  Prototypes/
    M1_CoreLoop/   # Prototipe greybox M1 terisolasi
docs/              # GDD.md, ARCHITECTURE.md, dan catatan desain fitur
prototypes/        # BRIEF.md hasil uji M1
```

## 6. Testing and tooling
- Rangkaian pengujian M2 berada di `Assets/_Game/Tests/EditMode/` dan `Assets/_Game/Tests/PlayMode/`, dijalankan melalui Unity Test Runner di dalam Editor maupun lewat CLI `-runTests`.
- Pembangun otomatis `M2AssetAndSceneBuilder` (`MISCAST > Milestone 2 > Rebuild M2 Assets and Open Biome 1 Scene`) memastikan seluruh aset `.asset`, material, dan scene dapat dibangun ulang secara deterministik kapan saja.
