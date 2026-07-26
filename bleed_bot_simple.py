"""
bleed.bot Clone - SIMPLE VERSION
Just 1 file, 1 dependency (discord.py), copy-paste your token and run.
"""

import json
import os
import random
import asyncio
from datetime import datetime, timedelta

import discord
from discord.ext import commands

# ═══════════════════════════════════════════════════════════════
# CONFIG - Just edit these 3 lines and you're done!
# ═══════════════════════════════════════════════════════════════
TOKEN = "YOUR_BOT_TOKEN_HERE"           # <-- Paste your bot token here
OWNER_IDS = [123456789]                  # <-- Replace with your Discord user ID
PREFIX = ","                              # <-- Command prefix (default: ,)
# ═══════════════════════════════════════════════════════════════

DATA_FILE = "bleed_data.json"

# ── Load/Save JSON Data ──
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {
        "warnings": {},
        "afk": {},
        "levels": {},
        "snipes": {},
        "editsnipes": {},
        "autoresponders": {},
        "reaction_roles": {},
        "settings": {},
        "cases": [],
        "giveaways": [],
    }

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

data = load_data()

# ── Bot Setup ──
intents = discord.Intents.all()
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None, case_insensitive=True)

# ── Helper Functions ──
def embed(title=None, description=None, color=discord.Color.blurple()):
    e = discord.Embed(title=title, description=description, color=color, timestamp=datetime.utcnow())
    return e

def has_higher_role(member, target):
    if member.guild.owner_id == member.id:
        return True
    return member.top_role.position > target.top_role.position

def parse_duration(d):
    import re
    m = re.match(r"(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", d.lower().replace(" ", ""))
    if not m:
        try:
            return int(d)
        except:
            return None
    total = int(m.group(1) or 0) * 86400 + int(m.group(2) or 0) * 3600 + int(m.group(3) or 0) * 60 + int(m.group(4) or 0)
    return total if total > 0 else None

def fmt_dur(s):
    if s < 60: return f"{s}s"
    if s < 3600: return f"{s//60}m {s%60}s"
    if s < 86400: return f"{s//3600}h {(s%3600)//60}m"
    return f"{s//86400}d {(s%86400)//3600}h"

# ═══════════════════════════════════════════════════════════════
# EVENTS
# ═══════════════════════════════════════════════════════════════

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"✅ Logged in as {bot.user} | {bot.user.id}")
    print(f"📊 In {len(bot.guilds)} servers")
    print(f"🔗 Invite: https://discord.com/oauth2/authorize?client_id={bot.user.id}&permissions=8&scope=bot%20applications.commands")
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name=f"{len(bot.guilds)} servers | {PREFIX}help"))

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    gid = str(message.guild.id) if message.guild else "dm"

    # AFK removal
    key = f"{message.author.id}_{gid}"
    if key in data["afk"]:
        del data["afk"][key]
        save_data(data)
        await message.reply(embed=embed(description=f"Welcome back {message.author.mention}, I removed your AFK status.", color=discord.Color.green()), delete_after=10)

    # AFK mention check
    for mention in message.mentions:
        k = f"{mention.id}_{gid}"
        if k in data["afk"]:
            await message.reply(embed=embed(description=f"{mention.mention} is AFK: {data['afk'][k]}", color=discord.Color.orange()), delete_after=10)

    # Auto responder
    if gid in data["autoresponders"]:
        trigger = message.content.lower()
        if trigger in data["autoresponders"][gid]:
            await message.channel.send(data["autoresponders"][gid][trigger])

    # Leveling
    if message.guild and not message.content.startswith(PREFIX):
        if gid not in data["levels"]:
            data["levels"][gid] = {}
        uid = str(message.author.id)
        if uid not in data["levels"][gid]:
            data["levels"][gid][uid] = {"xp": 0, "level": 0}
        data["levels"][gid][uid]["xp"] += random.randint(5, 15)
        lvl = data["levels"][gid][uid]["level"]
        needed = 100 * (lvl + 1) ** 2
        if data["levels"][gid][uid]["xp"] >= needed:
            data["levels"][gid][uid]["level"] += 1
            await message.channel.send(f"🎉 {message.author.mention} reached level **{data['levels'][gid][uid]['level']}**!")
        save_data(data)

    await bot.process_commands(message)

