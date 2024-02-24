import dotenv
from dotenv import load_dotenv
import os
import discord
from discord.ext import commands
import youtube_dl
import ffmpeg
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

load_dotenv()

PREFIX = os.environ.get("PREFIX")
TOKEN = os.environ.get("TOKEN")

intents = discord.Intents.default()
intents.typing = False
intents.presences = False
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

# Spotify API configuration
spotify_client_id = os.environ.get("SPOTIPY_CLIENT_ID")
spotify_client_secret = os.environ.get("SPOTIPY_CLIENT_SECRET")
print(f"Spotify Client ID: {spotify_client_id}")
print(f"Spotify Client Secret: {spotify_client_secret}")
print(f"Token: {TOKEN}")
print(f"Prefix: {PREFIX}")
sp = spotipy.Spotify(
    client_credentials_manager=SpotifyClientCredentials(
        client_id=spotify_client_id, client_secret=spotify_client_secret
    )
)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name}")


# Player Code
@bot.command()
async def join(ctx):
    if ctx.author.voice and ctx.author.voice.channel:
        channel = ctx.author.voice.channel
        await channel.connect()
    else:
        await ctx.send("You need to be in a voice channel to use this command.")


@bot.command()
async def play(ctx, query):
    if ctx.voice_client is None:
        await ctx.send("I'm not in a voice channel. Use **ap.join** to invite me.")
        return

    if "spotify.com/track/" in query:
        track_id = query.split("/")[-1].split("?")[0]
        track = sp.track(track_id)
        if "preview_url" in track and track["preview_url"]:
            url = track["preview_url"]
            ctx.voice_client.stop()
            ctx.voice_client.play(discord.FFmpegPCMAudio(url))
        else:
            await ctx.send("No preview available for this Spotify track.")
    else:
        ydl_opts = {
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
            "verbose": True,
            "extractor-retries": 10,
            "geo_bypass": True,
        }

        with youtube_dl.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch:{query}", download=False)
            print(info)
            if "entries" in info and info["entries"]:
                url = info["entries"][0]["url"]
                ctx.voice_client.stop()
                ctx.voice_client.play(discord.FFmpegPCMAudio(url))
            else:
                await ctx.send("No YouTube video found for your query.")


@bot.command()
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()
    else:
        await ctx.send("I'm not in a voice channel.")


# Moderation Code
@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason=None):
    await member.ban(reason=reason)
    await ctx.send(f"Banned {member.mention}")


@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason=None):
    await member.kick(reason=reason)
    await ctx.send(f"Kicked {member.mention}")


@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount=5):
    await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"Cleared {amount} messages.", delete_after=5)


bot.run(TOKEN)
