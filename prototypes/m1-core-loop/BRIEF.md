# Prototype M1 Brief: Dual-Stance 5-Room Core Loop (`MISCAST`)

```text
QUESTION:   Apakah keputusan berganti antara stance Kitsune (api, agresif + tumpukan bakar)
            dan stance Koi (air, dorongan + tangkis proyektil) serta memicu Ledakan Stance
            setelah dash terasa seru, terbaca, dan membuat pemain ingin langsung mengulang run
            dalam kurang dari 10 detik setelah mati?
CORE VERB:  Dash -> Ganti Stance (Ledakan Stance) -> Serang / Tangkis sesuai ancaman musuh.
THROWAWAY:  yes (terisolasi penuh di Assets/Prototypes/M1_CoreLoop/ tanpa menyentuh game utama;
            jika KEEP, arsitektur produksi ditulis ulang bersih dengan ScriptableObjects & Sprite Baker).
TIMEBOX:    1 sesi prototipe greybox (M1 pada GDD.md).
KEEP IF:    1) Pemain melakukan ganti stance minimal 3 kali per ruangan secara sadar (bukan salah pencet),
            2) Pemain berhasil memicu Ledakan Stance (dash -> ganti stance <= 0.25 dtk) atau tangkisan Koi,
            3) Setelah mati/menang kembali ke Kemah Meja Kafe, pemain memulai run baru dalam < 10 dtk tanpa diminta.
KILL IF:    1) Pemain menyelesaikan seluruh ruangan hanya dengan 1 stance tanpa merasa perlu berganti, atau
            2) Cooldown/jendela ganti stance terasa merepotkan jari dan memutus ritme combo serta dash.
RESULT:     2026-11-27 keep - putaran dasar 5 ruangan dan dual stance lulus verifikasi (6/6 tes lulus); lanjut ke arsitektur produksi M2 di Assets/_Game/.
```

## Cakupan M1 (Sesuai `docs/GDD.md` Milestone 1)
1. **Kemah Dasar Abyss (Greybox Hub):** Meja kafe kayu di tengah gua + Gerbang Abyss untuk memulai run baru dalam `< 10 detik` setelah mati atau tamat 5 ruangan.
2. **Player Combat (`docs/features/player-combat/design.md`):**
   - Gerak 8 arah relatif kamera isometrik tiga perempat (`6.5 m/s`), menghadap arah bidikan kursor/stik saat menyerang.
   - Dash lurus (`4 m` dalam `0.15 s`, *i-frame* `0.15 s`, pemulihan `0.35 s`), membatalkan pemulihan serangan & skill khusus, tertahan aman di tepi arena.
   - Combo serangan dasar 3 hit (`15 / 15 / 25` damage, jendela combo `0.4 s`, input buffer `0.15 s`).
   - Skill khusus (`cooldown 3 s`) yang perilakunya mengikuti stance aktif.
3. **Dual Stance (`docs/features/dual-stance/design.md`):**
   - **Kitsune (Merah Marun / Api):** kecepatan serang `+25%`, tiap hit menumpuk *Kitsunebi* (maks 3 tumpukan; hit berikutnya memicu ledakan bakar `5 dmg/s` selama `3 s`), skill khusus berupa tebasan terjang api.
   - **Koi (Biru Navy / Air):** damage masuk berkurang `25%`, tiap hit mendorong musuh `2 m`, skill khusus berupa jendela tangkis `0.2 s` yang membatalkan damage dan memantulkan proyektil musuh sebesar `200%` damage.
   - **Ledakan Stance:** ganti stance dalam `0.25 s` sesudah dash berakhir memicu gelombang kejut radius `3 m` sebesar `40` damage (`cooldown 4 s`).
4. **Run 5 Ruangan (`docs/features/run-structure/design.md` & `enemies/design.md`):**
   - 5 ruangan berurutan dengan masa aman awal `2 s` di ruangan pertama, gelombang musuh dengan telegraf serangan `0.45 s` (melee) dan `0.6 s` (proyektil untuk menguji tangkisan Koi), pintu hadiah terbuka saat gelombang habis (Pemulihan HP `+30%` atau Koin Gaib), serta rekap telemetri saat mati/menang sebelum kembali ke meja kafe Kemah.
