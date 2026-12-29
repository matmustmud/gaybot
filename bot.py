import discord
from discord.ext import commands
import gspread
import google.oauth2.service_account import Credentials
import os

# ================== ตั้งค่า ==================
TOKEN = os.getenv("TOKEN")

# ใช้ path เต็ม (แก้ตามเครื่องคุณ)
SHEET_ID = "19AWkAJ59gTRYIyMDeP679fk6j7wGJE0x_OpYtft6tDk/edit?gid=381197303#gid=381197303"

SHEET_NAME = "ห้ามปล่อยเช่า by เจ้าหนมปัง 🍞"
CREDENTIALS_FILE = "credentials.json"

# ================== ฟังก์ชันจัดการ Excel ==================
def get_sheet():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scopes)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_NAME)
    return sheet

def load_good_people():
    try:
        sheet = get_sheet()
        names = sheet.col_values(3)  # อ่านคอลัมน์ A
        # ตัดหัวตารางออก
        if names and names[0].strip() == "ชื่อ นามสกุล":
            names = names[3:]
        return set(name.strip().lower() for name in names if name.strip())
    except Exception as e:
        print(f"โหลด Google Sheets ไม่ได้: {e}")
        return set()

def add_name_to_sheet(name: str):
    sheet = get_sheet()
    existing = [n.strip().lower() for n in sheet.col_values(1)]
    
    if name.strip().lower() in existing:
        return False
    
    sheet.append_row([name.strip()])
    return True

def remove_name_from_sheet(name: str):
    sheet = get_sheet()
    names = sheet.col_values(1)
    
    for i, n in enumerate(names, start=1):
        if n.strip().lower() == name.strip().lower():
            sheet.delete_rows(i)
            return True
    return False
# โหลดรายชื่อตอนเริ่มต้น
good_people = load_good_people()

# ================== ตั้งค่าบอท ==================
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="/", ephemeral=True)

@bot.event
async def on_ready():
    print(f"บอทออนไลน์แล้ว: {bot.user}")
    print(f"โหลดรายชื่อคนดีแล้ว: {len(good_people)} คน")

# ========== คำสั่งเช็คชื่อ ==========
@bot.command(name="check")
async def check_name(ctx, *, name: str = None):
    """เช็คว่าคนนี้เป็นคนดีหรือไม่ เช่น /check สมชาย"""
    if not name:
        await ctx.send("กรุณาระบุชื่อด้วย เช่น `/check สมชาย`")
        return

    name = name.strip()

    if name.lower() in good_people:
        await ctx.send(f"**{name}** ไอนี่เป็นเก")
    else:
        await ctx.send("ไม่มีในรายชื่อ")

# ========== คำสั่งเพิ่มชื่อ ==========
@bot.command(name="add")
async def add_name(ctx, *, name: str = None):
    if not name:
        await ctx.send("กรุณาระบุชื่อด้วย เช่น `/add สมชาย`")
        return

    name = name.strip()
    success = save_name_to_excel(name)

    if success:
        good_people.add(name.lower())
        await ctx.send(f"เพิ่ม **{name}** เข้าไปในรายชื่อคนเป็นเกเรียบร้อยแล้ว ✅")
    else:
        await ctx.send(f"**{name}** มีอยู่ในรายชื่อแล้ว")

# ========== คำสั่งลบชื่อ ==========
@bot.command(name="remove")
@commands.has_permissions(administrator=True)  # จำกัดให้แอดมิน (เอาออกได้ถ้าต้องการ)
async def remove_name(ctx, *, name: str = None):
    if not name:
        await ctx.send("กรุณาระบุชื่อด้วย เช่น `/remove สมชาย`")
        return

    name = name.strip()
    success = remove_name_from_sheet(name)

    if success:
        good_people.discard(name.lower())
        await ctx.send(f"ลบ **{name}** ลาออกจากการเป็นเก")
    else:
        await ctx.send(f"ไม่พบ **{name}** ในรายชื่อ")

# ========== คำสั่งดูรายชื่อ ==========
@bot.command(name="list")
async def list_names(ctx):
   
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

bot.run(TOKEN)
