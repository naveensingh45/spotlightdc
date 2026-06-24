from enum import member

import discord
from dotenv import load_dotenv
load_dotenv()
from discord import app_commands, ui
import os
#personal variables
BOT_TOKEN = os.environ["BOT_TOKEN"]
ORGANISER_IDS = [
    int(id.strip()) 
    for id in os.environ["ORGANISER_IDS"].split(",")
]
# store active sessions
active_spotlights = {}

#form
class SpotlightModal(ui.Modal, title="⭐ Weekly Spotlight"):

    q1 = ui.TextInput(
        label="Your Question 1",
        placeholder="Placeholder",
        style=discord.TextStyle.paragraph,
        required=True,
        max_length=500,
    )
    q2 = ui.TextInput(
        label="Your Question 2",
        placeholder="Placeholder",
        style=discord.TextStyle.paragraph,
        required=True,
        max_length=500,
    )
    q3 = ui.TextInput(
        label="Your Question 3",
        placeholder="Placeholder",
        style=discord.TextStyle.paragraph,
        required=True,
        max_length=500,
    )
    q4 = ui.TextInput(
        label="Add more if you want",
        placeholder="Star My Repo",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=500,
    )

    def __init__(self, organiser: discord.User, destination: str, channel: discord.TextChannel):
        super().__init__()
        self.organiser = organiser
        self.destination = destination   # "dm" or "channel"
        self.channel = channel

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.user.id not in active_spotlights:
            await interaction.response.send_message(
            "❌ This spotlight session was cancelled.",
            ephemeral=True
        )
            return
    
        await interaction.response.send_message(
            "We have received your submission. Thank you for your time and continued support.",
            ephemeral=False
         )
        active_spotlights.pop(interaction.user.id, None)
        
        try:
            async for message in interaction.user.dm_channel.history(limit=10):
                if message.author == client.user and message.components:
                    await message.edit(view=None)
                    break
        except:
            pass

        member = interaction.user

        summary = (
            f"📋 **Weekly Spotlight Submission For {member.display_name}** (`{member.name}`)\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"Q1\n{self.q1.value}\n"
            f"Q2\n{self.q2.value}\n"
            f"Q3\n{self.q3.value}\n"
            f"Q4\n{self.q4.value or '*No message provided.*'}\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        )

        if self.destination == "dm":
            try:
                organiser_dm = await self.organiser.create_dm()
                chunks = [summary[i:i+1900] for i in range(0, len(summary), 1900)]
                for chunk in chunks:
                    await organiser_dm.send(chunk)
            except discord.Forbidden:
                await self.channel.send(
                    f"{self.organiser.mention} ⚠️ I couldn't DM you the spotlight results — "
                    "please enable DMs from server members.",
                    delete_after=30
                )
        else:
            chunks = [summary[i:i+1900] for i in range(0, len(summary), 1900)]
            for chunk in chunks:
                await self.channel.send(chunk)

#spotlight button
class SpotlightButton(ui.View):
    def __init__(self, organiser: discord.User, destination: str, channel: discord.TextChannel):
        super().__init__(timeout=86400)  # button active for 24 hours
        self.organiser = organiser
        self.destination = destination
        self.channel = channel

    @ui.button(label="✏️ Fill in my Spotlight!", style=discord.ButtonStyle.primary)
    async def open_form(self, interaction: discord.Interaction, button: ui.Button):

        if interaction.user.id not in active_spotlights:
            await interaction.response.send_message(
                "❌ This spotlight session has been cancelled or expired.",
                ephemeral=True
            )
            return
    
        try:
            modal = SpotlightModal(
                organiser=self.organiser,
                destination=self.destination,
                channel=self.channel,
            )
            await interaction.response.send_modal(modal)
        
        except Exception as e:
            await interaction.response.send_message(
                f"❌ Something went wrong: {e}", ephemeral=True
            )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

#Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

class SpotlightBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()
        print("Slash commands synced.")

client = SpotlightBot()

#spotlight command
@client.tree.command(name="spotlight", description="Start the weekly spotlight for a member")
@app_commands.describe(
    member="The member to spotlight this week",
    send_to="Where to send the collected answers"
)
@app_commands.choices(send_to=[
    app_commands.Choice(name="DM to me (organiser)", value="dm"),
    app_commands.Choice(name="Post in this channel", value="channel"),
])
async def spotlight(
    interaction: discord.Interaction,
    member: discord.Member,
    send_to: app_commands.Choice[str]
):
    # Permission check
    if interaction.user.id not in ORGANISER_IDS:
        await interaction.response.send_message(
            "❌ Only organisers can use this command.", ephemeral=True
        )
        return

    organiser = interaction.user
    destination = send_to.value
    channel = interaction.channel

    await interaction.response.send_message(
        f"✅ Sending spotlight form to **{member.display_name}**!",
        ephemeral=False
    )

    # dm the member
    # dm the member
    dm_sent = False
    try:
        dm = await member.create_dm()
        view = SpotlightButton(organiser=organiser, destination=destination, channel=channel)
        
        embed = discord.Embed(
            title="⭐Community Spotlight!",
            description=(
                "Your Message"
            ),
            color=0xFF69B4
        )
        embed.set_footer(text="Looking forward to hearing from you!")
        embed.set_thumbnail(url="Your Image Link")

        message = await dm.send(embed=embed, view=view)
        dm_sent = True
        active_spotlights[member.id] = {
            "member": member,
            "organiser": organiser,
            "message": message,
        }
        
    except discord.Forbidden:
        dm_sent = False

    # dm failed
    if not dm_sent:
        await interaction.followup.send(
            f"⚠️ Couldn't DM {member.mention} — their DMs are closed.\n\n",
            ephemeral=False   # visible to everyone 
        )

        #dm organiser
        try:
            organiser_dm = await organiser.create_dm()
            await organiser_dm.send(
                f"⚠️ The spotlight form couldn't be sent to **{member.display_name}** — "
                "their DMs are closed."
            )
        except discord.Forbidden:
            pass

#cancel spotlight command

@client.tree.command(name="cancel", description="Cancel an ongoing spotlight session")
@app_commands.describe(member="The member whose spotlight to cancel")
async def cancel(interaction: discord.Interaction, member: discord.Member):
    if interaction.user.id not in ORGANISER_IDS:
        await interaction.response.send_message(
            "❌ Only organisers can use this command.", ephemeral=True
        )
        return

    if member.id not in active_spotlights:
        await interaction.response.send_message(
            f"❌ No active spotlight found for **{member.display_name}**.", ephemeral=True
        )
        return

    session = active_spotlights.pop(member.id)

    try:
        msg = session["message"]
        await msg.edit(view=None)
    except:
        pass

    # Notify the member
    try:
        dm = await member.create_dm()
        await dm.send(
            "Hey! Your Spotlight session has been cancelled by the organiser. "
            "You may be selected again in the future! 💫"
        )
    except discord.Forbidden:
        pass

    await interaction.response.send_message(
        f"✅ Spotlight for **{member.display_name}** has been cancelled.",
        ephemeral=False
    )

#  RUN
@client.event
async def on_ready():
    print(f"Logged in as {client.user} (ID: {client.user.id})")
    print("Bot is ready!")

client.run(BOT_TOKEN)

