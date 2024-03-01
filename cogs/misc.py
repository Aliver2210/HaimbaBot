# misc.py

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

class Misc(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        print(f"{self.__class__.__name__} cog is ready.")

    @commands.command(
            name="fuck",
            help="Just a command that fucks anyone mentioned."
    )
    async def fuck(self, ctx, user: discord.User):
        await ctx.send(f"Yeah {user.mention} is fucked by a fucking bot innit!")

def setup(bot):
    bot.add_cog(Misc(bot))