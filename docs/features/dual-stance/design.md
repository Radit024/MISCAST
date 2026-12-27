# Dual stance

**Status:** designed · **Updated:** 2026-11-27 · [GDD](../../GDD.md)

Karakter utama berganti antara stance Kitsune (api, merah) dan stance Koi (air, biru), sesuai warna sweater-nya. Kitsune untuk menyerang cepat, Koi untuk bertahan dan mengontrol jarak. Keputusan kapan berganti adalah inti pilar "Dua stance, satu keputusan setiap detik". Berganti tepat setelah dash memicu Ledakan Stance, sehingga pemain yang lincah dihadiahi.

## Rules
1. Run selalu dimulai dalam stance Kitsune.
2. Tombol ganti stance berlaku langsung kalau cooldown ganti sudah habis. Ganti stance tidak membatalkan dash, tapi membatalkan combo yang sedang berjalan.
3. **Kitsune (api):** kecepatan serangan naik. Setiap hit menambah 1 tumpukan Kitsunebi pada musuh; pada tumpukan maksimal, hit berikutnya meledak dan membakar musuh itu.
4. **Koi (air):** damage yang diterima berkurang dan setiap hit mendorong musuh mundur. Skill khusus menjadi tangkisan: kena serangan dalam jendela tangkis membatalkan damage dan memantulkan proyektil.
5. **Ledakan Stance:** ganti stance dalam jendela setelah dash berakhir memicu ledakan area di posisi karakter. Elemen ledakan mengikuti stance yang baru.
6. Roh stance aktif tampil di belakang karakter sebagai efek visual saat ganti stance dan saat serangan kritikal.
7. Boon dari roh kontrak bisa memberi efek berbeda di tiap stance (dirancang di fitur spirit contracts).

## Numbers
| Name | Value | Unit | What to watch in playtests |
|---|---|---|---|
| Cooldown ganti stance | 0.5 [ASSUMPTION] | s | Pemain berganti minimal 3 kali per ruangan |
| Kitsune: bonus kecepatan serangan | +25 [ASSUMPTION] | % | |
| Kitsune: tumpukan maksimal Kitsunebi | 3 [ASSUMPTION] | tumpukan | |
| Kitsune: damage bakar | 5 per detik selama 3 [ASSUMPTION] | damage/s, s | |
| Koi: pengurangan damage diterima | 25 [ASSUMPTION] | % | Koi tidak jadi stance yang selalu dipakai |
| Koi: dorongan per hit | 2 [ASSUMPTION] | m | |
| Koi: jendela tangkis | 0.2 [ASSUMPTION] | s | Tingkat tangkis berhasil 30 sampai 60% setelah 3 run |
| Jendela Ledakan Stance setelah dash | 0.25 [ASSUMPTION] | s | |
| Damage Ledakan Stance | 40 [ASSUMPTION] | damage | |
| Radius Ledakan Stance | 3 [ASSUMPTION] | m | |
| Cooldown Ledakan Stance | 4 [ASSUMPTION] | s | |

## Edge cases
- Ganti stance saat musuh punya tumpukan Kitsunebi: tumpukan tetap ada selama 3 s [ASSUMPTION], lalu hilang.
- Ganti stance selama jendela tangkis: tangkisan dibatalkan.
- Ledakan Stance saat cooldown: ganti stance tetap terjadi, ledakan tidak.
- Spam tombol ganti: input diabaikan selama cooldown, tanpa buffer.

## Open questions
- [ASSUMPTION] Koi berevolusi menjadi Ryu lewat fitur Koi to Ryu evolution, belum termasuk MVP.
- Satu tombol toggle, atau dua tombol terpisah (satu per stance)?

## History
- 2026-11-27: designed.
- 2026-12-27: tumpukan Kitsunebi tampil sebagai api berwajah rubah di atas musuh, satu per tumpukan. Pada tumpukan penuh warnanya menjadi putih panas, tanda hit Kitsune berikutnya meledak.
- 2026-12-27: lingkaran di kaki hero menunjukkan stance: sembilan ekor api untuk Kitsune, dua ikan koi untuk Koi, dan biru terang selama jendela tangkis. Lingkaran membesar selama Ledakan Stance siap dipakai.
- 2026-12-28: Ledakan Stance dilukis sebagai cincin api (Kitsune) atau cincin ombak (Koi) di tempat ledakan terjadi, dengan tepi pada radius damage. Musuh yang terbakar diselimuti lidah api selama efek bakar berlangsung.
