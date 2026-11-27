# Player combat

**Status:** designed · **Updated:** 2026-11-27 · [GDD](../../GDD.md)

Gerak dan aksi dasar karakter utama: berjalan, dash menembus bahaya, combo serangan, dan skill khusus. Semua aksi harus terasa responsif dan bisa dibatalkan dengan dash, supaya pemain selalu punya jalan keluar. Fitur ini menjadi dasar pilar "Dua stance, satu keputusan setiap detik": stance mengubah perilaku aksi-aksi di sini (lihat [dual-stance](../dual-stance/design.md)).

## Rules
1. Gerak 8 arah relatif terhadap kamera. Karakter menghadap arah bidikan (mouse atau stik kanan) saat menyerang, dan arah gerak saat tidak menyerang.
2. Dash bergerak lurus sejauh jarak dash dalam waktu dash, dengan i-frame selama durasi i-frame. Dash memakai satu charge; charge pulih satu per satu.
3. Dash bisa membatalkan serangan apa pun setelah frame hit terjadi, dan membatalkan skill khusus kapan saja.
4. Serangan dasar adalah combo 3 hit. Menekan serangan dalam jendela combo melanjutkan ke hit berikutnya; lewat dari jendela, combo kembali ke hit 1.
5. Skill khusus punya cooldown sendiri dan perilakunya ditentukan stance aktif.
6. Kena damage memberi i-frame singkat agar pemain tidak terkena multi-hit beruntun dari satu serangan.
7. HP 0 mengakhiri run, kecuali ada nyawa cadangan (fitur death keeper, nanti).

## Numbers
| Name | Value | Unit | What to watch in playtests |
|---|---|---|---|
| HP awal | 50 [ASSUMPTION] | HP | Mati di biome 1 terasa wajar, bukan karena 2 hit |
| Kecepatan gerak | 6.5 [ASSUMPTION] | m/s | Bisa menghindari proyektil lambat tanpa dash |
| Jarak dash | 4 [ASSUMPTION] | m | Cukup untuk keluar dari area AoE standar (radius 3 m) |
| Durasi dash | 0.15 [ASSUMPTION] | s | |
| I-frame dash | 0.15 [ASSUMPTION] | s | Tidak terasa curang atau terlalu ketat |
| Charge dash | 1 [ASSUMPTION] | charge | Boon bisa menambah jadi 2 |
| Pemulihan charge | 0.35 [ASSUMPTION] | s | |
| Damage combo (hit 1 / 2 / 3) | 15 / 15 / 25 [ASSUMPTION] | damage | Musuh biasa biome 1 mati dalam 2 sampai 3 combo |
| Jendela combo | 0.4 [ASSUMPTION] | s | |
| Cooldown skill khusus | 3 [ASSUMPTION] | s | |
| I-frame setelah kena hit | 0.5 [ASSUMPTION] | s | |

## Edge cases
- Dash saat stun: tidak bisa dash selama stun; stun maksimal 0.6 s [ASSUMPTION].
- Dash ke tepi jurang: dash berhenti di tepi, tidak jatuh [ASSUMPTION].
- Pause di tengah dash atau i-frame: timer ikut berhenti.
- Input spam serangan: input disimpan maksimal 1 buffer selama 0.15 s [ASSUMPTION].

## Open questions
- [ASSUMPTION] Senjata awal pedang; senjata lain masuk fitur weapons.
- Perlu tombol "cast" jarak jauh seperti Hades atau cukup serangan dan skill khusus?

## History
- 2026-11-27: designed.
