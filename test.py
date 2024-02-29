import os
import discord
from discord.ext import commands
import yt_dlp as youtube_dl
import ffmpeg
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import json
import asyncio
from discord_slash import cog_ext, SlashContext

with open("secrets.json", "r") as f:
    my_secrets = json.load(f)

PREFIX = my_secrets.get("PREFIX")
TOKEN = my_secrets.get("TOKEN")

# Global variable to store the queue
song_queue = []

intents = discord.Intents.default()
intents.typing = False
intents.presences = False
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

# Spotify API configuration
spotify_client_id = my_secrets.get("SPOTIPY_CLIENT_ID")
spotify_client_secret = my_secrets.get("SPOTIPY_CLIENT_SECRET")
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

@bot.event
async def on_voice_state_update(member, before, after):
    # Automatically play the next song when the current song ends
    guild = member.guild
    if guild.voice_client and guild.voice_client.is_playing():
        channel = guild.voice_client.channel
        # Check if the bot is alone in the voice channel
        if len(channel.members) == 1:
            await play_next(guild)

# Player Code
@bot.command()
async def join(ctx):
    if ctx.author.voice and ctx.author.voice.channel:
        channel = ctx.author.voice.channel
        await channel.connect()
    else:
        await ctx.send("You need to be in a voice channel to use this command.")

@slash.slash(
    name="play",
    description="Play a song",
    options=[
        create_option(
            name="query",
            description="The song to play",
            option_type=3,
            required=True,
        )
    ],
)
async def play(ctx: SlashContext, query: str):
    if ctx.voice_client is None:
        if ctx.author.voice and ctx.author.voice.channel:
            channel = ctx.author.voice.channel
            await channel.connect()
        else:
            await ctx.send("You need to be in a voice channel to use this command.")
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
    if ctx.voice_client.is_playing():
        print("Bot is currently playing.")
    else:
        print("Bot is not playing.")

@slash.slash(
    name="play_playlist",
    description="Play a song",
    options=[
        create_option(
            name="playlist_url",
            description="The song playlist to play",
            option_type=3,
            required=True,
        )
    ],
)
async def play_playlist(ctx: SlashContext, playlist_url: str):
    if ctx.voice_client is None:
        if ctx.author.voice and ctx.author.voice.channel:
            channel = ctx.author.voice.channel
            await channel.connect()
        else:
            await ctx.send("You need to be in a voice channel to use this command.")
            return

    try:
        if "open.spotify.com/playlist/" in playlist_url:
            playlist_id = playlist_url.split("/")[-1].split("?")[0]
            playlist = sp.playlist(playlist_id)

            if not playlist["tracks"]["items"]:
                await ctx.send("The Spotify playlist is empty.")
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
                    await ctx.send(f"No preview available for the track: {track['name']}")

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
                "verbose": True,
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
                    await ctx.send("No videos found in the YouTube playlist.")
        else:
            await ctx.send("Invalid playlist link.")

    except Exception as e:
        print(f"An error occurred: {e}")
        await ctx.send("An error occurred while playing the playlist.")

@slash.slash(
    name="leave",
    description="Leave the voice channel",
)
async def leave(ctx: SlashContext):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()
        # Clear the queue when leaving
        song_queue.clear()
    else:
        await ctx.send("I'm not in a voice channel.")

@slash.slash(
    name="pause",
    description="Pause the song",
)
async def pause(ctx: SlashContext):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.pause()
        await ctx.send("Playback paused.")
    else:
        await ctx.send("I'm not currently playing anything.")

@slash.slash(
    name="resume",
    description="Resume the song",
)
async def play(ctx: SlashContext):
    if ctx.voice_client and ctx.voice_client.is_paused():
        ctx.voice_client.resume()
        await ctx.send("Playback resumed.")
    else:
        await ctx.send("I'm not currently paused.")

@slash.slash(
    name="skip",
    description="Skip the current song",
)
async def skip(ctx: SlashContext):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.stop()
        await ctx.send("Skipped the current song.")
    else:
        await ctx.send("I'm not currently playing anything.")

@bot.command()
async def play_next(guild):
    if song_queue:
        next_song = song_queue.pop(0)
        if guild.voice_client:
            guild.voice_client.stop()
            guild.voice_client.play(discord.FFmpegPCMAudio(next_song))
            await guild.voice_client.channel.send(f"Now playing: {next_song}")
    else:
        if guild.voice_client:
            await guild.voice_client.channel.send("The queue is empty.")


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
    
async def add_song_to_queue(ctx, query):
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
        if "entries" in info and info["entries"]:
            url = info["entries"][0]["url"]
            song_queue.append(url)
            await ctx.send(f"Added to the queue: {url}")
        else:
            await ctx.send("No YouTube video found for your query.")

@bot.command()
async def add(ctx, query):
    if ctx.voice_client or (ctx.author.voice and ctx.author.voice.channel):
        await add_song_to_queue(ctx, query)
    else:
        await ctx.send("I need to be in a voice channel to add songs to the queue.")



bot.run(TOKEN)
