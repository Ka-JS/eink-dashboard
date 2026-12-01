# main.py
import os
from dotenv import load_dotenv
load_dotenv()

import json
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from weather import get_weather
from calendar_api import get_calendar_events
from render import render_frame
from brief import generate_brief



timezone_name = os.getenv("TIMEZONE") or "UTC"

tz = ZoneInfo(timezone_name)
now = datetime.now(tz)
start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
end_of_day = start_of_day + timedelta(days=7)
today = now.strftime("%Y-%m-%d")

weather = get_weather()

calendar_ids_string = os.getenv("GOOGLE_CALENDAR_IDS") or ""

events = get_calendar_events(
    calendar_id=calendar_ids_string,
    start_of_day=start_of_day,
    end_of_day=end_of_day
)
today_events = [e for e in events if e["start"].startswith(today)] #only today

macros = None
if os.path.exists("macros.json"):
    with open("macros.json") as f:
        data = json.load(f)
    if data["time"].startswith(today):
        macros = data

if os.path.exists("brief.txt") and open("brief.txt").read().startswith(today):
    brief = open("brief.txt").read()[11:] #skip date line
else:
    brief = generate_brief(weather, today_events)
    open("brief.txt", "w").write(today + "\n" + brief)

frame = render_frame(weather, events, brief, macros)

print("Weather:", weather["condition"], "with a temperature of", weather["temp"], "°C")
print("Brief:", brief)
if not today_events:
    print("No events today.")
else:
    for event in today_events:
        print(event["start"], "-", event["title"])


frame.save("test.png")

try:
    from display import show
    show(frame)  #pi only
except ImportError:
    print("No display, saved test.png")