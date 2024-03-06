import os
import discord
from discord.ext import commands, tasks
from discord import Activity, ActivityType
import asyncio
import yt_dlp as youtube_dl
import ffmpeg
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import json
from colorama import Fore, Style
import random

with open("secrets.json", "r") as fmd:
    my_secrets = json.load(fmd)

PREFIX = my_secrets.get("PREFIX")
TOKEN = my_secrets.get("TOKEN")
guild_ids = [918166231478075434,
             1141743861551611984]

intents = discord.Intents.default()
intents.typing = False
intents.presences = False
intents.message_content = True
intents.members = True
intents.guilds = True
intents.voice_states = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

color_BRIGHT_RED = Fore.RED  + Style.BRIGHT

# Spotify API configuration
spotify_client_id = my_secrets.get("SPOTIPY_CLIENT_ID")
spotify_client_secret = my_secrets.get("SPOTIPY_CLIENT_SECRET")
print(color_BRIGHT_RED + f"Spotify Client ID: {spotify_client_id}" + Style.RESET_ALL)
print(color_BRIGHT_RED + f"Spotify Client Secret: {spotify_client_secret}" + Style.RESET_ALL)
print(color_BRIGHT_RED + f"Token: {TOKEN}" + Style.RESET_ALL)
print(Fore.BLUE + f"Prefix: {PREFIX}" + Style.RESET_ALL)
sp = spotipy.Spotify(
    client_credentials_manager=SpotifyClientCredentials(
        client_id=spotify_client_id, client_secret=spotify_client_secret
    )
)

diff_activities = ['with your feelings', 'with my gf', 'with your gf', 'with your bestfriend'] 

@bot.event
async def on_ready():
    await bot.change_presence(status=discord.Status.idle)
    print(Fore.GREEN + f"Logged in as {bot.user.name}" + Style.RESET_ALL)

'''
for filename in os.listdir('./cogs'):
    if filename.endswith('.py'):
        bot.load_extension(f'cogs.{filename[:-3]}')

bot.remove_command('help')
'''

async def after_song_ends(ctx, query, error):
    if error:
        print(f"An error occurred: {error}")
    else:
        await update_rich_presence(ctx, query)
        disconnect_task.start(ctx)

@tasks.loop(seconds=30)
async def disconnect_task(ctx):
    if ctx.voice_client and not ctx.voice_client.is_playing():
        await ctx.voice_client.disconnect()
        print("Bot disconnected from voice channel.")

async def update_rich_presence(ctx, query):
    if ctx.voice_client and not ctx.voice_client.is_playing():
        activity = discord.Game(name=random.choice(diff_activities))
        await bot.change_presence(status=discord.Status.idle, activity=activity)
    elif ctx.voice_client and ctx.voice_client.is_playing():
        if "spotify.com/track/" in query:
            track_id = query.split("/")[-1].split("?")[0]
            spotify_url = f"https://open.spotify.com/track/{track_id}"
            activity = discord.Game(name="Listening to Spotify", type=2, url=spotify_url)
        elif "open.spotify.com/playlist" in query:
            track_id = query.split("/")[-1].split("?")[0]
            spotify_url = f"https://open.spotify.com/track/{track_id}"
            activity = discord.Game(name="Listening to Spotify", type=2, url=spotify_url)
        else:
            video_url = query
            activity = discord.Game(name="Watching on YouTube", type=2, url=video_url)

        await bot.change_presence(status=discord.Status.idle, activity=activity)

@bot.slash_command(
        name="join",
        description="Join the voice channel",
        guild_ids=guild_ids
)
async def join(ctx):
    await ctx.defer()
    if ctx.author.voice and ctx.author.voice.channel:
        channel = ctx.author.voice.channel
        await ctx.author.voice.channel.connect()
        await ctx.respond(f"Joined {channel.mention}")
    else:
        await ctx.respond("You need to be in a voice channel to use this command.", ephemeral=True)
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
            await ctx.respond("You need to be in a voice channel to use this command.", ephemeral=True)
            return
        
    await ctx.defer()
    if "spotify.com/track/" in query:
        track_id = query.split("/")[-1].split("?")[0]
        track = sp.track(track_id)
        if "preview_url" in track and track["preview_url"]:
            try:
                url = track["preview_url"]
                ctx.voice_client.stop()
                ctx.voice_client.play(discord.FFmpegPCMAudio(url))
                song_name = track["name"]
                await ctx.respond(f"**Now playing**: {song_name}")
                listening_status = discord.Activity(type=discord.ActivityType.listening, name=song_name)
                await bot.change_presence(status=discord.Status.idle, activity=listening_status)
                await after_song_ends(ctx, query, None)
            except Exception as e:
                await after_song_ends(ctx, None, e)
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
            try:
                if "entries" in info and info["entries"]:
                    url = info["entries"][0]["url"]
                    ctx.voice_client.stop()
                    ctx.voice_client.play(discord.FFmpegPCMAudio(url))
                    song_name = info["entries"][0]["title"]
                    await ctx.respond(f"**Now playing:** {song_name}")
                    listening_status = discord.Activity(type=discord.ActivityType.listening, name=song_name)
                    await bot.change_presence(status=discord.Status.idle, activity=listening_status)
                    await after_song_ends(ctx, query, None)
                else:
                    await ctx.respond("No YouTube video found for your query.")
            except Exception as e:
                await after_song_ends(ctx, None, e)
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
            await ctx.respond("You need to be in a voice channel to use this command.", ephemeral=True)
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
                    song_name = track["name"]
                    await ctx.respond(f"**Now playing**: {song_name}")
                    listening_status = discord.Activity(type=discord.ActivityType.listening, name=song_name)
                    await bot.change_presence(status=discord.Status.idle, activity=listening_status)
                    while ctx.voice_client.is_playing():
                        await asyncio.sleep(1)
                    await after_song_ends(ctx, query, None)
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
                        song_name = entry["title"]
                        await ctx.respond(f"**Now playing:** {song_name}")
                        listening_status = discord.Activity(type=discord.ActivityType.listening, name=song_name)
                        await bot.change_presence(status=discord.Status.idle, activity=listening_status)
                        while ctx.voice_client.is_playing():
                            await asyncio.sleep(1)
                        await after_song_ends(ctx, None)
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
    guild_ids=guild_ids
)
async def resume(ctx):
    if ctx.voice_client and ctx.voice_client.is_paused():
        ctx.voice_client.resume()
        await ctx.respond("Playback resumed.")
    else:
        await ctx.respond("I'm not currently paused.")