@bot.event
async def on_message_delete(message):
    if message.author.bot or not message.guild:
        return
    data["snipes"][f"{message.guild.id}_{message.channel.id}"] = {
        "author": message.author.id,
        "content": message.content,
        "attachments": [a.url for a in message.attachments],
        "time": datetime.utcnow().timestamp(),
    }
    save_data(data)

@bot.event
async def on_message_edit(before, after):
    if before.author.bot or not before.guild or before.content == after.content:
        return
    data["editsnipes"][f"{before.guild.id}_{before.channel.id}"] = {
        "author": before.author.id,
        "content": f"**Before:** {before.content}\n**After:** {after.content}",
        "time": datetime.utcnow().timestamp(),
    }
    save_data(data)

@bot.event
async def on_reaction_add(reaction, user):
    if user.bot or not reaction.message.guild:
        return
    key = f"{reaction.message.guild.id}_{reaction.message.id}_{str(reaction.emoji)}"
    if key in data["reaction_roles"]:
        role = reaction.message.guild.get_role(data["reaction_roles"][key])
        if role:
            await user.add_roles(role)

@bot.event
async def on_reaction_remove(reaction, user):
    if user.bot or not reaction.message.guild:
        return
    key = f"{reaction.message.guild.id}_{reaction.message.id}_{str(reaction.emoji)}"
    if key in data["reaction_roles"]:
        role = reaction.message.guild.get_role(data["reaction_roles"][key])
        if role:
            await user.remove_roles(role)

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.MissingPermissions):
        return await ctx.send(embed=embed(description=f"❌ You need `{error.missing_permissions}` permission.", color=discord.Color.red()))
    if isinstance(error, commands.BotMissingPermissions):
        return await ctx.send(embed=embed(description=f"❌ I need `{error.missing_permissions}` permission.", color=discord.Color.red()))
    if isinstance(error, commands.MissingRequiredArgument):
        return await ctx.send(embed=embed(description=f"❌ Missing: `{error.param.name}`", color=discord.Color.red()))
    raise error

# ═══════════════════════════════════════════════════════════════
# MODERATION
# ═══════════════════════════════════════════════════════════════

@bot.hybrid_command(name="kick", description="Kick a member")
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="No reason"):
    if not has_higher_role(ctx.author, member):
        return await ctx.send("❌ Can't moderate this user.")
    await member.kick(reason=reason)
    await ctx.send(f"👍 Kicked {member.mention}")

@bot.hybrid_command(name="ban", description="Ban a member")
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="No reason"):
    if not has_higher_role(ctx.author, member):
        return await ctx.send("❌ Can't moderate this user.")
    await member.ban(reason=reason)
    await ctx.send(f"👍 Banned {member.mention}")

@bot.hybrid_command(name="unban", description="Unban a user by ID")
@commands.has_permissions(ban_members=True)
async def unban(ctx, user_id: int):
    user = await bot.fetch_user(user_id)
    await ctx.guild.unban(user)
    await ctx.send(f"✅ Unbanned {user.mention}")

@bot.hybrid_command(name="timeout", description="Timeout a member")
@commands.has_permissions(moderate_members=True)
async def timeout(ctx, member: discord.Member, duration: str, *, reason="No reason"):
    seconds = parse_duration(duration)
    if not seconds:
        return await ctx.send("Invalid duration. Use: `1d`, `2h30m`, `1h`")
    if not has_higher_role(ctx.author, member):
        return await ctx.send("❌ Can't moderate this user.")
    await member.timeout(discord.utils.utcnow() + timedelta(seconds=seconds), reason=reason)
    await ctx.send(f"⏰ Timed out {member.mention} for {fmt_dur(seconds)}")

