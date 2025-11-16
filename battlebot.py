import discord
from discord import app_commands
from discord.ext import commands
import random

# -------------------------
# Helper functions
# -------------------------
def format_k(value: int):
    """Format manpower in 00.0k style"""
    if value < 1000:
        return str(value)
    return f"{value//1000}.{(value%1000)//100}k"

def outcome_text(roll: int):
    """Return outcome text, multiplier, and color based on roll"""
    if roll == 1:
        return "Eviscerating Loss", 1.0, discord.Color.red()
    elif 2 <= roll <= 5:
        return "Major Loss", 0.75, discord.Color.dark_red()
    elif 6 <= roll <= 10:
        return "Loss", 0.5, discord.Color.orange()
    elif 11 <= roll <= 15:
        return "Victory", 0.25, discord.Color.green()
    elif 16 <= roll <= 19:
        return "Major Victory", 0.15, discord.Color.dark_green()
    elif roll == 20:
        return "Decisive Victory", 0.1, discord.Color.gold()
    return "Unknown", 0.5, discord.Color.light_grey()

# -------------------------
# Bot setup
# -------------------------
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# -------------------------
# Cooldown helper for slash commands
# -------------------------
def cooldown_check(rate: int, per: int):
    return app_commands.checks.cooldown(rate, per, key=lambda i: i.user.id)

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"🔁 Synced {len(synced)} commands")
    except Exception as e:
        print(f"Error syncing commands: {e}")

# -------------------------
# Friendly cooldown messages
# -------------------------
from discord.app_commands import CommandOnCooldown

@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error):
    if isinstance(error, CommandOnCooldown):
        retry_after = round(error.retry_after, 2)
        await interaction.response.send_message(
            f"⏱ You are on cooldown. Try again in {retry_after} seconds.",
            ephemeral=True
        )
    else:
        raise error

# -------------------------
# /roll command (1 sec cooldown)
# -------------------------
@bot.tree.command(name="roll", description="Quick roll: see your roll number, outcome, and color.")
@cooldown_check(1, 1)
@app_commands.describe(your_name="Name of your army or country")
async def roll(interaction: discord.Interaction, your_name: str):
    your_roll = random.randint(1, 20)
    your_text, _, your_color = outcome_text(your_roll)

    embed = discord.Embed(
        title=f"{your_name} Roll 🎲",
        description=f"**Roll:** {your_roll}\n{your_text}",
        color=your_color
    )
    embed.set_footer(text="Quick Roll")
    await interaction.response.send_message(embed=embed)

# -------------------------
# /dualroll command (4 sec cooldown)
# -------------------------
@bot.tree.command(name="dualroll", description="Roll d20 for both armies, see who wins and by how much.")
@cooldown_check(1, 4)
@app_commands.describe(your_name="Your army", enemy_name="Enemy army")
async def dualroll(interaction: discord.Interaction, your_name: str, enemy_name: str):
    your_roll = random.randint(1, 20)
    enemy_roll = random.randint(1, 20)

    your_text, _, your_color = outcome_text(your_roll)
    enemy_text, _, enemy_color = outcome_text(enemy_roll)

    roll_diff = abs(your_roll - enemy_roll)
    if your_roll > enemy_roll:
        title = f"You won! ({your_text}) by {roll_diff} points"
        color = your_color
    elif enemy_roll > your_roll:
        title = f"You lost. ({enemy_text}) by {roll_diff} points"
        color = enemy_color
    else:
        title = "Stalemate"
        color = discord.Color.light_grey()

    embed = discord.Embed(title=title, color=color)
    embed.add_field(name="🎲 Rolls",
                    value=f"{your_name} rolled {your_roll} ({your_text})\n{enemy_name} rolled {enemy_roll} ({enemy_text})",
                    inline=False)
    embed.set_footer(text=f"Roll Difference: {roll_diff}")
    await interaction.response.send_message(embed=embed)

