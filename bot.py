#bot.py
import os
import discord
from parser import parse_event
from calendar_api import create_calendar_event
import os
from dotenv import load_dotenv
import json
from datetime import datetime
from zoneinfo import ZoneInfo

load_dotenv()

MY_ID = int(os.getenv("DISCORD_USER_ID") or 0)

TOKEN = os.getenv("DISCORD_BOT_TOKEN")

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

@client.event
async def on_ready():
    print(f"Logged in as {client.user}")

def save_macros(text):
    """Saves 'macros kcal protein carbs' to macros.json."""
    parts = text.split()
    if len(parts) != 4:
        return  # empty message, nothing logged yet

    tz = ZoneInfo(os.getenv("TIMEZONE") or "UTC")
    data = {
        "kcal": float(parts[1]),
        "protein": float(parts[2]),
        "carbs": float(parts[3]),
        "time": datetime.now(tz).isoformat(),
    }
    with open("macros.json", "w") as f:
        json.dump(data, f)
    print("Saved macros:", data)

@client.event
async def on_message(message):
    if message.channel.name == "health" and message.webhook_id:
        save_macros(message.content)
        return
    
    if message.author.id != MY_ID:
        return
    
    if message.channel.name == "calendar":
        event = parse_event(message.content)

        if event is None:
            await message.channel.send("Sorry, I couldn't understand that.")
            return

        calendar_id = os.getenv("GOOGLE_CALENDAR_IDS")
        try:
            create_calendar_event(calendar_id, event)
        except Exception as e:
            print("Calendar error:", e)
            await message.channel.send("Couldn't save to calendar.")
            return
        
        await message.channel.send(f"Added: {event['title']} at {event['start']}")

if not TOKEN:
    raise ValueError("DISCORD_BOT_TOKEN is not set")

client.run(TOKEN)