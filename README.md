# Ashuna AI — Bot Discord Interaktif

Bot chat AI dengan kepribadian **Ashuna**, karakter AI anime perempuan
yang ceria, imut, dan ramah. Dia ngobrol dalam Bahasa Indonesia, suka
anime, K-pop, lagu Korea, dan makanan Korea, dengan outfit Korean style.

> Bot ini **TERPISAH** dari bot ticket di folder `discord-ticket-bot`.
> Jangan pakai aplikasi atau token bot ticket untuk Ashuna AI.

## Fitur

1. **Balas mention** — mention Ashuna di channel mana saja, dia membalas
2. **Balas kalau namanya disebut** — tulis "ashuna" di pesan, misal
   "ashuna halo", dia membalas walau tanpa @-mention
3. **Balas DM** — kirim pesan pribadi langsung ke Ashuna
4. **Channel khusus** — isi `ASHUNA_CHANNEL_ID` di `.env`, Ashuna membalas
   semua pesan di channel itu (opsional; kalau kosong, hanya mention/nama/DM)
5. **`/chat <pesan>`** — tanya apa saja ke Ashuna
6. **`/ashuna`** — kartu perkenalan Ashuna (kepribadian, outfit, kesukaan)
7. **Memori percakapan** — Ashuna mengingat 12 pesan terakhir dari setiap
   user, jadi obrolan terasa nyambung. `/lupa` untuk menghapus ingatannya
8. **Indikator mengetik** — Ashuna menampilkan "sedang mengetik" saat berpikir
9. **Ngobrol bebas pakai AI sungguhan** — isi `GEMINI_API_KEY` (Google Gemini,
   **gratis**, cukup akun Google) atau `OPENAI_API_KEY`, maka Ashuna menjawab
   dengan AI dan bisa ngobrol tentang apa saja secara natural. Kalau tidak
   ada kunci AI, jawaban dari `persona.json` (gratis tapi kaku — hanya dari
   daftar yang sudah disiapkan)

## Kunci AI gratis (Gemini)

Supaya Ashuna bisa ngobrol bebas (bukan cuma jawaban template):

1. Buka https://aistudio.google.com/apikey
2. Klik **Create API key** (gratis, cukup akun Google, tanpa kartu kredit)
3. Salin kuncinya, isi ke `GEMINI_API_KEY` di `.env`

Tanpa kunci ini Ashuna tetap jalan, tapi jawabannya terbatas pada daftar
di `persona.json` — terasa kaku dan tidak nyambung. Dengan Gemini, dia
bisa ngobrol tentang apa saja, mengingat obrolan, dan bercanda natural.

## 1. Buat aplikasi Discord BARU bernama "Ashuna AI"

> ⚠️ **Jangan pakai aplikasi bot ticket.** Buat aplikasi baru khusus Ashuna AI.

1. Buka https://discord.com/developers/applications → **New Application**,
   beri nama `Ashuna AI`
2. Menu **Bot** → **Reset Token**, salin tokennya
   - ⚠️ **Jangan pernah membagikan Bot Token di chat atau ke siapa pun.**
     Token itu seperti password bot. Kalau sampai tersebar, segera
     **Reset Token** di menu Bot dan pakai token yang baru.
3. Di menu Bot, aktifkan **Message Content Intent**
   (di bawah "Privileged Gateway Intents")
4. Menu **OAuth2 → URL Generator**: centang scope `bot` dan
   `applications.commands`, permission `Send Messages`, `Read Message History`,
   dan `Embed Links` (atau `Administrator` untuk paling mudah),
   lalu buka URL hasil generate dan invite bot ke server kamu

## 2. Jalankan

```bash
pip install -r requirements.txt
cp .env.example .env
# edit .env, isi DISCORD_TOKEN dengan token aplikasi "Ashuna AI" yang baru
python main.py
```

Kalau berhasil, terminal menampilkan `Ashuna AI online sebagai ...`.

Untuk mengisi `ASHUNA_CHANNEL_ID` atau `GUILD_ID`, aktifkan dulu
Developer Mode di Discord (Settings → Advanced), lalu klik kanan
channel/server → Copy ID.

## 3. Pakai di server

- Mention Ashuna di channel mana saja, misal `@Ashuna AI halo!`
- Sebut namanya di pesan, misal `ashuna lagi apa?` (tanpa @ juga dibalas)
- Kirim DM langsung ke Ashuna
- `/chat` — ngobrol apa saja, misal `/chat lagu kpop apa yang bagus?`
- `/ashuna` — lihat kartu perkenalan Ashuna
- `/lupa` — hapus ingatan obrolanmu dengan Ashuna

## Ubah kepribadian Ashuna

Edit `persona.json` — di sana ada nama, sifat, outfit, kesukaan,
system prompt untuk OpenAI, contoh balasan, sapaan, dan jawaban fallback.
Tidak perlu mengubah `main.py` untuk mengubah cara Ashuna bicara.

## File

- `main.py` — semua kode bot
- `persona.json` — profil, kepribadian, dan jawaban fallback Ashuna
- `requirements.txt` — library yang dibutuhkan
- `.env.example` — contoh konfigurasi, salin jadi `.env` (jangan commit `.env`!)
