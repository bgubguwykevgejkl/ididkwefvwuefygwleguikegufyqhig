import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import io
import re
from discord.http import HTTPClient
import random
import string
import os

# Define parse_invite function
def parse_invite(link: str) -> str:
    """
    Parse invite code from a Discord invite link.
    """
    # Handle common formats
    if '/invite/' in link:
        link = link.split('/invite/')[1]
    elif 'discord.gg/' in link:
        link = link.split('discord.gg/')[1]
    # Extract code
    code = link.split('/')[0].split('?')[0].split('#')[0]
    return code

# List of random emojis
EMOJIS = ['😂', '❤️', '😍', '🔥', '💯', '🤔', '😎', '👀', '🙌', '👍', '😢', '🎉', '🚀', '🌟', '💥']

# Bot setup
intents = discord.Intents.default()
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    try:
        synced = await bot.tree.sync()
        print(f'Synced {len(synced)} command(s)')
    except Exception as e:
        print(e)

# /join command
@bot.tree.command(name='join', description='Makes the tokens join the server')
@app_commands.describe(
    server_link='The server invite link',
    delay='Delay between joins in seconds (default 0)',
    token_file='The txt file with tokens (one per line)'
)
async def join_cmd(interaction: discord.Interaction, server_link: str, delay: float = 0.0, token_file: discord.Attachment):
    await interaction.response.defer(ephemeral=True)
    
    # Read tokens from file
    file_content = io.BytesIO(await token_file.read())
    tokens = [line.strip() for line in file_content.read().decode('utf-8').splitlines() if line.strip()]
    
    if not tokens:
        await interaction.followup.send('No tokens found in the file.')
        return
    
    invite_code = parse_invite(server_link)
    success_count = 0
    
    for token in tokens:
        http = HTTPClient(token=token)
        try:
            # Validate token
            await http.get_current_user()
            # Join server
            await http.accept_invite(invite_code)
            success_count += 1
        except Exception as e:
            print(f'Failed to join with token {token[:10]}...: {e}')
        finally:
            http.close()
        
        # Delay between joins
        await asyncio.sleep(delay)
    
    await interaction.followup.send(f'Successfully joined {success_count}/{len(tokens)} accounts to the server.')

# /checktokens command
@bot.tree.command(name='checktokens', description='Checks which tokens/accounts work')
@app_commands.describe(
    token_file='The txt file with tokens (one per line)'
)
async def checktokens_cmd(interaction: discord.Interaction, token_file: discord.Attachment):
    await interaction.response.defer(ephemeral=True)
    
    # Read tokens
    file_content = io.BytesIO(await token_file.read())
    tokens = [line.strip() for line in file_content.read().decode('utf-8').splitlines() if line.strip()]
    
    if not tokens:
        await interaction.followup.send('No tokens found in the file.')
        return
    
    # Check each token
    async def check_token(t):
        http = HTTPClient(token=t)
        try:
            user = await http.get_current_user()
            return str(user)
        except:
            return None
        finally:
            http.close()
    
    results = await asyncio.gather(*[check_token(t) for t in tokens], return_exceptions=True)
    valid_users = [r for r in results if r and isinstance(r, str)]
    
    if valid_users:
        msg = 'Valid accounts:\n' + '\n'.join(valid_users)
        if len(msg) > 1900:
            msg = f'{len(valid_users)} valid accounts found (too many to list).'
    else:
        msg = 'No valid tokens found.'
    
    await interaction.followup.send(msg)

