import discord
from discord.ext import commands
import gspread
from google.oauth2.service_account import Credentials
import os

# ================== ตั้งค่า ==================
TOKEN = os.getenv("TOKEN")

# ใส่ Spreadsheet ID ของคุณตรงนี้
SPREADSHEET_ID = "19AWkAJ59gTRYIyMDeP679fk6j7wGJE0x_OpYtft6tDk/edit?gid=381197303#gid=381197303"

# ชื่อชีต (ปกติคือ Sheet1)
SHEET_NAME = "ห้ามปล่อยเช่า by เจ้าหนมปัง 🍞"

# ไฟล์ credentials
CREDENTIALS_FILE = "credentials.json"

# ================== เชื่อมต่อ Google Sheets ==================
def get_sheet():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scopes)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(SPREADSHEET_ID).worksheet(SHEET_NAME)
    return sheet

def load_good_people():
    try:
        sheet = get_sheet()
        names = sheet.col_values(3)[2:]# อ่านคอลัมน์ A
        # ตัดหัวตารางออก
        return set(
            name.strip().lower()
            for name in names
            if name.strip()
        )
    except Exception as e:
        print(f"โหลด Google Sheets ไม่ได้: {e}")
        return set()

def add_name_to_sheet(name: str):
    sheet = get_sheet()
    existing = [n.strip().lower() for n in sheet.col_values(3)[2:]]
    
    if name.strip().lower() in existing:
        return False
    
    next_row = max(3, len(sheet.col_values(3)) + 1)

    sheet.update_cell(next_row, 3, name.strip())
    return True

def remove_name_from_sheet(name: str):
    sheet = get_sheet()
    names = sheet.col_values(3)

    for i, n in enumerate(names[2:], start=3):
        if n.strip().lower() == name.strip().lower():
            sheet.delete_rows(i)
            return True

    return False


# โหลดรายชื่อตอนเริ่มต้น
good_people = load_good_people()


# ================== ตั้งค่าบอท ==================
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)


@bot.event
async def on_ready():
    print(f"บอทออนไลน์แล้ว: {bot.user}")
    print(f"โหลดรายชื่อคนดีแล้ว: {len(good_people)} คน")


# ================== CHECK ==================
@bot.command(name="check")
async def check_name(ctx, *, name: str = None):
    if not name:
        await ctx.send("กรุณาระบุชื่อด้วย เช่น `!check สมชาย`")
        return

    name = name.strip()

    if name.lower() in good_people:
        await ctx.send(f"**{name}** เป็นคนดี ✅")
    else:
        await ctx.send("ไม่มีในรายชื่อ")


# ================== ADD ==================
@bot.command(name="add")
async def add_name(ctx, *, name: str = None):
    if not name:
        await ctx.send("กรุณาระบุชื่อด้วย เช่น `!add สมชาย`")
        return

    name = name.strip()

    try:
        success = add_name_to_sheet(name)

        if success:
            good_people.add(name.lower())
            await ctx.send(
                f"เพิ่ม **{name}** เข้าไปในรายชื่อคนดีเรียบร้อยแล้ว ✅"
            )
        else:
            await ctx.send(f"**{name}** มีอยู่ในรายชื่อแล้ว")

    except Exception as e:
        print(e)
        await ctx.send("เกิดข้อผิดพลาดในการเพิ่มข้อมูล")


# ================== REMOVE ==================
@bot.command(name="remove")
@commands.has_permissions(administrator=True)
async def remove_name(ctx, *, name: str = None):
    if not name:
        await ctx.send("กรุณาระบุชื่อด้วย เช่น `!remove สมชาย`")
        return

    name = name.strip()

    try:
        success = remove_name_from_sheet(name)

        if success:
            good_people.discard(name.lower())
            await ctx.send(
                f"ลบ **{name}** ออกจากรายชื่อคนดีเรียบร้อยแล้ว ❌"
            )
        else:
            await ctx.send(f"ไม่พบ **{name}** ในรายชื่อ")

    except Exception as e:
        print(e)
        await ctx.send("เกิดข้อผิดพลาดในการลบข้อมูล")


# ================== LIST ==================
@bot.command(name="list")
async def list_names(ctx):
    if not good_people:
        await ctx.send("ยังไม่มีรายชื่อคนดีเลย")
        return

    names = sorted(good_people)

    text = "**รายชื่อคนดี:**\n" + "\n".join(
        f"• {n}" for n in names
    )

    if len(text) > 1900:
        text = text[:1900] + "\n... (มีชื่อเยอะเกิน)"

    await ctx.send(text)


# ================== RELOAD ==================
@bot.command(name="reload")
@commands.has_permissions(administrator=True)
async def reload_names(ctx):
    global good_people

    good_people = load_good_people()

    await ctx.send(
        f"รีโหลดรายชื่อเรียบร้อยแล้ว (มี {len(good_people)} คน)"
    )


bot.run(TOKEN)