@bot.hybrid_command(name="untimeout", description="Remove timeout")
@commands.has_permissions(moderate_members=True)
async def untimeout(ctx, member: discord.Member):
    await member.timeout(None)
    await ctx.send(f"✅ Removed timeout from {member.mention}")

@bot.hybrid_command(name="warn", description="Warn a member")
@commands.has_permissions(manage_messages=True)
async def warn(ctx, member: discord.Member, *, reason="No reason"):
    if not has_higher_role(ctx.author, member):
        return await ctx.send("❌ Can't moderate this user.")
    gid = str(ctx.guild.id)
    if gid not in data["warnings"]:
        data["warnings"][gid] = {}
    uid = str(member.id)
    if uid not in data["warnings"][gid]:
        data["warnings"][gid][uid] = []
    data["warnings"][gid][uid].append({"reason": reason, "mod": ctx.author.id, "time": datetime.utcnow().timestamp()})
    save_data(data)
    count = len(data["warnings"][gid][uid])
    await ctx.send(embed=embed(description=f"⚠️ {member.mention} warned.\n**Reason:** {reason}\n**Total:** {count}", color=discord.Color.yellow()))

@bot.hybrid_command(name="warnings", description="View member warnings")
@commands.has_permissions(manage_messages=True)
async def warnings(ctx, member: discord.Member):
    gid = str(ctx.guild.id)
    uid = str(member.id)
    warns = data["warnings"].get(gid, {}).get(uid, [])
    if not warns:
        return await ctx.send("No warnings.")
    e = embed(title=f"Warnings for {member}", color=discord.Color.orange())
    for i, w in enumerate(warns[-10:], 1):
        mod = await bot.fetch_user(w["mod"])
        e.add_field(name=f"#{i}", value=f"By: {mod}\nReason: {w['reason']}\n<t:{int(w['time'])}:R>", inline=False)
    await ctx.send(embed=e)

@bot.hybrid_command(name="clearwarns", description="Clear all warnings")
@commands.has_permissions(manage_messages=True)
async def clearwarns(ctx, member: discord.Member):
    gid = str(ctx.guild.id)
    uid = str(member.id)
    if gid in data["warnings"] and uid in data["warnings"][gid]:
        del data["warnings"][gid][uid]
        save_data(data)
    await ctx.send(f"✅ Cleared warnings for {member.mention}")

@bot.hybrid_command(name="clear", description="Clear messages")
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int, member: discord.Member = None):
    if member:
        deleted = await ctx.channel.purge(limit=amount, check=lambda m: m.author == member)
    else:
        deleted = await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"🗑️ Cleared {len(deleted)} messages.", delete_after=5)

@bot.hybrid_command(name="slowmode", description="Set slowmode")
@commands.has_permissions(manage_channels=True)
async def slowmode(ctx, seconds: int):
    await ctx.channel.edit(slowmode_delay=seconds)
    await ctx.send(f"⏱️ Slowmode: {seconds}s")

@bot.hybrid_command(name="lock", description="Lock channel")
@commands.has_permissions(manage_channels=True)
async def lock(ctx, channel: discord.TextChannel = None):
    ch = channel or ctx.channel
    await ch.set_permissions(ctx.guild.default_role, send_messages=False)
    await ctx.send(f"🔒 {ch.mention} locked")

@bot.hybrid_command(name="unlock", description="Unlock channel")
@commands.has_permissions(manage_channels=True)
async def unlock(ctx, channel: discord.TextChannel = None):
    ch = channel or ctx.channel
    await ch.set_permissions(ctx.guild.default_role, send_messages=True)
    await ctx.send(f"🔓 {ch.mention} unlocked")

