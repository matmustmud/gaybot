import discord
from discord.ext import commands
import pandas as pd
import os

# ================== ตั้งค่า ==================
TOKEN = os.getenv("TOKEN") or "ใส่โทเคนสำรอง"

# ใช้ path เต็ม (แก้ตามเครื่องคุณ)
EXCEL_FILE = r"C:/python folder/bot/name.xlsx"
NAME_COLUMN = "ชื่อ"

# ================== ฟังก์ชันจัดการ Excel ==================
def ensure_excel_exists():
    if not os.path.exists(EXCEL_FILE):
        df = pd.DataFrame(columns=[NAME_COLUMN])
        df.to_excel(EXCEL_FILE, index=False)
        print("สร้างไฟล์ Excel ใหม่เรียบร้อย")

def load_good_people():
    ensure_excel_exists()
    try:
        df = pd.read_excel(EXCEL_FILE)
        if NAME_COLUMN in df.columns:
            names = df[NAME_COLUMN].dropna().astype(str).str.strip().tolist()
        else:
            names = df.iloc[:, 0].dropna().astype(str).str.strip().tolist()
        return set(name.lower() for name in names)
    except Exception as e:
        print(f"โหลด Excel ไม่ได้: {e}")
        return set()

def save_name_to_excel(name: str):
    ensure_excel_exists()
    df = pd.read_excel(EXCEL_FILE)

    if NAME_COLUMN not in df.columns:
        df = pd.DataFrame(columns=[NAME_COLUMN])

    name = name.strip()
    existing = df[NAME_COLUMN].astype(str).str.strip().str.lower().tolist()

    if name.lower() in existing:
        return False  # มีอยู่แล้ว

    new_row = pd.DataFrame({NAME_COLUMN: [name]})
    df = pd.concat([df, new_row], ignore_index=True)
    df.to_excel(EXCEL_FILE, index=False)
    return True

def remove_name_from_excel(name: str):
    ensure_excel_exists()
    df = pd.read_excel(EXCEL_FILE)

    if NAME_COLUMN not in df.columns:
        return False

    original_len = len(df)
    df = df[df[NAME_COLUMN].astype(str).str.strip().str.lower() != name.strip().lower()]

    if len(df) < original_len:
        df.to_excel(EXCEL_FILE, index=False)
        return True
    return False

# โหลดรายชื่อตอนเริ่มต้น
good_people = load_good_people()

# ================== ตั้งค่าบอท ==================
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"บอทออนไลน์แล้ว: {bot.user}")
    print(f"โหลดรายชื่อคนดีแล้ว: {len(good_people)} คน")

# ========== คำสั่งเช็คชื่อ ==========
@bot.command(name="check")
async def check_name(ctx, *, name: str = None):
    """เช็คว่าคนนี้เป็นคนดีหรือไม่ เช่น !check สมชาย"""
    if not name:
        await ctx.send("กรุณาระบุชื่อด้วย เช่น `!check สมชาย`")
        return

    name = name.strip()

    if name.lower() in good_people:
        await ctx.send(f"**{name}** เป็นคนดี ✅")
    else:
        await ctx.send("ไม่มีในรายชื่อ")

# ========== คำสั่งเพิ่มชื่อ ==========
@bot.command(name="add")
async def add_name(ctx, *, name: str = None):
    """เพิ่มชื่อลงรายชื่อคนดี เช่น !add สมชาย"""
    if not name:
        await ctx.send("กรุณาระบุชื่อด้วย เช่น `!add สมชาย`")
        return

    name = name.strip()
    success = save_name_to_excel(name)

    if success:
        good_people.add(name.lower())
        await ctx.send(f"เพิ่ม **{name}** เข้าไปในรายชื่อคนดีเรียบร้อยแล้ว ✅")
    else:
        await ctx.send(f"**{name}** มีอยู่ในรายชื่อแล้ว")

# ========== คำสั่งลบชื่อ ==========
@bot.command(name="remove")
@commands.has_permissions(administrator=True)  # จำกัดให้แอดมิน (เอาออกได้ถ้าต้องการ)
async def remove_name(ctx, *, name: str = None):
    """ลบชื่อออกจากรายชื่อคนดี เช่น !remove สมชาย"""
    if not name:
        await ctx.send("กรุณาระบุชื่อด้วย เช่น `!remove สมชาย`")
        return

    name = name.strip()
    success = remove_name_from_excel(name)

    if success:
        good_people.discard(name.lower())
        await ctx.send(f"ลบ **{name}** ออกจากรายชื่อคนดีเรียบร้อยแล้ว ❌")
    else:
        await ctx.send(f"ไม่พบ **{name}** ในรายชื่อ")

# ========== คำสั่งดูรายชื่อ ==========
@bot.command(name="list")
async def list_names(ctx):
    """แสดงรายชื่อคนดีทั้งหมด"""
    if not good_people:
        await ctx.send("ยังไม่มีรายชื่อคนดีเลย")
        return

    names = sorted(good_people)
    text = "**รายชื่อคนดี:**\n" + "\n".join(f"• {n}" for n in names)

    if len(text) > 1900:
        text = text[:1900] + "\n... (มีชื่อเยอะเกิน)"

    await ctx.send(text)

# ========== รีโหลดจาก Excel ==========
@bot.command(name="reload")
@commands.has_permissions(administrator=True)
async def reload_names(ctx):
    global good_people
    good_people = load_good_people()
    await ctx.send(f"รีโหลดรายชื่อเรียบร้อยแล้ว (มี {len(good_people)} คน)")

# จัดการ error
@check_name.error
@add_name.error
@remove_name.error
async def command_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("กรุณาระบุชื่อด้วยนะ")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("คุณไม่มีสิทธิ์ใช้คำสั่งนี้")

bot.run(TOKEN)