# -------------------------
# /manpowerroll command (4 sec cooldown)
# -------------------------
@bot.tree.command(name="manpowerroll", description="Rolls a d20 for your army and the enemy, calculates manpower loss.")
@cooldown_check(1, 4)
@app_commands.describe(
    your_name="Name of your army or country",
    your_mp="Manpower of your army",
    enemy_name="Name of the enemy army or country",
    enemy_mp="Manpower of the enemy army"
)
async def manpowerroll(interaction: discord.Interaction, your_name: str, your_mp: int, enemy_name: str, enemy_mp: int):
    your_roll = random.randint(1, 20)
    enemy_roll = random.randint(1, 20)

    your_text, _, your_color = outcome_text(your_roll)
    enemy_text, _, enemy_color = outcome_text(enemy_roll)

    if your_roll > enemy_roll:
        winner_name, winner_mp, winner_roll, winner_text = your_name, your_mp, your_roll, your_text
        loser_name, loser_mp, loser_roll, loser_text = enemy_name, enemy_mp, enemy_roll, enemy_text
        winner_loss = max(int(winner_mp * 0.05), 1)
        loser_loss = max(int(loser_mp * 0.15), 1)
    elif enemy_roll > your_roll:
        winner_name, winner_mp, winner_roll, winner_text = enemy_name, enemy_mp, enemy_roll, enemy_text
        loser_name, loser_mp, loser_roll, loser_text = your_name, your_mp, your_roll, your_text
        winner_loss = max(int(winner_mp * 0.05), 1)
        loser_loss = max(int(loser_mp * 0.15), 1)
    else:
        winner_loss = max(int(your_mp * 0.05), 1)
        loser_loss = max(int(enemy_mp * 0.05), 1)

    winner_remaining = max(winner_mp - winner_loss, 0)
    loser_remaining = max(loser_mp - loser_loss, 0)

    title = f"You won! ({winner_text})" if winner_name == your_name else f"You lost. ({loser_text})"
    color = your_color if winner_name == your_name else enemy_color

    embed = discord.Embed(title=title, color=color)
    embed.add_field(name="🎲 Rolls",
                    value=f"{your_name} rolled {your_roll} ({your_text})\n{enemy_name} rolled {enemy_roll} ({enemy_text})",
                    inline=False)
    embed.add_field(name="Winner",
                    value=f"{winner_name}: Lost {format_k(winner_loss)}, Remaining {format_k(winner_remaining)}",
                    inline=False)
    embed.add_field(name="Loser",
                    value=f"{loser_name}: Lost {format_k(loser_loss)}, Remaining {format_k(loser_remaining)}",
                    inline=False)
    embed.set_footer(text=f"Final Rolls — {your_name}: {your_roll} | {enemy_name}: {enemy_roll}")
    await interaction.response.send_message(embed=embed)

# -------------------------
# /calculate command (4 sec cooldown)
# -------------------------
@bot.tree.command(name="calculate", description="Calculate battle outcome using manually entered rolls.")
@cooldown_check(1, 4)
@app_commands.describe(
    your_name="Name of your army or country",
    your_mp="Manpower of your army",
    your_roll="d20 roll of your army (1-20)",
    enemy_name="Name of the enemy army or country",
    enemy_mp="Manpower of the enemy army",
    enemy_roll="d20 roll of the enemy army (1-20)"
)
async def calculate(interaction: discord.Interaction,
                    your_name: str, your_mp: int, your_roll: int,
                    enemy_name: str, enemy_mp: int, enemy_roll: int):

    if not (1 <= your_roll <= 20) or not (1 <= enemy_roll <= 20):
        await interaction.response.send_message("Error: Rolls must be between 1 and 20.")
        return

    your_text, _, your_color = outcome_text(your_roll)
    enemy_text, _, enemy_color = outcome_text(enemy_roll)

    if your_roll > enemy_roll:
        winner_name, winner_mp, winner_roll, winner_text = your_name, your_mp, your_roll, your_text
        loser_name, loser_mp, loser_roll, loser_text = enemy_name, enemy_mp, enemy_roll, enemy_text
        winner_loss = max(int(winner_mp * 0.05), 1)
        loser_loss = max(int(loser_mp * 0.15), 1)
    elif enemy_roll > your_roll:
        winner_name, winner_mp, winner_roll, winner_text = enemy_name, enemy_mp, enemy_roll, enemy_text
        loser_name, loser_mp, loser_roll, loser_text = your_name, your_mp, your_roll, your_text
        winner_loss = max(int(winner_mp * 0.05), 1)
        loser_loss = max(int(loser_mp * 0.15), 1)
    else:
        winner_loss = max(int(your_mp * 0.05), 1)
        loser_loss = max(int(enemy_mp * 0.05), 1)

    winner_remaining = max(winner_mp - winner_loss, 0)
    loser_remaining = max(loser_mp - loser_loss, 0)

    title = f"You won! ({winner_text})" if winner_name == your_name else f"You lost. ({loser_text})"
    color = your_color if winner_name == your_name else enemy_color

    embed = discord.Embed(title=title, color=color)
    embed.add_field(name="🎲 Rolls",
                    value=f"{your_name} rolled {your_roll} ({your_text})\n{enemy_name} rolled {enemy_roll} ({enemy_text})",
                    inline=False)
    embed.add_field(name="Winner",
                    value=f"{winner_name}: Lost {format_k(winner_loss)}, Remaining {format_k(winner_remaining)}",
                    inline=False)
    embed.add_field(name="Loser",
                    value=f"{loser_name}: Lost {format_k(loser_loss)}, Remaining {format_k(loser_remaining)}",
                    inline=False)
    embed.set_footer(text=f"Final Rolls — {your_name}: {your_roll} | {enemy_name}: {enemy_roll}")
    await interaction.response.send_message(embed=embed)