# /tokeninfo command
@bot.tree.command(name='tokeninfo', description='Gets info about each token (username and servers)')
@app_commands.describe(
    token_file='The txt file with tokens (one per line)'
)
async def tokeninfo_cmd(interaction: discord.Interaction, token_file: discord.Attachment):
    await interaction.response.defer(ephemeral=True)
    
    # Read tokens
    file_content = io.BytesIO(await token_file.read())
    tokens = [line.strip() for line in file_content.read().decode('utf-8').splitlines() if line.strip()]
    
    if not tokens:
        await interaction.followup.send('No tokens found in the file.')
        return
    
    # Get info for each token
    async def get_token_info(t):
        http = HTTPClient(token=t)
        try:
            user = await http.get_current_user()
            guilds_data = await http.user_guilds()
            gnames = ', '.join(g['name'] for g in guilds_data)
            return f"**{str(user)}**: {gnames if gnames else 'No servers'}"
        except:
            return None
        finally:
            http.close()
    
    results = await asyncio.gather(*[get_token_info(t) for t in tokens], return_exceptions=True)
    infos = [r for r in results if r and isinstance(r, str)]
    
    if infos:
        msg = '\n'.join(infos)
        if len(msg) > 1900:
            msg = f'{len(infos)} tokens with info (too much to display fully).'
    else:
        msg = 'No valid tokens found.'
    
    await interaction.followup.send(msg)

# /raid command
@bot.tree.command(name='raid', description='Starts an infinite raid cycle with the tokens')
@app_commands.describe(
    server_id='The ID of the server (not needed for sending, but for reference)',
    channel_id='The ID of the channel to spam',
    message_text='The base message text to send',
    include_symbols='Whether to include 3 random symbols per message',
    include_emojis='Whether to include 3 random emojis per message',
    disable_pings='Whether to disable pings in the message',
    token_file='The txt file with tokens (one per line)'
)
async def raid_cmd(interaction: discord.Interaction, server_id: str, channel_id: str, message_text: str, 
                   include_symbols: bool, include_emojis: bool, disable_pings: bool, token_file: discord.Attachment):
    await interaction.response.defer(ephemeral=True)
    
    # Read tokens
    file_content = io.BytesIO(await token_file.read())
    tokens = [line.strip() for line in file_content.read().decode('utf-8').splitlines() if line.strip()]
    
    if not tokens:
        await interaction.followup.send('No tokens found in the file.')
        return
    
    # Validate tokens
    async def validate_token(t):
        http = HTTPClient(token=t)
        try:
            user = await http.get_current_user()
            # Quick check if channel is accessible (optional, but helps)
            await http.get_channel(int(channel_id))
            return t
        except:
            return None
        finally:
            http.close()
    
    results = await asyncio.gather(*[validate_token(t) for t in tokens], return_exceptions=True)
    valid_tokens = [r for r in results if r and isinstance(r, str)]
    
    if not valid_tokens:
        await interaction.followup.send('No valid tokens found that can access the channel.')
        return
    
    symbols = string.punctuation
    
    # Spam cycle task
    async def spam_cycle():
        await asyncio.sleep(3.0)  # Initial 3-second delay
        cycle_index = 0
        while True:
            token = valid_tokens[cycle_index % len(valid_tokens)]
            
            http = HTTPClient(token=token)
            try:
                # Build message
                msg = message_text
                if disable_pings:
                    # Insert zero-width space after @ to disable pings
                    msg = re.sub(r'(@)', r'\1\u200b', msg)
                
                if include_symbols:
                    syms = ''.join(random.choice(symbols) for _ in range(3))
                    msg += f' {syms}'
                
                if include_emojis:
                    emjs = ''.join(random.choice(EMOJIS) for _ in range(3))
                    msg += f' {emjs}'
                
                # Send message
                await http.send_message(channel_id, content=msg)
                print(f'Sent message with token {token[:10]}...')
            except Exception as e:
                print(f'Failed to send with {token[:10]}...: {e}')
            finally:
                http.close()
            
            await asyncio.sleep(0.1)
            cycle_index += 1
    
    # Start the spam task in background
    spam_task = asyncio.create_task(spam_cycle())
    
    # Store task for potential stopping (basic; restart repl to stop)
    if not hasattr(raid_cmd, '_tasks'):
        raid_cmd._tasks = []
    raid_cmd._tasks.append(spam_task)
    
    await interaction.followup.send('Raid started! It will cycle infinitely through the accounts. Restart the Repl to stop.')

# Run the bot
if __name__ == '__main__':
    BOT_TOKEN = os.environ['BOT_TOKEN']  # From Replit Secrets
    bot.run(BOT_TOKEN)