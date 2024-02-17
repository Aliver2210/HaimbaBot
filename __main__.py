import discord
from discord.ext import commands
from spotipy import Spotify
from spotipy.oauth2 import SpotifyOAuth
from aiohttp import web
import os

TOKEN = "ODkzODc3MDUxNzUxMjY4Mzgy.GWlQWm.DYACCpAx3kOPndiy8uM_1jtRjVOUxz5a-dLf3g"
PREFIX = "ap."
SPOTIPY_CLIENT_ID = "4ce7456f443143c1b2d9069ad26d3693"
SPOTIPY_CLIENT_SECRET = "5469cb82c2c24cfd867cbbedd5575665"
SPOTIPY_REDIRECT_URI = "https://localhost:5000"
MODERATOR_ROLE = "Moderators"  # Adjust as needed

intents = discord.Intents.default()
intents.typing = False
intents.presences = False
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

# Spotify API configuration
sp_oauth = SpotifyOAuth(SPOTIPY_CLIENT_ID, SPOTIPY_CLIENT_SECRET, SPOTIPY_REDIRECT_URI, scope="user-read-private user-read-email user-library-read")

# Helper function to check if a user has the moderator role
def is_moderator(ctx):
    return discord.utils.get(ctx.author.roles, name=MODERATOR_ROLE) is not None

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user.name}')

# Command to authenticate with Spotify
@bot.command()
async def authenticate(ctx):
    auth_url = sp_oauth.get_authorize_url()
    await ctx.send(f"Click the following link to authenticate: {auth_url}")

# OAuth callback route to exchange the authorization code for tokens
async def callback(request):
    auth_code = request.query.get("code")
    token_info = sp_oauth.get_access_token(auth_code)

    # Store token_info in a secure way (database, file, etc.)
    # This is a simplified example, and you should handle token storage securely.

    return web.Response(text="Authentication successful! You can close this window now.")

# Example command that requires moderator role
@bot.command()
@commands.check(is_moderator)
async def kick(ctx, member: discord.Member, *, reason=None):
    await member.kick(reason=reason)
    await ctx.send(f'Kicked {member.mention}')

if __name__ == "__main__":
    app = web.Application()
    app.router.add_get("/callback", callback)
    
    # Start the web server in a separate thread
    web.run_app(app, port=os.environ.get("PORT", 5000))

    # Start the Discord bot
    bot.run(TOKEN)
