# admin.py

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

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        print(f"{self.__class__.__name__} cog is ready.")

    @commands.command(
        name="send_to_channel",
        description="Send a message to a channel",
        options=[
            discord.Option(
                name="channel",
                description="The channel to send the message to",
                type=7,
                required=True,
            ),
            discord.Option(
                name="message",
                description="The message to send",
                type=3,
                required=True,
            ),
        ],
    )
    async def send_to_channel(self, ctx, channel_id: discord.TextChannel, *, message):
        target_channel = bot.get_channel(int(channel_id))
        if target_channel:
            await target_channel.send(message)
            await ctx.send(f"Message sent to <#{channel_id}>.")
        else:
            await ctx.send("Channel not found.")

    @commands.command(
        name="ban",
        description="Ban a member from the server",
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
    async def ban(self, ctx, member: discord.Member, *, reason=None):
        await member.ban(reason=reason)
        await ctx.respond(f"Banning {member.mention}", ephemeral=True)
        await ctx.send(f"{member.mention} has been banned.", ephemeral=True)


    @commands.command(
            name="kick", 
            description="Kick a member from the server",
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
    async def kick(self, ctx, member: discord.Member, reason=None):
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

    @commands.command(
        name="clear",
        description="Clear messages from the channel",
        options=[
            discord.Option(
                name="amount",
                description="The number of messages to clear",
                type=4,
                required=True,
            ),
        ],
    )
    async def clear(self, ctx, amount: int = 5):
        try:
            print(f"Attempting to clear {amount} messages.")
            await ctx.channel.purge(limit=int(amount) + 1)
            await ctx.respond("Clearing messages", ephemeral=True)
        except discord.Forbidden:
            await ctx.respond("I don't have the necessary permissions to clear messages.", ephemeral=True)
        except Exception as e:
            await ctx.respond(f"An error occurred: {e}", ephemeral=True)
            print(f"Error in clear command: {e}")

def setup(bot):
    bot.add_cog(Admin(bot))