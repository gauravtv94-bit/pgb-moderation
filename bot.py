import discord
from discord import app_commands
from discord.ext import commands
from datetime import timedelta, datetime
import json, os
from threading import Thread
from flask import Flask

# =================================================
# 🔁 KEEP ALIVE SERVER (FOR HOSTS THAT NEED IT)
# =================================================
app = Flask("keep_alive")

@app.route("/")
def home():
    return "Bot is alive!"

def keep_alive():
    Thread(target=lambda: app.run(host="0.0.0.0", port=8080)).start()

# =================================================
# 🤖 BOT SETUP
# =================================================
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    raise RuntimeError("TOKEN not set in environment variables")

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# =================================================
# 📂 FILE HELPERS
# =================================================
def load(file, default):
    if not os.path.exists(file):
        with open(file, "w") as f:
            json.dump(default, f)
    with open(file, "r") as f:
        return json.load(f)

def save(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=2)

GEN_FILE = "gen_stock.json"
UPI_FILE = "upi.json"
CRYPTO_FILE = "crypto.json"

def is_mod(i: discord.Interaction):
    return i.user.guild_permissions.manage_guild

# =================================================
# ✅ READY
# =================================================
@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"✅ Bot online as {bot.user}")

# =================================================
# 👮 MODERATION
# =================================================
@bot.tree.command()
async def ban(i: discord.Interaction, user: discord.Member, reason: str = "No reason"):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)
    await user.ban(reason=reason)
    await i.response.send_message(f"🔨 Banned {user}")

@bot.tree.command()
async def kick(i: discord.Interaction, user: discord.Member, reason: str = "No reason"):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)
    await user.kick(reason=reason)
    await i.response.send_message(f"👢 Kicked {user}")

@bot.tree.command()
async def mute(i: discord.Interaction, user: discord.Member, minutes: int):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)
    await user.timeout(timedelta(minutes=minutes))
    await i.response.send_message(f"🔇 Muted {user}")

@bot.tree.command()
async def unmute(i: discord.Interaction, user: discord.Member):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)
    await user.timeout(None)
    await i.response.send_message(f"🔊 Unmuted {user}")

@bot.tree.command()
async def purge(i: discord.Interaction, amount: int):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)
    await i.channel.purge(limit=amount)
    await i.response.send_message("🧹 Messages deleted", ephemeral=True)

@bot.tree.command()
async def warn(i: discord.Interaction, user: discord.Member, reason: str):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)
    try:
        await user.send(f"⚠️ Warning in {i.guild.name}\nReason: {reason}")
    except:
        pass
    await i.response.send_message("⚠️ User warned")

@bot.tree.command()
async def addrole(i: discord.Interaction, user: discord.Member, role: discord.Role):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)
    await user.add_roles(role)
    await i.response.send_message("✅ Role added")

# =================================================
# ⭐ VOUCH (FULL WITH EMOJIS)
# =================================================
@bot.tree.command()
@app_commands.choices(stars=[
    app_commands.Choice(name="⭐ 1", value=1),
    app_commands.Choice(name="⭐ 2", value=2),
    app_commands.Choice(name="⭐ 3", value=3),
    app_commands.Choice(name="⭐ 4", value=4),
    app_commands.Choice(name="⭐ 5", value=5),
])
async def vouch(i: discord.Interaction, user: discord.Member, stars: app_commands.Choice[int], review: str):
    embed = discord.Embed(
        title="⭐ New Vouch",
        description=f"{i.user.mention} vouched for {user.mention}",
        color=discord.Color.gold()
    )
    embed.add_field(name="Rating", value="⭐"*stars.value, inline=False)
    embed.add_field(name="Review", value=review, inline=False)
    embed.add_field(name="Date", value=datetime.now().strftime("%d %b %Y"), inline=False)

    await i.response.send_message(embed=embed)
    msg = await i.original_response()

    for e in ("👍", "❤️", "⭐"):
        await msg.add_reaction(e)

# =================================================
# 🎁 GEN SYSTEM
# =================================================
@bot.tree.command()
async def gen_add(i: discord.Interaction, category: str, price: int, file: discord.Attachment):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)

    text = (await file.read()).decode()
    accs = [x for x in text.splitlines() if x.strip()]
    data = load(GEN_FILE, {})

    if category not in data:
        data[category] = {"price": price, "stock": []}

    data[category]["stock"].extend(accs)
    data[category]["price"] = price
    save(GEN_FILE, data)

    await i.response.send_message(f"✅ Added {len(accs)} accounts to {category}")

@bot.tree.command()
async def gen_give(i: discord.Interaction, category: str):
    data = load(GEN_FILE, {})
    if category not in data or not data[category]["stock"]:
        return await i.response.send_message("❌ Out of stock")

    acc = data[category]["stock"].pop(0)
    save(GEN_FILE, data)

    await i.user.send(f"🎁 Your {category} account:\n`{acc}`")
    await i.response.send_message("✅ Sent in DM", ephemeral=True)

@bot.tree.command()
async def gen_stock(i: discord.Interaction):
    data = load(GEN_FILE, {})
    msg = "**📦 Stock:**\n"
    for c, info in data.items():
        msg += f"\n• {c}: {len(info['stock'])} left — ₹{info['price']}"
    await i.response.send_message(msg)

# =================================================
# 💰 PAYMENTS
# =================================================
@bot.tree.command()
async def upi_add(i: discord.Interaction, upi_id: str, amount: int):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)
    save(UPI_FILE, {"upi": upi_id, "amount": amount})
    await i.response.send_message("✅ UPI saved")

@bot.tree.command()
async def upi_show(i: discord.Interaction):
    d = load(UPI_FILE, {})
    await i.response.send_message(f"💰 Pay ₹{d.get('amount')}\nUPI: `{d.get('upi')}`")

@bot.tree.command()
async def crypto_add(i: discord.Interaction, coin: str, address: str, amount: str):
    if not is_mod(i):
        return await i.response.send_message("❌ No permission", ephemeral=True)
    d = load(CRYPTO_FILE, {})
    d[coin.upper()] = {"address": address, "amount": amount}
    save(CRYPTO_FILE, d)
    await i.response.send_message("✅ Crypto added")

@bot.tree.command()
async def crypto_show(i: discord.Interaction, coin: str):
    d = load(CRYPTO_FILE, {})
    c = coin.upper()
    if c not in d:
        return await i.response.send_message("❌ Not found")
    await i.response.send_message(f"🪙 Pay {d[c]['amount']} {c}\n`{d[c]['address']}`")

# =================================================
# 📜 HELP
# =================================================
@bot.tree.command()
async def help(i: discord.Interaction):
    embed = discord.Embed(title="🤖 Help Menu", color=discord.Color.blurple())
    embed.add_field(name="Moderation", value="/ban /kick /mute /unmute /purge /warn /addrole", inline=False)
    embed.add_field(name="Vouch", value="/vouch", inline=False)
    embed.add_field(name="Generator", value="/gen_stock /gen_give", inline=False)
    embed.add_field(name="Payments", value="/upi_show /crypto_show", inline=False)
    await i.response.send_message(embed=embed, ephemeral=True)

# =================================================
# 🚀 START
# =================================================
keep_alive()   # safe keep-alive (host dependent)
bot.run(TOKEN)