@bot.hybrid_command(name="hide", description="Hide channel")
@commands.has_permissions(manage_channels=True)
async def hide(ctx, channel: discord.TextChannel = None):
    ch = channel or ctx.channel
    await ch.set_permissions(ctx.guild.default_role, view_channel=False)
    await ctx.send(f"👁️ {ch.mention} hidden")

@bot.hybrid_command(name="unhide", description="Unhide channel")
@commands.has_permissions(manage_channels=True)
async def unhide(ctx, channel: discord.TextChannel = None):
    ch = channel or ctx.channel
    await ch.set_permissions(ctx.guild.default_role, view_channel=True)
    await ctx.send(f"👁️ {ch.mention} unhidden")

@bot.hybrid_command(name="nuke", description="Clone & delete channel")
@commands.has_permissions(administrator=True)
async def nuke(ctx, channel: discord.TextChannel = None):
    ch = channel or ctx.channel
    new = await ch.clone()
    await ch.delete()
    await new.send("💥 Channel nuked!")

# ═══════════════════════════════════════════════════════════════
# UTILITY
# ═══════════════════════════════════════════════════════════════

@bot.hybrid_command(name="snipe", description="Last deleted message")
async def snipe(ctx):
    key = f"{ctx.guild.id}_{ctx.channel.id}"
    if key not in data["snipes"]:
        return await ctx.send("Nothing to snipe.")
    s = data["snipes"][key]
    user = await bot.fetch_user(s["author"])
    e = embed(title="🎯 Snipe", description=s["content"] or "*No content*")
    e.set_author(name=str(user), icon_url=user.display_avatar.url)
    e.set_footer(text=f"Deleted <t:{int(s['time'])}:R>")
    if s["attachments"]:
        e.set_image(url=s["attachments"][0])
    await ctx.send(embed=e)

@bot.hybrid_command(name="editsnipe", description="Last edited message")
async def editsnipe(ctx):
    key = f"{ctx.guild.id}_{ctx.channel.id}"
    if key not in data["editsnipes"]:
        return await ctx.send("Nothing to editsnipe.")
    s = data["editsnipes"][key]
    user = await bot.fetch_user(s["author"])
    e = embed(title="✏️ Edit Snipe", description=s["content"])
    e.set_author(name=str(user), icon_url=user.display_avatar.url)
    await ctx.send(embed=e)

@bot.hybrid_command(name="afk", description="Set AFK status")
async def afk(ctx, *, message="AFK"):
    key = f"{ctx.author.id}_{ctx.guild.id}"
    data["afk"][key] = message
    save_data(data)
    await ctx.send(f"💤 {ctx.author.mention} is AFK: {message}")

@bot.hybrid_command(name="ping", description="Bot latency")
async def ping(ctx):
    await ctx.send(f"🏓 Pong! `{round(bot.latency * 1000)}ms`")

@bot.hybrid_command(name="avatar", description="User avatar")
async def avatar(ctx, user: discord.User = None):
    user = user or ctx.author
    e = embed(title=f"{user.name}'s Avatar")
    e.set_image(url=user.display_avatar.url)
    await ctx.send(embed=e)

@bot.hybrid_command(name="banner", description="User banner")
async def banner(ctx, user: discord.User = None):
    user = user or ctx.author
    fetched = await bot.fetch_user(user.id)
    if fetched.banner:
        e = embed(title=f"{user.name}'s Banner")
        e.set_image(url=fetched.banner.url)
        await ctx.send(embed=e)
    else:
        await ctx.send("No banner set.")

@bot.hybrid_command(name="serverinfo", description="Server info")
async def serverinfo(ctx):
    g = ctx.guild
    e = embed(title=g.name, description=g.description)
    e.add_field(name="Owner", value=g.owner.mention if g.owner else "Unknown", inline=True)
    e.add_field(name="Members", value=g.member_count, inline=True)
    e.add_field(name="Channels", value=len(g.channels), inline=True)
    e.add_field(name="Roles", value=len(g.roles), inline=True)
    e.add_field(name="Created", value=f"<t:{int(g.created_at.timestamp())}:R>", inline=True)
    e.add_field(name="Boosts", value=g.premium_subscription_count, inline=True)
    if g.icon: e.set_thumbnail(url=g.icon.url)
    await ctx.send(embed=e)