# -------------------------
# /armyroll command (4 sec cooldown)
# -------------------------
@bot.tree.command(name="armyroll", description="Roll to create your army. Determines starting strength.")
@cooldown_check(1, 4)
@app_commands.describe(your_name="Name of your army or country")
async def armyroll(interaction: discord.Interaction, your_name: str):
    roll = random.randint(1, 20)

    if 1 <= roll <= 5:
        tally = 0
        manpower = 0
        result_text = "Army failed to be created"
        color = discord.Color.red()
    elif 6 <= roll <= 8:
        tally = 1
        manpower = 1000
        result_text = "Army created with 1 tally"
        color = discord.Color.orange()
    elif 9 <= roll <= 12:
        tally = 2
        manpower = 3000
        result_text = "Army created with 2 tallies"
        color = discord.Color.gold()
    elif 13 <= roll <= 16:
        tally = 3
        manpower = 5000
        result_text = "Army created with 3 tallies"
        color = discord.Color.green()
    elif 17 <= roll <= 19:
        tally = 4
        manpower = 10000
        result_text = "Army created with 4 tallies"
        color = discord.Color.dark_green()
    elif roll == 20:
        tally = 5
        manpower = 15000
        result_text = "Army created at full power!"
        color = discord.Color.gold()
    else:
        tally = 0
        manpower = 0
        result_text = "Unknown outcome"
        color = discord.Color.light_grey()

    embed = discord.Embed(
        title=f"{your_name} Army Creation 🎲",
        description=f"**Roll:** {roll}\n{result_text}\n**Manpower:** {manpower:,} ({tally} tally{'/tallies' if tally != 1 else ''})",
        color=color
    )
    embed.set_footer(text="Army roll determines starting strength")
    await interaction.response.send_message(embed=embed)

# -------------------------
# /movementroll command (5 sec cooldown)
# -------------------------
@bot.tree.command(name="movementroll", description="Roll for army movement and see if it succeeds.")
@cooldown_check(1, 5)
@app_commands.describe(
    your_name="Name of your army or country",
    destination="Where your army is headed"
)
async def movementroll(interaction: discord.Interaction, your_name: str, destination: str):
    roll = random.randint(1, 20)

    # Determine outcome
    if roll == 1:
        result_text = "Full Retreat"
        pixels = -50
        color = discord.Color.red()
    elif 2 <= roll <= 5:
        result_text = "Failed Movement"
        pixels = 0
        color = discord.Color.dark_red()
    elif 6 <= roll <= 10:
        result_text = "Failed Movement"
        pixels = 0
        color = discord.Color.orange()
    elif 11 <= roll <= 15:
        result_text = "Successful Movement"
        pixels = 50
        color = discord.Color.green()
    elif 16 <= roll <= 19:
        result_text = "Blitz"
        pixels = 100
        color = discord.Color.dark_green()
    elif roll == 20:
        result_text = "Breakthrough"
        pixels = 150
        color = discord.Color.gold()
    else:
        result_text = "Unknown"
        pixels = 0
        color = discord.Color.light_grey()

    embed = discord.Embed(
        title=f"{your_name} Movement Roll 🎲",
        description=f"**Destination:** {destination}\n**Roll:** {roll}\n**Result:** {result_text}\n**Pixels gained:** {pixels}",
        color=color
    )
    embed.set_footer(text="Movement roll determines progress toward your destination")
    await interaction.response.send_message(embed=embed)
import os
bot.run(os.environ["MTQzNzYwNjY0MTIzMDAyMDcwMA.G1O3Jd.EPd_Sr_2GgquMQtPkIkF47qgnjiknzJU2AnAq4"])