@bot.slash_command(
    name="pause",
    description="Pause the current playback.",
    guild_ids=guild_ids
)
async def pause(ctx):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.pause()
        await ctx.respond("Playback paused.")
    else:
        await ctx.respond("I'm not currently playing anything.")

@bot.slash_command(
        name="stop",
        description="Stop the current playback.",
        guild_ids=guild_ids
)
async def stop(ctx):
    try:
        if ctx.voice_client and ctx.voice_client.is_playing():
            ctx.voice_client.stop()
            await ctx.respond("Playback stopped.")
            await after_song_ends(ctx, None)
        else:
            await ctx.respond("I'm not currently playing anything.")
    except Exception as e:
        await after_song_ends(ctx, e)

@bot.slash_command(
    name="leave",
    description="Leave the voice channel.",
    guild_ids=guild_ids
)
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()
        await ctx.respond("I have left the voice channel.")
        await update_rich_presence(ctx)
    else:
        await ctx.respond("I'm not in a voice channel.")

@bot.slash_command(
    name="announce",
    description="Announce a message to a specific channels.",
    guild_ids=guild_ids,
    options=[
        discord.Option(
            name="channel",
            description="The channel to send the announcement to.",
            type=7,
            required=True,
        ),
        discord.Option(
            name="announcement", 
            description="The content of the announcement.",
            type=3,
            required=True,
        ),
    ],
)
@commands.has_permissions(manage_messages=True)
async def announce(ctx, channel: discord.TextChannel, announcement: str):
    try:
        channel = channel.rstrip('>')
        channel = channel.lstrip('<')
        channel = channel.lstrip('#')
        channel = bot.get_channel(int(channel))
        print(f"Channel: {channel}")
        if not ctx.author.guild_permissions.manage_messages:
            await ctx.respond(f"Sorry, {ctx.author.mention}, you need the 'Manage Messages' permission to use this command.")
            return
        if channel.guild != ctx.guild:
            await ctx.respond("The specified channel is not in this server.")
            return
        await channel.send(f"{announcement}")
        await ctx.respond("Announcement sent successfully.", ephemeral=True)

    except discord.HTTPException as e:
        print(f"An error occurred while sending the announcement: {e}")
        await ctx.respond("An error occurred. Please try again later.")
@announce.error
async def announce_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.respond(f'Sorry, {ctx.author.mention}, you don\'t have the required permissions.')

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
async def ban(ctx, member: discord.Member, *, reason=None):
    await member.ban(reason=reason)
    await ctx.respond(f"Banning {member.mention}", ephemeral=True)
    await ctx.send(f"{member.mention} has been banned.", ephemeral=True)
@ban.error
async def ban_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.respond(f'Sorry, {ctx.author.mention}, you don\'t have the required permissions.')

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
    if member == ctx.author:
        await ctx.respond("You cannot kick yourself.")
        return
    if member == bot.user:
        await ctx.respond("I cannot kick myself.")
        return
    try:
        await member.kick(reason=reason)
        if reason:
            await ctx.respond(f"{member.mention} has been kicked for {reason}.", ephemeral=True)
        else:
            await ctx.respond(f"{member.mention} has been kicked.", ephemeral=True)
    except discord.HTTPException as e:
        await ctx.respond(f"Failed to kick {member.mention}.", ephemeral=True)
        print(f"Error kicking member: {e}")
@kick.error
async def kick_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.respond(f'Sorry, {ctx.author.mention}, you don\'t have the required permissions.')

@bot.slash_command(
    name="clear",
    description="Clear messages from the channel",
    guild_ids=guild_ids,
    options=[
        discord.Option(
            name="amount",
            description="The number of messages to clear",
            type=4,
            required=True,
        ),
    ],
)
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int = 5):
    try:
        print(f"Attempting to clear {amount} messages.")
        await ctx.channel.purge(limit=int(amount) + 1)
        await ctx.respond(f"Cleared {amount} messages.", ephemeral=True)
    except discord.Forbidden:
        await ctx.respond("I don't have the necessary permissions to clear messages.", ephemeral=True)
    except Exception as e:
        await ctx.respond(f"An error occurred: {e}", ephemeral=True)
        print(f"Error in clear command: {e}")
@clear.error
async def clear_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.respond(f'Sorry, {ctx.author.mention}, you don\'t have the required permissions.')

@bot.command()
async def fuck(ctx, user: discord.User):
    await ctx.send(f"Yeah {user.mention} is fucked by a fucking bot innit!")

bot.run(TOKEN)