@bot.hybrid_command(name="userinfo", description="User info")
async def userinfo(ctx, user: discord.Member = None):
    user = user or ctx.author
    e = embed(title=str(user), description=user.mention)
    e.add_field(name="ID", value=user.id, inline=True)
    e.add_field(name="Joined", value=f"<t:{int(user.joined_at.timestamp())}:R>" if user.joined_at else "N/A", inline=True)
    e.add_field(name="Created", value=f"<t:{int(user.created_at.timestamp())}:R>", inline=True)
    roles = ", ".join([r.mention for r in user.roles[:5] if r != ctx.guild.default_role]) or "None"
    e.add_field(name="Roles", value=roles, inline=False)
    e.set_thumbnail(url=user.display_avatar.url)
    await ctx.send(embed=e)

@bot.hybrid_command(name="poll", description="Create a poll")
async def poll(ctx, question: str, *options: str):
    if len(options) > 10:
        return await ctx.send("Max 10 options.")
    if not options:
        options = ("👍", "👎")
    e = embed(title="📊 Poll", description=question)
    for i, opt in enumerate(options, 1):
        e.add_field(name=f"Option {i}", value=opt, inline=False)
    msg = await ctx.send(embed=e)
    emojis = ("1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟")
    for i in range(len(options)):
        await msg.add_reaction(emojis[i])

@bot.hybrid_command(name="remind", description="Set a reminder")
async def remind(ctx, duration: str, *, text: str):
    seconds = parse_duration(duration)
    if not seconds:
        return await ctx.send("Invalid duration. Use: `1h`, `30m`, `1d`")
    await ctx.send(f"⏰ Reminder set for {fmt_dur(seconds)}")
    await asyncio.sleep(seconds)
    await ctx.send(f"⏰ {ctx.author.mention} Reminder: {text}")

# ═══════════════════════════════════════════════════════════════
# FUN
# ═══════════════════════════════════════════════════════════════

@bot.hybrid_command(name="8ball", description="Magic 8ball")
async def eightball(ctx, *, question: str):
    responses = ["Yes.", "No.", "Maybe.", "Definitely.", "Ask again later.", "Absolutely not.", "Sure!", "I doubt it."]
    await ctx.send(embed=embed(title="🎱 8Ball", description=f"**Q:** {question}\n**A:** {random.choice(responses)}"))

@bot.hybrid_command(name="coinflip", description="Flip a coin")
async def coinflip(ctx):
    await ctx.send(f"🪙 {random.choice(['Heads', 'Tails'])}!")

@bot.hybrid_command(name="roll", description="Roll dice")
async def roll(ctx, sides: int = 6):
    await ctx.send(f"🎲 Rolled **{random.randint(1, sides)}** (d{sides})")

@bot.hybrid_command(name="choose", description="Choose randomly")
async def choose(ctx, *options: str):
    if len(options) < 2:
        return await ctx.send("Need 2+ options.")
    await ctx.send(f"🤔 I choose: **{random.choice(options)}**")

@bot.hybrid_command(name="rate", description="Rate something")
async def rate(ctx, *, thing: str):
    await ctx.send(f"📊 I'd rate **{thing}** a **{random.randint(0, 10)}/10**")

