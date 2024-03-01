# music.py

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
from discord.ext import commands

class Music(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        print(f"{self.__class__.__name__} cog is ready.")

    @commands.command(
            name="join",
            description="Join the voice channel",
    )
    async def join(self, ctx):
        await ctx.defer()
        if ctx.author.voice and ctx.author.voice.channel:
            channel = ctx.author.voice.channel
            await ctx.author.voice.channel.connect()
            await ctx.respond(f"Joined {channel.mention}")
        else:
            await ctx.respond("You need to be in a voice channel to use this command.", ephemeral=True)
            return

    @commands.command(
        name="play",
        description="Play a song from Spotify or YouTube",
        options=[
            discord.Option(
                name="query",
                description="The URL of the song to play. Can be a Spotify or YouTube link.",
                type=3,
                required=True,
            ),
        ]
    )
    async def play(self, ctx, query: str):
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

    @commands.command(
        name="play_playlist",
        description="Play a Spotify or YouTube playlist.",
        options=[
            discord.Option(
                name="playlist_url",
                description="The URL of the playlist to play. Can be a Spotify or YouTube link.",
                type=3,
                required=True,
            ),
        ]
    )
    async def play_playlist(self, ctx, playlist_url: str):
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

def setup(bot):
    bot.add_cog(Music(bot))