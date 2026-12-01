"""
Ashuna AI - Bot Discord Interaktif
==================================
Bot chat AI dengan kepribadian Ashuna, karakter AI anime perempuan
yang ceria, imut, dan ramah. Berbahasa Indonesia.

Fitur:
1. Membalas kalau di-mention di channel mana saja
2. Membalas kalau namanya ("ashuna") disebut di pesan
3. Membalas DM (pesan pribadi)
4. Membalas semua pesan di channel khusus (ASHUNA_CHANNEL_ID, opsional)
5. /chat <pesan> - tanya apa saja ke Ashuna
6. /ashuna - kartu perkenalan Ashuna
7. /lupa - hapus ingatan obrolanmu dengan Ashuna
8. Memori percakapan per user (12 pesan terakhir) supaya obrolan nyambung
9. Indikator "mengetik" saat Ashuna sedang berpikir
10. AI: kalau GEMINI_API_KEY diisi -> Google Gemini (GRATIS, tanpa bayar)
    kalau OPENAI_API_KEY diisi -> OpenAI (gpt-4o-mini)
    kalau tidak ada keduanya -> jawaban fallback dari persona.json
    (gratis tapi kaku — hanya dari daftar yang sudah disiapkan)

Bot ini TERPISAH dari bot ticket di folder discord-ticket-bot.
Buat aplikasi Discord BARU bernama "Ashuna AI" di
https://discord.com/developers/applications - jangan pakai
aplikasi/token bot ticket.

Cara jalan:
  pip install -r requirements.txt
  cp .env.example .env   (lalu isi DISCORD_TOKEN + GEMINI_API_KEY)
  python main.py

Aktifkan Privileged Intent: Message Content.
Invite bot dengan scope bot + applications.commands.
"""
import json
import os
import random
from collections import defaultdict, deque

import discord
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
ASHUNA_CHANNEL_ID = int(os.getenv("ASHUNA_CHANNEL_ID", "0") or 0)
GUILD_ID = int(os.getenv("GUILD_ID", "0") or 0)

MAX_HISTORY = 12         # jumlah pesan terakhir yang diingat per user
MAX_REPLY_LEN = 1900     # batas aman di bawah limit Discord (2000 karakter)

# --- Muat persona ---
with open("persona.json", encoding="utf-8") as f:
    PERSONA = json.load(f)

SYSTEM_PROMPT = PERSONA["system_prompt"]
FALLBACK = PERSONA["fallback"]

# user_id -> deque berisi {"role": "user"/"assistant", "content": str}
memori: dict[int, deque] = defaultdict(lambda: deque(maxlen=MAX_HISTORY))


def simpan_memori(user_id: int, peran: str, isi: str) -> None:
    memori[user_id].append({"role": peran, "content": isi})


def riwayat(user_id: int) -> list[dict]:
    return list(memori[user_id])


# --- Fallback tanpa OpenAI: cocokkan kata kunci, pilih jawaban bervariasi ---
ATURAN_FALLBACK = [
    (["halo", "hai", "hi", "hello", "pagi", "siang", "sore", "malam", "annyeong", "selamat"], "greetings"),
    (["apa kabar", "kabar", "gimana kabar", "bagaimana kabar"], "how_are_you"),
    (["terima kasih", "makasih", "thanks", "thank you", "arigato"], "thanks"),
    (["dadah", "bye", "selamat tinggal", "sampai jumpa", "daag"], "bye"),
    (["siapa kamu", "kamu siapa", "nama kamu", "namamu", "siapa ashuna"], "about_me"),
    (["siapa yang buat", "siapa penciptamu", "yang membuatmu", "yang menciptakanmu", "dibuat oleh"], "who_created_you"),
    (["sedih", "galau", "menangis", "kecewa", "patah hati", "capek", "lelah", "stress", "stres", "bosan banget"], "sad"),
    (["senang", "bahagia", "gembira", "seru", "asik", "lucu banget"], "happy"),
    (["kpop", "k-pop", "lagu korea", "korean", "idol", "bias"], "kpop"),
    (["anime", "manga", "otaku"], "anime"),
    (["makan", "bibimbap", "tteokbokki", "kimchi", "boba", "lapar"], "food"),
    (["sayang", "cinta", "suka kamu", "cantik"], "love"),
    (["lagi apa", "sedang apa", "ngapain"], "what_doing"),
    (["bisa bantu", "tolong", "bantuan", "help", "kamu bisa apa"], "help"),
]


def jawaban_fallback(pesan: str) -> str:
    teks = pesan.lower()
    for kata_kunci, kategori in ATURAN_FALLBACK:
        if any(k in teks for k in kata_kunci):
            return random.choice(FALLBACK[kategori])
    return random.choice(FALLBACK["default"])