@bot.hybrid_command(name="ship", description="Ship two users")
async def ship(ctx, user1: discord.Member, user2: discord.Member):
    pct = random.randint(0, 100)
    bar = "❤️" * (pct // 10) + "🖤" * (10 - pct // 10)
    await ctx.send(f"💘 {user1.mention} x {user2.mention}\n{bar} **{pct}%**")

@bot.hybrid_command(name="say", description="Bot says something")
@commands.has_permissions(manage_messages=True)
async def say(ctx, *, text: str):
    await ctx.message.delete()
    await ctx.send(text)

# ═══════════════════════════════════════════════════════════════
# LEVELS
# ═══════════════════════════════════════════════════════════════

@bot.hybrid_command(name="rank", description="View your rank")
async def rank(ctx, user: discord.Member = None):
    user = user or ctx.author
    gid = str(ctx.guild.id)
    uid = str(user.id)
    if gid not in data["levels"] or uid not in data["levels"][gid]:
        return await ctx.send("No XP yet.")
    lvl_data = data["levels"][gid][uid]
    xp, level = lvl_data["xp"], lvl_data["level"]
    needed = 100 * (level + 1) ** 2
    e = embed(title=f"📊 {user.name}'s Rank")
    e.add_field(name="Level", value=level, inline=True)
    e.add_field(name="XP", value=f"{xp}/{needed}", inline=True)
    e.set_thumbnail(url=user.display_avatar.url)
    await ctx.send(embed=e)

@bot.hybrid_command(name="leaderboard", description="XP leaderboard")
async def leaderboard(ctx):
    gid = str(ctx.guild.id)
    if gid not in data["levels"]:
        return await ctx.send("No rankings yet.")
    sorted_users = sorted(data["levels"][gid].items(), key=lambda x: x[1]["xp"], reverse=True)[:10]
    e = embed(title="🏆 Leaderboard", color=discord.Color.gold())
    for i, (uid, d) in enumerate(sorted_users, 1):
        member = ctx.guild.get_member(int(uid))
        name = member.name if member else "Unknown"
        e.add_field(name=f"{i}. {name}", value=f"Level {d['level']} | {d['xp']} XP", inline=False)
    await ctx.send(embed=e)

# ═══════════════════════════════════════════════════════════════
# GIVEAWAYS
# ═══════════════════════════════════════════════════════════════

@bot.hybrid_command(name="giveaway", description="Start a giveaway")
@commands.has_permissions(manage_messages=True)
async def giveaway(ctx, duration: str, winners: int, *, prize: str):
    seconds = parse_duration(duration)
    if not seconds:
        return await ctx.send("Invalid duration.")
    end = datetime.utcnow() + timedelta(seconds=seconds)
    e = embed(title="🎉 Giveaway", description=f"**Prize:** {prize}\n**Winners:** {winners}\n**Ends:** <t:{int(end.timestamp())}:R>", color=discord.Color.green())
    e.set_footer(text=f"Hosted by {ctx.author}")
    msg = await ctx.send(embed=e)
    await msg.add_reaction("🎉")
    data["giveaways"].append({"msg_id": msg.id, "channel_id": ctx.channel.id, "prize": prize, "winners": winners, "end": end.timestamp()})
    save_data(data)
    await asyncio.sleep(seconds)
    try:
        msg = await ctx.channel.fetch_message(msg.id)
        reaction = discord.utils.get(msg.reactions, emoji="🎉")
        if reaction:
            users = [u async for u in reaction.users() if not u.bot]
            if users:
                w = random.sample(users, min(winners, len(users)))
                mentions = ", ".join([x.mention for x in w])
                await ctx.send(f"🎉 Congratulations {mentions}! You won **{prize}**!")
            else:
                await ctx.send("No participants.")
    except:
        pass

@bot.hybrid_command(name="gend", description="End giveaway early")
@commands.has_permissions(manage_messages=True)
async def gend(ctx, msg_id: int):
    await ctx.send("Use the giveaway message ID. (Auto-ends when time is up)")

@bot.hybrid_command(name="greroll", description="Reroll giveaway")
@commands.has_permissions(manage_messages=True)
async def greroll(ctx, msg_id: int):
    try:
        msg = await ctx.channel.fetch_message(msg_id)
        reaction = discord.utils.get(msg.reactions, emoji="🎉")
        if reaction:
            users = [u async for u in reaction.users() if not u.bot]
            if users:
                winner = random.choice(users)
                await ctx.send(f"🎉 New winner: {winner.mention}!")
    except:
        await ctx.send("Message not found.")

# ═══════════════════════════════════════════════════════════════
# CONFIG / ROLES
# ═══════════════════════════════════════════════════════════════

@bot.hybrid_command(name="reactionrole", description="Add reaction role")
@commands.has_permissions(administrator=True)
async def reactionrole(ctx, action: str, message: discord.Message, emoji: str, role: discord.Role = None):
    key = f"{ctx.guild.id}_{message.id}_{emoji}"
    if action.lower() == "add":
        await message.add_reaction(emoji)
        data["reaction_roles"][key] = role.id
        save_data(data)
        await ctx.send(f"✅ {emoji} -> {role.mention}")
    elif action.lower() == "remove":
        if key in data["reaction_roles"]:
            del data["reaction_roles"][key]
            save_data(data)
        await ctx.send("✅ Removed.")

@bot.hybrid_command(name="autoresponder", description="Auto responder")
@commands.has_permissions(administrator=True)
async def autoresponder(ctx, action: str, trigger: str = None, *, response: str = None):
    gid = str(ctx.guild.id)
    if gid not in data["autoresponders"]:
        data["autoresponders"][gid] = {}
    if action.lower() == "add":
        data["autoresponders"][gid][trigger.lower()] = response
        save_data(data)
        await ctx.send(f"✅ Added: `{trigger}` -> `{response}`")
    elif action.lower() == "remove":
        if trigger.lower() in data["autoresponders"][gid]:
            del data["autoresponders"][gid][trigger.lower()]
            save_data(data)
        await ctx.send(f"✅ Removed `{trigger}`")
    elif action.lower() == "list":
        triggers = data["autoresponders"].get(gid, {})
        if not triggers:
            return await ctx.send("None set.")
        e = embed(title="Auto Responders")
        for t, r in triggers.items():
            e.add_field(name=t, value=r[:100], inline=False)
        await ctx.send(embed=e)

@bot.hybrid_command(name="welcome", description="Set welcome channel")
@commands.has_permissions(administrator=True)
async def welcome(ctx, channel: discord.TextChannel, *, message: str = None):
    gid = str(ctx.guild.id)
    if gid not in data["settings"]:
        data["settings"][gid] = {}
    data["settings"][gid]["welcome_channel"] = channel.id
    if message:
        data["settings"][gid]["welcome_msg"] = message
    save_data(data)
    await ctx.send(f"✅ Welcome channel: {channel.mention}")

@bot.hybrid_command(name="goodbye", description="Set goodbye channel")
@commands.has_permissions(administrator=True)
async def goodbye(ctx, channel: discord.TextChannel, *, message: str = None):
    gid = str(ctx.guild.id)
    if gid not in data["settings"]:
        data["settings"][gid] = {}
    data["settings"][gid]["goodbye_channel"] = channel.id
    if message:
        data["settings"][gid]["goodbye_msg"] = message
    save_data(data)
    await ctx.send(f"✅ Goodbye channel: {channel.mention}")

@bot.event
async def on_member_join(member):
    gid = str(member.guild.id)
    if gid in data["settings"]:
        ch_id = data["settings"][gid].get("welcome_channel")
        if ch_id:
            ch = member.guild.get_channel(ch_id)
            if ch:
                msg = data["settings"][gid].get("welcome_msg", f"Welcome {member.mention}!")
                msg = msg.replace("{user.mention}", member.mention).replace("{user.name}", member.name).replace("{guild.name}", member.guild.name).replace("{guild.count}", str(member.guild.member_count))
                await ch.send(msg)

@bot.event
async def on_member_remove(member):
    gid = str(member.guild.id)
    if gid in data["settings"]:
        ch_id = data["settings"][gid].get("goodbye_channel")
        if ch_id:
            ch = member.guild.get_channel(ch_id)
            if ch:
                msg = data["settings"][gid].get("goodbye_msg", f"Goodbye {member.name}!")
                msg = msg.replace("{user.name}", member.name).replace("{guild.name}", member.guild.name)
                await ch.send(msg)

# ═══════════════════════════════════════════════════════════════
# HELP
# ═══════════════════════════════════════════════════════════════

@bot.hybrid_command(name="help", description="Show help")
async def help_cmd(ctx, category: str = None):
    if not category:
        e = embed(title="📖 bleed.bot Help", description=f"Prefix: `{PREFIX}` | `/{ctx.command.name}` for slash")
        e.add_field(name="🔨 Moderation", value="`kick`, `ban`, `unban`, `timeout`, `untimeout`, `warn`, `warnings`, `clearwarns`, `clear`, `slowmode`, `lock`, `unlock`, `hide`, `unhide`, `nuke`", inline=False)
        e.add_field(name="⚙️ Utility", value="`snipe`, `editsnipe`, `afk`, `ping`, `avatar`, `banner`, `serverinfo`, `userinfo`, `poll`, `remind`", inline=False)
        e.add_field(name="🎭 Fun", value="`8ball`, `coinflip`, `roll`, `choose`, `rate`, `ship`, `say`", inline=False)
        e.add_field(name="📊 Levels", value="`rank`, `leaderboard`", inline=False)
        e.add_field(name="🎉 Giveaways", value="`giveaway`, `greroll`", inline=False)
        e.add_field(name="🛠️ Config", value="`reactionrole`, `autoresponder`, `welcome`, `goodbye`", inline=False)
        await ctx.send(embed=e)
    else:
        cats = {
            "moderation": "`kick <user> [reason]` - Kick\n`ban <user> [reason]` - Ban\n`unban <user_id>` - Unban\n`timeout <user> <duration> [reason]` - Timeout\n`untimeout <user>` - Remove timeout\n`warn <user> [reason]` - Warn\n`warnings <user>` - View warnings\n`clearwarns <user>` - Clear warnings\n`clear <amount> [user]` - Clear messages\n`slowmode <seconds>` - Set slowmode\n`lock/unlock/hide/unhide [channel]` - Channel perms\n`nuke [channel]` - Clone & delete",
            "utility": "`snipe` - Last deleted msg\n`editsnipe` - Last edited msg\n`afk [message]` - Set AFK\n`ping` - Latency\n`avatar [user]` - Avatar\n`banner [user]` - Banner\n`serverinfo` - Server info\n`userinfo [user]` - User info\n`poll <question> <options...>` - Create poll\n`remind <duration> <text>` - Reminder",
            "fun": "`8ball <question>` - Magic 8ball\n`coinflip` - Flip coin\n`roll [sides]` - Roll dice\n`choose <opt1> <opt2>...` - Random choice\n`rate <thing>` - Rate 0-10\n`ship <user1> <user2>` - Ship users\n`say <text>` - Bot says text",
            "levels": "`rank [user]` - View rank\n`leaderboard` - Top 10",
            "giveaways": "`giveaway <duration> <winners> <prize>` - Start\n`greroll <msg_id>` - Reroll",
            "config": "`reactionrole add/remove <msg> <emoji> <role>` - Reaction roles\n`autoresponder add/remove/list <trigger> [response]` - Auto replies\n`welcome <channel> [message]` - Welcome msg\n`goodbye <channel> [message]` - Goodbye msg",
        }
        cat = category.lower()
        if cat in cats:
            await ctx.send(embed=embed(title=f"📖 {cat.title()}", description=cats[cat]))
        else:
            await ctx.send(f"Category not found. Try: {', '.join(cats.keys())}")

# ═══════════════════════════════════════════════════════════════
# RUN
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ ERROR: You need to paste your bot token at the top of this file!")
        print("   Find it at: https://discord.com/developers/applications")
    else:
        bot.run(TOKEN)
