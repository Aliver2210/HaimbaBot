# player.py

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

class Player(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        print(f"{self.__class__.__name__} cog is ready.")

    @commands.command(
        name="resume",
        description="Resume the current playback.",
    )
    async def resume(self, ctx):
        if ctx.voice_client and ctx.voice_client.is_paused():
            ctx.voice_client.resume()
            await ctx.respond("Playback resumed.")
        else:
            await ctx.respond("I'm not currently paused.")

    @commands.command(
        name="pause",
        description="Pause the current playback.",
    )
    async def pause(self, ctx):
        if ctx.voice_client and ctx.voice_client.is_playing():
            ctx.voice_client.pause()
            await ctx.respond("Playback paused.")
        else:
            await ctx.respond("I'm not currently playing anything.")

    @commands.command(
        name="leave",
        description="Leave the voice channel.",
        guild_ids=guild_ids
    )
    async def leave(self, ctx):
        if ctx.voice_client:
            await ctx.voice_client.disconnect()
            await ctx.respond("I have left the voice channel.")
        else:
            await ctx.respond("I'm not in a voice channel.")

def setup(bot):
    bot.add_cog(Player(bot))