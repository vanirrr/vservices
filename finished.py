import discord
import asyncio
import random
import re
from datetime import datetime, timedelta

TOKEN = "ENTER YOUR TOKEN HERE" # Enter your discord token here
PREFIX = "." # Enter your desired prefix here

class MyClient(discord.Client):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.reaction_targets = {}  # {user_id: emoji}
        self.snipes = {}  # {channel_id: [ (author, content, time) ]}
        self.tracked_channels = set()  # tracked channel IDs

    async def on_ready(self):
        print(f"V Services is online as {self.user}")

    async def on_message_delete(self, message):
        if message.channel.id not in self.tracked_channels:
            return
        if message.author.bot:
            return
        if not message.content:
            return

        channel_id = message.channel.id
        if channel_id not in self.snipes:
            self.snipes[channel_id] = []

        self.snipes[channel_id].insert(0, (message.author, message.content, datetime.utcnow()))
        if len(self.snipes[channel_id]) > 10:
            self.snipes[channel_id].pop()

    async def on_message(self, message):
       # Auto-react to ALL messages from targeted users
        if message.author.id in self.reaction_targets and message.author.id != self.user.id:
            emoji = self.reaction_targets[message.author.id]
            try:
                await message.add_reaction(emoji)
            except Exception as e:
                print(f"Failed to react: {e}")

        if message.author.id != self.user.id:
            return

        if message.content.startswith(f"{PREFIX}ping"):
            await message.channel.send("```\nPong!\n```")

        elif message.content.startswith(f"{PREFIX}cid"):
            await message.channel.send(f"```\nChannel ID: {message.channel.id}\n```")

        elif message.content.startswith(f"{PREFIX}userinfo"):
            if message.mentions:
                user = message.mentions[0]
                avatar_url = str(user.avatar.url) if user.avatar else "No avatar"
                info = f"""```
Username: {user.name}
ID: {user.id}
Created: {user.created_at}
Status: {user.status}
Bot: {user.bot}
```"""
                await message.channel.send(info)
                if user.avatar:
                    await message.channel.send(user.avatar.url)
            else:
                await message.channel.send("```\nPlease tag a valid user\n```")

        elif message.content.startswith(f"{PREFIX}serverinfo"):
            if message.guild:
                guild = message.guild
                created_at = guild.created_at.strftime("%Y-%m-%d %H:%M:%S")
                roles = len(guild.roles)
                emojis = len(guild.emojis)
                channels = len(guild.channels)
                text_channels = len(guild.text_channels)
                voice_channels = len(guild.voice_channels)
                members = guild.member_count
                boosts = guild.premium_subscription_count
                boost_tier = guild.premium_tier
                verification_level = str(guild.verification_level).title()
                
                info = f"""```
Server Name: {guild.name}
Server ID: {guild.id}
Owner: {guild.owner} (ID: {guild.owner_id})
Created: {created_at}
Members: {members}
Roles: {roles}
Emojis: {emojis}
Channels: {channels} (Text: {text_channels}, Voice: {voice_channels})
Boosts: {boosts} (Tier: {boost_tier})
Verification Level: {verification_level}
```"""
                await message.channel.send(info)
                if guild.icon:
                    await message.channel.send(guild.icon.url)
            else:
                await message.channel.send("```\nThis command only works in servers\n```")

        elif message.content.startswith(f"{PREFIX}purge"):
            try:
                count = int(message.content.split()[1])
                deleted = 0
                async for msg in message.channel.history(limit=200):
                    if msg.author.id == self.user.id:
                        await msg.delete()
                        deleted += 1
                        if deleted >= count:
                            break
                confirmation = await message.channel.send(f"```\nPurged {deleted} messages\n```")
                await asyncio.sleep(2)
                await confirmation.delete()
            except:
                await message.channel.send("```\nUsage: .purge <count>\n```")

        elif message.content.startswith(f"{PREFIX}spam"):
            try:
                parts = message.content.split()
                count = min(int(parts[1]), 50)  # Safety cap
                word = ' '.join(parts[2:])
                if not word:
                    raise ValueError
                asyncio.create_task(self._spam_messages(message.channel, count, word))
                await message.delete()
            except:
                await message.channel.send("```\nUsage: .spam <count> <text>\n```")

        elif message.content.startswith(f"{PREFIX}owo"):
            try:
                text = message.content[len(f"{PREFIX}owo"):].strip()
                if not text:
                    raise ValueError
                owo_text = text.replace('r', 'w').replace('l', 'w')
                owo_text = owo_text.replace('R', 'W').replace('L', 'W')
                owo_text = owo_text.replace('n', 'ny').replace('N', 'NY')
                owo_text += random.choice([' (｡♥‿♥｡)', ' ;;w;;', ' uwu', ' owo', ' :3'])
                await message.channel.send(owo_text)
                await message.delete()
            except:
                await message.channel.send("```\nUsage: .owo <text>\n```")

        elif message.content.startswith(f"{PREFIX}react"):
            try:
                parts = message.content.split()
                user = message.mentions[0]
                emoji = parts[2].strip()
                try:
                    await message.add_reaction(emoji)
                    await message.remove_reaction(emoji, self.user)
                except:
                    await message.channel.send("```\nInvalid emoji\n```")
                    return
                self.reaction_targets[user.id] = emoji
                await message.channel.send(f"```\nNow reacting to messages from {user.name} with {emoji}\n```")
                await message.delete()
            except:
                await message.channel.send("```\nUsage: .react @user <emoji>\n```")

        elif message.content.startswith(f"{PREFIX}unreact"):
            try:
                user = message.mentions[0]
                if user.id in self.reaction_targets:
                    del self.reaction_targets[user.id]
                    await message.channel.send(f"```\nStopped reacting to {user.name}\n```")
                else:
                    await message.channel.send(f"```\nNot currently reacting to {user.name}\n```")
                await message.delete()
            except:
                await message.channel.send("```\nUsage: .unreact @user\n```")

        elif message.content.startswith(f"{PREFIX}track"):
            try:
                parts = message.content.split()
                channel_id = int(parts[1])
                if channel_id in self.tracked_channels:
                    self.tracked_channels.remove(channel_id)
                    await message.channel.send(f"```\nStopped tracking channel {channel_id}\n```")
                else:
                    self.tracked_channels.add(channel_id)
                    await message.channel.send(f"```\nNow tracking channel {channel_id}\n```")
            except:
                await message.channel.send("```\nUsage: .track <channel_id>\n```")

        elif message.content.startswith(f"{PREFIX}snipe"):
            try:
                parts = message.content.split()
                index = 1
                if len(parts) > 1:
                    index = int(parts[1])
                if index < 1 or index > 10:
                    await message.channel.send("```\nPick between 1-10\n```")
                    return
                channel_id = message.channel.id
                if channel_id not in self.snipes or not self.snipes[channel_id]:
                    await message.channel.send("```\nNo snipes found for this channel\n```")
                    return
                if index > len(self.snipes[channel_id]):
                    await message.channel.send("```\nNot enough snipes stored\n```")
                    return
                author, content, time = self.snipes[channel_id][index - 1]
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                info = f"""```
Author: {author}
Content: {content}
Deleted At: {timestamp} UTC
```"""
                await message.channel.send(info)
            except:
                await message.channel.send("```\nUsage: .snipe [1-10]\n```")

        # New commands
        elif message.content.startswith(f"{PREFIX}kick"):
            try:
                user = message.mentions[0]
                reason = " ".join(message.content.split()[2:]) or "No reason provided"
                await message.guild.kick(user, reason=reason)
                await message.channel.send(f"```\nKicked {user.name}\n```")
            except:
                await message.channel.send("```\nUsage: .kick @user [reason]\n```")

        elif message.content.startswith(f"{PREFIX}ban"):
            try:
                user = message.mentions[0]
                reason = " ".join(message.content.split()[2:]) or "No reason provided"
                await message.guild.ban(user, reason=reason)
                await message.channel.send(f"```\nBanned {user.name}\n```")
            except:
                await message.channel.send("```\nUsage: .ban @user [reason]\n```")

        elif message.content.startswith(f"{PREFIX}mute"):
            try:
                user = message.mentions[0]
                until = datetime.utcnow() + timedelta(minutes=10)
                await user.timeout(until, reason="Muted by command")
                await message.channel.send(f"```\nMuted {user.name} for 10 minutes\n```")
            except:
                await message.channel.send("```\nUsage: .mute @user\n```")

        elif message.content.startswith(f"{PREFIX}createchannel"):
            try:
                name = message.content.split()[1]
                await message.guild.create_text_channel(name)
                await message.channel.send(f"```\nCreated channel #{name}\n```")
            except:
                await message.channel.send("```\nUsage: .createchannel <name>\n```")

        elif message.content.startswith(f"{PREFIX}delmsgs"):
            try:
                count = int(message.content.split()[1])
                deleted = 0
                async for msg in message.channel.history(limit=count):
                    await msg.delete()
                    deleted += 1
                await message.channel.send(f"```\nDeleted {deleted} messages\n```")
            except:
                await message.channel.send("```\nUsage: .delmsgs <count>\n```")


        elif message.content.startswith(f"{PREFIX}help"):
            help_msg = """```
V Services - Selfbot Commands

.ping          - Check bot response
.cid           - Get current channel ID
.userinfo @u   - Get user information
.serverinfo    - Get server information
.purge <n>     - Delete your last n messages
.delmsgs <n>   - Delete last n messages in channel
.kick @u [r]   - Kick a member
.ban @u [r]    - Ban a member
.mute @u       - Timeout/mute a member (10m)
.createchannel - Create a text channel
.spam <n> <t>  - Spam text n times (max 50)
.owo <text>    - OwO-fy your text
.react @u <e>  - Auto-react to ALL of user's messages
.unreact @u    - Stop auto-reacting to user
.track <cid>   - Toggle snipe tracking for a channel
.snipe [1-10]  - Retrieve last deleted messages
```"""
            await message.channel.send(help_msg)
            await message.channel.send("https://tenor.com/view/anime-tokyo-ghoul-urie-eyes-gif-12240899") # You can change this however you'd like

    async def _spam_messages(self, channel, count, word):
        for _ in range(count):
            try:
                await channel.send(word)
            except:
                break


client = MyClient()
client.run(TOKEN)
