import os
import discord
from discord.ext import commands
import asyncio
import yt_dlp as youtube_dl
import ffmpeg
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import json
from colorama import Fore, Style

with open("secrets.json", "r") as fmd:
    my_secrets = json.load(fmd)

PREFIX = my_secrets.get("PREFIX")
TOKEN = my_secrets.get("TOKEN")
guild_ids = [918166231478075434]

intents = discord.Intents.default()
intents.typing = False
intents.presences = False
intents.message_content = True
intents.members = True
intents.guilds = True
intents.voice_states = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

color_PINK = Fore.RED  + Style.DIM

# Spotify API configuration
spotify_client_id = my_secrets.get("SPOTIPY_CLIENT_ID")
spotify_client_secret = my_secrets.get("SPOTIPY_CLIENT_SECRET")
print(color_PINK + f"Spotify Client ID: {spotify_client_id}" + Style.RESET_ALL)
print(color_PINK + f"Spotify Client Secret: {spotify_client_secret}" + Style.RESET_ALL)
print(color_PINK + f"Token: {TOKEN}" + Style.RESET_ALL)
print(Fore.BLUE + f"Prefix: {PREFIX}" + Style.RESET_ALL)
sp = spotipy.Spotify(
    client_credentials_manager=SpotifyClientCredentials(
        client_id=spotify_client_id, client_secret=spotify_client_secret
    )
)

@bot.event
async def on_ready():
    print(Fore.GREEN + f"Logged in as {bot.user.name}" + Style.RESET_ALL)

@bot.slash_command(
        name="join",
        description="Join the voice channel",
        guild_ids=guild_ids,
)
async def join(ctx):
    await ctx.defer()
    if ctx.author.voice and ctx.author.voice.channel:
        channel = ctx.author.voice.channel
        await ctx.author.voice.channel.connect()
        await ctx.respond(f"Joined {channel.mention}")
    else:
        await ctx.respond("You need to be in a voice channel to use this command.")
        return

@bot.slash_command(
    name="play",
    description="Play a song from Spotify or YouTube",
    guild_ids=guild_ids,
    options=[
        discord.Option(
            name="query",
            description="The URL of the song to play. Can be a Spotify or YouTube link.",
            type=3,
            required=True,
        ),
    ]
)
async def play(ctx, query: str):
    if ctx.voice_client is None:
        if ctx.author.voice and ctx.author.voice.channel:
            channel = ctx.author.voice.channel
            await ctx.author.voice.channel.connect()
        else:
            await ctx.respond("You need to be in a voice channel to use this command.")
            return
        
    await ctx.defer()
    if "spotify.com/track/" in query:
        track_id = query.split("/")[-1].split("?")[0]
        track = sp.track(track_id)
        if "preview_url" in track and track["preview_url"]:
            url = track["preview_url"]
            ctx.voice_client.stop()
            ctx.voice_client.play(discord.FFmpegPCMAudio(url))
            await ctx.respond(f"Now playing: {track['name']}")
        else:
            await ctx.respond(f"No preview available for the track: {track['name']}")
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
            "verbose": False,
            "extractor-retries": 10,
            "geo_bypass": True,
        }

        with youtube_dl.YoutubeDL(ydl_opts) as ydl:

            info = ydl.extract_info(f"ytsearch:{query}", download=False)

            if "entries" in info and info["entries"]:
                url = info["entries"][0]["url"]
                ctx.voice_client.stop()
                ctx.voice_client.play(discord.FFmpegPCMAudio(url))
                await ctx.respond(f"**Now playing:** {info['entries'][0]['title']}")
            else:
                await ctx.respond("No YouTube video found for your query.")
    if ctx.voice_client.is_playing():
        print("Bot is currently playing.")
    else:
        print("Bot is not playing.")

