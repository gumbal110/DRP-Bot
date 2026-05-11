import os
import random
import sqlite3
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont, ImageOps
from io import BytesIO
import aiohttp

# ---------------- CONFIG ----------------

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

DB_PATH = "database.db"
GUILD_ID = 1502841210354663515

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


# ---------------- DB ----------------

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS dni (
            user_id INTEGER PRIMARY KEY,
            nombre TEXT,
            apellido TEXT,
            nacimiento TEXT,
            ocupacion TEXT,
            sexo TEXT,
            image_url TEXT,
            dni_number TEXT
        )
        """)
        conn.commit()


# ---------------- UTIL ----------------

def generate_dni():
    return f"DOM-{random.randint(100000, 999999)}"


def get_dni(user_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM dni WHERE user_id = ?", (user_id,))
        return cur.fetchone()


async def fetch_image_bytes(url: str):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    return await response.read()
    except Exception:
        return None
    return None


# ---------------- DNI IMAGE ----------------

def render_dni_card(data, photo_bytes, dni_number):
    width, height = 700, 420
    card = Image.new("RGB", (width, height), (247, 233, 198))
    draw = ImageDraw.Draw(card)

    try:
        title_font = ImageFont.truetype("arialbd.ttf", 28)
        label_font = ImageFont.truetype("arialbd.ttf", 13)
        value_font = ImageFont.truetype("arial.ttf", 16)
    except Exception:
        title_font = ImageFont.load_default()
        label_font = ImageFont.load_default()
        value_font = ImageFont.load_default()

    # Fondo y header
    draw.rectangle((0, 0, width, 85), fill=(236, 191, 92))
    draw.rounded_rectangle((15, 15, width - 15, height - 15), radius=25, outline=(150, 110, 45), width=3)

    draw.text((35, 20), "REPÚBLICA DOMINICANA", fill=(70, 40, 15), font=title_font)
    draw.text((35, 52), "DOCUMENTO NACIONAL DE IDENTIDAD RP", fill=(70, 40, 15), font=value_font)

    # Foto
    photo_box = (35, 105, 255, 355)
    draw.rounded_rectangle(photo_box, radius=15, fill=(225, 208, 177), outline=(150, 110, 45), width=2)

    if photo_bytes:
        try:
            photo = Image.open(BytesIO(photo_bytes)).convert("RGB")
            photo = ImageOps.fit(photo, (200, 230), Image.LANCZOS)
            card.paste(photo, (45, 115))
        except Exception:
            draw.text((100, 210), "FOTO", fill=(80, 50, 20), font=title_font)

    # Datos
    fields = [
        ("Número", dni_number),
        ("Nombre", f"{data['nombre']} {data['apellido']}"),
        ("Nacimiento", data["nacimiento"]),
        ("Sexo", data["sexo"]),
        ("Ocupación", data["ocupacion"]),
        ("Nacionalidad", "Dominicana"),
        ("Sangre", "O+"),
    ]

    x = 300
    y = 105
    spacing = 42

    for label, value in fields:
        draw.text((x, y), label.upper(), fill=(100, 60, 25), font=label_font)
        draw.text((x, y + 17), str(value), fill=(30, 20, 10), font=value_font)
        y += spacing

    buffer = BytesIO()
    card.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


# ---------------- MODAL ----------------

class DNIForm(discord.ui.Modal, title="Crear DNI RP"):

    nombre = discord.ui.TextInput(label="Nombre")
    apellido = discord.ui.TextInput(label="Apellido")
    nacimiento = discord.ui.TextInput(label="Nacimiento")
    ocupacion = discord.ui.TextInput(label="Ocupación")
    sexo = discord.ui.TextInput(label="Sexo")

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            "📎 Envía una imagen en este chat para generar tu DNI."
        )

        def check(m):
            return m.author.id == interaction.user.id and len(m.attachments) > 0

        try:
            msg = await bot.wait_for("message", check=check, timeout=120)
        except Exception:
            await interaction.followup.send("❌ Tiempo agotado.")
            return

        file = msg.attachments[0]
        img_bytes = await file.read()

        dni_number = generate_dni()

        data = {
            "nombre": self.nombre.value,
            "apellido": self.apellido.value,
            "nacimiento": self.nacimiento.value,
            "ocupacion": self.ocupacion.value,
            "sexo": self.sexo.value
        }

        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
            INSERT OR REPLACE INTO dni
            (user_id, nombre, apellido, nacimiento, ocupacion, sexo, image_url, dni_number)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                interaction.user.id,
                data["nombre"],
                data["apellido"],
                data["nacimiento"],
                data["ocupacion"],
                data["sexo"],
                file.url,
                dni_number
            ))
            conn.commit()

        buffer = render_dni_card(data, img_bytes, dni_number)

        await interaction.followup.send(
            file=discord.File(buffer, filename="dni.png")
        )


# ---------------- COMMANDS ----------------

@bot.tree.command(
    name="dni",
    description="Crear DNI RP",
    guild=discord.Object(id=GUILD_ID)
)
async def dni(interaction: discord.Interaction):
    existing = get_dni(interaction.user.id)

    if existing:
        await interaction.response.send_message(
            "❌ Ya tienes un DNI creado.",
            ephemeral=True
        )
        return

    await interaction.response.send_modal(DNIForm())


ver_group = app_commands.Group(
    name="ver",
    description="Ver información RP"
)


@ver_group.command(name="dni", description="Ver DNI")
async def ver_dni(interaction: discord.Interaction, usuario: discord.Member = None):
    target = usuario or interaction.user
    row = get_dni(target.id)

    if not row:
        await interaction.response.send_message(
            "❌ No tiene DNI guardado.",
            ephemeral=True
        )
        return

    photo_bytes = await fetch_image_bytes(row["image_url"])

    data = {
        "nombre": row["nombre"],
        "apellido": row["apellido"],
        "nacimiento": row["nacimiento"],
        "ocupacion": row["ocupacion"],
        "sexo": row["sexo"]
    }

    buffer = render_dni_card(data, photo_bytes, row["dni_number"])

    await interaction.response.send_message(
        file=discord.File(buffer, filename="dni.png")
    )


bot.tree.add_command(ver_group)


# ---------------- READY ----------------

@bot.event
async def on_ready():
    init_db()

    try:
        synced = await bot.tree.sync(guild=discord.Object(id=GUILD_ID))
        print(f"✅ Slash commands sincronizados: {len(synced)}")
    except Exception as e:
        print("❌ Error sync:", e)

    print(f"🤖 Bot activo como {bot.user}")


# ---------------- RUN ----------------

print("▶️ Iniciando bot...")

if not TOKEN:
    raise RuntimeError("Falta BOT_TOKEN en .env")

bot.run(TOKEN)