async def jawaban_gemini(user_id: int, pesan: str) -> str:
    """Pakai Google Gemini (gratis) kalau API key tersedia.
    Riwayat diubah ke format Gemini: role 'assistant' -> 'model',
    dan pesan pertama riwayat harus dari 'user' (Gemini menolak
    riwayat yang diawali 'model')."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=GEMINI_API_KEY)
    riwayat_gemini = []
    for m in riwayat(user_id):
        peran = "user" if m["role"] == "user" else "model"
        riwayat_gemini.append(
            types.Content(role=peran, parts=[types.Part(text=m["content"])])
        )
    # Buang pesan 'model' di awal riwayat (Gemini menolaknya).
    while riwayat_gemini and riwayat_gemini[0].role == "model":
        riwayat_gemini.pop(0)
    chat = client.aio.chats.create(
        model=GEMINI_MODEL,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
        history=riwayat_gemini,
    )
    resp = await chat.send_message(pesan)
    return resp.text.strip()


async def jawaban_openai(user_id: int, pesan: str) -> str:
    """Pakai OpenAI kalau API key tersedia, kalau gagal balik ke fallback."""
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(riwayat(user_id))
        messages.append({"role": "user", "content": pesan})
        resp = await client.chat.completions.create(
            model=OPENAI_MODEL, messages=messages, max_tokens=400, temperature=0.8
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        print(f"[OpenAI gagal, pakai fallback] {e}")
        return jawaban_fallback(pesan)


async def jawab(user_id: int, pesan: str) -> str:
    """Urutan AI: Gemini (gratis) dulu, lalu OpenAI, lalu fallback.
    Kalau Gemini gagal (mis. key salah / kuota habis), coba OpenAI
    kalau ada, baru fallback — supaya Ashuna tetap menjawab."""
    jawaban = None
    if GEMINI_API_KEY:
        try:
            jawaban = await jawaban_gemini(user_id, pesan)
        except Exception as e:
            print(f"[Gemini gagal, coba OpenAI/fallback] {e}")
    if jawaban is None and OPENAI_API_KEY:
        jawaban = await jawaban_openai(user_id, pesan)
    if jawaban is None:
        jawaban = jawaban_fallback(pesan)
    simpan_memori(user_id, "user", pesan)
    simpan_memori(user_id, "assistant", jawaban)
    return jawaban[:MAX_REPLY_LEN]


def harus_balas(message: discord.Message) -> bool:
    """Tentukan apakah Ashuna harus membalas pesan ini."""
    if message.author.bot:
        return False
    # DM selalu dibalas
    if isinstance(message.channel, discord.DMChannel):
        return True
    # Di-mention di channel mana saja
    if bot.user in message.mentions:
        return True
    # Namanya disebut di pesan (tanpa @), misal "ashuna halo"
    if "ashuna" in message.content.lower():
        return True
    # Channel khusus Ashuna (kalau diisi di .env)
    if ASHUNA_CHANNEL_ID and message.channel.id == ASHUNA_CHANNEL_ID:
        return True
    return False


# --- Bot ---
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_message(message: discord.Message):
    # Jangan balas command bot lain / command sendiri
    if message.content.strip().startswith("!"):
        await bot.process_commands(message)
        return
    if harus_balas(message):
        teks = message.content
        if bot.user:
            teks = teks.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "").strip()
        if not teks:
            teks = "halo"
        async with message.channel.typing():
            balasan = await jawab(message.author.id, teks)
        await message.reply(balasan)
    await bot.process_commands(message)


# --- Slash commands ---
@bot.tree.command(name="chat", description="Ngobrol dengan Ashuna")
async def chat_cmd(interaction: discord.Interaction, pesan: str):
    await interaction.response.defer()
    balasan = await jawab(interaction.user.id, pesan)
    await interaction.followup.send(balasan)


@bot.tree.command(name="ashuna", description="Kenalan dengan Ashuna")
async def ashuna_cmd(interaction: discord.Interaction):
    embed = discord.Embed(
        title=f"✨ {PERSONA['name']} — {PERSONA['title']}",
        description=PERSONA["description"],
        color=discord.Color.pink(),
    )
    embed.add_field(
        name="💖 Kepribadian",
        value=" • ".join(PERSONA["personality_traits"]),
        inline=False,
    )
    embed.add_field(name="👗 Outfit", value=PERSONA["outfit"], inline=False)
    embed.add_field(
        name="🎵 Yang Aku Suka",
        value=", ".join(PERSONA["likes"]),
        inline=False,
    )
    embed.add_field(
        name="💬 Cara Ngobrol",
        value=(
            "• Mention aku di channel mana saja\n"
            "• Sebut namaku di pesan, misal \"ashuna halo\"\n"
            "• Kirim DM langsung ke aku\n"
            "• Pakai `/chat` untuk bertanya apa saja\n"
            "• Kalau servermu punya channel khusus Ashuna, aku membalas semua pesan di sana"
        ),
        inline=False,
    )
    embed.set_footer(text="Ashuna AI • teman ngobrol yang ceria ♡")
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="lupa", description="Hapus ingatan obrolanmu dengan Ashuna")
async def lupa_cmd(interaction: discord.Interaction):
    memori.pop(interaction.user.id, None)
    await interaction.response.send_message(
        "Oke, aku sudah melupakan obrolan kita sebelumnya~ Kita mulai dari awal lagi ya! ♡",
        ephemeral=True,
    )


@bot.event
async def on_ready():
    try:
        if GUILD_ID:
            await bot.tree.sync(guild=discord.Object(id=GUILD_ID))
        else:
            await bot.tree.sync()
    except Exception as e:
        print(f"[sync gagal] {e}")
    if GEMINI_API_KEY:
        mode = f"Gemini ({GEMINI_MODEL})"
    elif OPENAI_API_KEY:
        mode = f"OpenAI ({OPENAI_MODEL})"
    else:
        mode = "fallback (persona.json)"
    channel = f" | channel khusus: {ASHUNA_CHANNEL_ID}" if ASHUNA_CHANNEL_ID else ""
    print(f"Ashuna AI online sebagai {bot.user} | Mode AI: {mode}{channel}")


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("DISCORD_TOKEN belum diisi di .env - lihat README.md")
    bot.run(TOKEN)