@bot.slash_command(
    name="play_playlist",
    description="Play a Spotify or YouTube playlist.",
    guild_ids=guild_ids,
    options=[
        discord.Option(
            name="playlist_url",
            description="The URL of the playlist to play. Can be a Spotify or YouTube link.",
            type=3,
            required=True,
        ),
    ]
)
async def play_playlist(ctx, playlist_url: str):
    if ctx.voice_client is None:
        await ctx.defer()
        if ctx.author.voice and ctx.author.voice.channel:
            await ctx.author.voice.channel.connect()
        else:
            await ctx.respond("You need to be in a voice channel to use this command.")
            return
    try:
        if "open.spotify.com/playlist/" in playlist_url:
            playlist_id = playlist_url.split("/")[-1].split("?")[0]
            playlist = sp.playlist(playlist_id)

            if not playlist["tracks"]["items"]:
                await ctx.respond("The Spotify playlist is empty.")
                return

            for track_item in playlist["tracks"]["items"]:
                track = track_item["track"]
                if "preview_url" in track and track["preview_url"]:
                    url = track["preview_url"]
                    ctx.voice_client.stop()
                    ctx.voice_client.play(discord.FFmpegPCMAudio(url))
                    while ctx.voice_client.is_playing():
                        await asyncio.sleep(1)
                else:
                    await ctx.respond(f"No preview available for the track: {track['name']}")

        elif "youtube.com/playlist" in playlist_url:
            ydl_opts = {
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
                "extract_flat": True,
                "verbose": False,
                "geo_bypass": True,
            }

            with youtube_dl.YoutubeDL(ydl_opts) as ydl:
                playlist_info = ydl.extract_info(playlist_url, download=False)
                if "entries" in playlist_info and playlist_info["entries"]:
                    for entry in playlist_info["entries"]:
                        url = entry["url"]
                        ctx.voice_client.stop()
                        ctx.voice_client.play(discord.FFmpegPCMAudio(url))
                        while ctx.voice_client.is_playing():
                            await asyncio.sleep(1)
                else:
                    await ctx.respond("No videos found in the YouTube playlist.")
        else:
            await ctx.respond("Invalid playlist link.")

    except Exception as e:
        print(f"An error occurred: {e}")
        await ctx.respond("An error occurred while playing the playlist.")

@bot.slash_command(
    name="resume",
    description="Resume the current playback.",
    guild_ids=guild_ids,
)
async def resume(ctx):
    if ctx.voice_client and ctx.voice_client.is_paused():
        ctx.voice_client.resume()
        await ctx.send("Playback resumed.")
    else:
        await ctx.send("I'm not currently paused.")

@bot.slash_command(
    name="pause",
    description="Pause the current playback.",
    guild_ids=guild_ids,
)
async def pause(ctx):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.pause()
        await ctx.send("Playback paused.")
    else:
        await ctx.send("I'm not currently playing anything.")

@bot.slash_command(
    name="leave",
    description="Leave the voice channel.",
    guild_ids=guild_ids,
)
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()
        await ctx.send("I have left the voice channel.")
        await ctx.responded
    else:
        await ctx.send("I'm not in a voice channel.")


@bot.slash_command(
    name="ban",
    description="Ban a member from the server",
    guild_ids=guild_ids,
    options=[
        discord.Option(
            name="member",
            description="The member to ban",
            type=6,
            required=True,
        ),
        discord.Option(
            name="reason",
            description="The reason for the ban",
            type=3,
            required=False,
        ),
    ],
)
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, reason=None):
    await member.ban(reason=reason)
    await ctx.send(f"Banned {member.mention}")

@bot.slash_command(
    name="kick",
    description="Kick a member from the server",
    guild_ids=guild_ids,
    options=[
        discord.Option(
            name="member",
            description="The member to kick",
            type=6,
            required=True,
        ),
        discord.Option(
            name="reason",
            description="The reason for the kick",
            type=3,
            required=False,
        ),
    ],
)
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, reason=None):
    await member.kick(reason=reason)
    await ctx.respond(f"Kicked {member.mention}")

@bot.slash_command(
    name="clear",
    description="Clear a number of messages from the channel",
    guild_ids=guild_ids,
    options=[
        discord.Option(
            name="amount",
            description="The number of messages to clear",
            type=3,
            required=False,
        ),
    ],
)
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount=5):
    await ctx.channel.purge(limit=int(amount) + 1)
    await ctx.respond(f"Cleared {amount} messages.", delete_after=5)

@bot.command()
async def fuck(ctx, user: discord.User):
    await ctx.send(f"Yeah {user.mention} is fucked by a fucking bot innit!")

bot.run(TOKEN)