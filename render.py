# render.py
"""
Draws the 800x480 dashboard image.

design is temporary (I'll make a new one if I have energy), so currently the layout+design section is 100% AI
and then tested and tweaked by me on the real screen.
"""

import os
import re
import textwrap
from datetime import datetime, date
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

tz = ZoneInfo(os.getenv("TIMEZONE") or "UTC")


WEATHER_ICONS = {
    "Clear": {"day": "\uf00d", "night": "\uf02e"},
    "Clouds": {"day": "\uf002", "night": "\uf086"},
    "Rain": {"day": "\uf019", "night": "\uf019"},
    "Drizzle": {"day": "\uf01a", "night": "\uf01a"},
    "Thunderstorm": {"day": "\uf01e", "night": "\uf01e"},
    "Snow": {"day": "\uf01b", "night": "\uf01b"},
    "Mist": {"day": "\uf021", "night": "\uf021"},
    "Fog": {"day": "\uf021", "night": "\uf021"},
    "Haze": {"day": "\uf0b6", "night": "\uf0b6"},
}


def format_event_time(event):
    """Formats the event time for display."""
    start = event["start"]
    if "T" in start:
        return datetime.fromisoformat(start).strftime("%H:%M")
    return "All day"


def shorten_title(title, max_chars=25):
    """Shortens a title to fit the display, adding an ellipsis if necessary."""
    if len(title) > max_chars:
        return title[:max_chars - 1].rstrip() + "…"
    return title


def weather_icon(main, is_day):
    if is_day:
        return WEATHER_ICONS.get(main, WEATHER_ICONS["Clear"])["day"]
    return WEATHER_ICONS.get(main, WEATHER_ICONS["Clear"])["night"]


# visible area inside the frame (tested on my frame different for everyone)
SAFE_X, SAFE_Y = 75, 8
SAFE_W, SAFE_H = 667, 414




# AI layout + design (possible redesign in future)

BLACK, WHITE, RED = (0, 0, 0), (255, 255, 255), (200, 16, 46)
DIVIDER_X, RIGHT_X = 420, 438
DEADLINE_WORDS = ["due", "deadline", "palautus", "submission", "closes"]


def font(size, weight=500):
    """Inter is a variable font, so one file gives every weight."""
    f = ImageFont.truetype("fonts/Inter.ttf", size)
    f.set_variation_by_axes([min(max(size, 14), 32), weight])
    return f


def icon_font(size):
    return ImageFont.truetype("fonts/weathericons.ttf", size)


def to_time(s):
    """ISO string -> datetime, all-day string -> date."""
    return datetime.fromisoformat(s).astimezone(tz) if "T" in s else date.fromisoformat(s)


def day_of(e):
    t = to_time(e["start"])
    return t.date() if isinstance(t, datetime) else t


def is_deadline(e):
    zero_length = "T" in e["start"] and e["start"] == e["end"]  # how moodle exports due dates
    return zero_length or any(w in e["title"].lower() for w in DEADLINE_WORDS)


def clean_title(title):
    """'ABC.12, Course name, Lecture 1.1.–1.2. - ...' -> 'ABC.12 Course name'"""
    title = re.sub(r"\s\d{1,2}\.\d{1,2}\.?[–-].*$", "", title.split(" - ")[0])
    parts = title.split(", ")
    if len(parts) >= 2 and re.match(r"^[A-Z]+\.[A-Z0-9.]+$", parts[0]):
        return parts[0] + " " + parts[1]
    return title


def details(e):
    """'14:00–16:00 · Room 101'"""
    text = format_event_time(e)
    if "T" in e["end"] and e["end"] != e["start"]:
        text += "–" + datetime.fromisoformat(e["end"]).strftime("%H:%M")
    place = (e.get("location") or "").replace("TAU ", "").split(" (")[0]
    return text + (f" · {place}" if place else "")


def draw_header(d, now, weather):
    d.text((0, 2), now.strftime("%A %-d %B").upper(), font=font(15, 800), fill=BLACK)
    d.text((250, 4), f"Sunrise {weather['sunrise']} · Sunset {weather['sunset']}", font=font(13, 600), fill=BLACK)
    updated = f"Updated {now.strftime('%H:%M')}"
    d.text((SAFE_W - d.textlength(updated, font=font(13, 600)), 4), updated, font=font(13, 600), fill=BLACK)
    d.line([(0, 26), (SAFE_W, 26)], fill=BLACK, width=2)


def draw_agenda(d, now, today, tomorrow, y, bottom):
    now_event, remaining = None, []
    for e in today:
        if "T" in e["start"] and to_time(e["end"]) <= now:
            continue  # already over
        if "T" in e["start"] and to_time(e["start"]) <= now and not now_event:
            now_event = e
        else:
            remaining.append(e)

    def block(label, e, big, color=BLACK):
        nonlocal y
        d.text((0, y), label, font=font(12, 800), fill=color)
        title = shorten_title(clean_title(e["title"]), 26 if big else 38)
        d.text((0, y + 17), title, font=font(26 if big else 18, 800 if big else 700), fill=BLACK)
        d.text((0, y + (50 if big else 41)), shorten_title(details(e), 48), font=font(14), fill=BLACK)
        y += 74 if big else 63

    def rows(label, events):
        nonlocal y
        for i, e in enumerate(events):
            if y + 20 > bottom:
                return
            d.text((0, y + 2), label if i == 0 else "", font=font(12, 800), fill=BLACK)
            d.text((92, y), format_event_time(e), font=font(15, 700), fill=BLACK)
            d.text((150, y), shorten_title(clean_title(e["title"]), 30), font=font(15), fill=BLACK)
            y += 21

    def dashed():
        nonlocal y
        for x in range(0, DIVIDER_X - 16, 10):
            d.line([(x, y), (x + 5, y)], fill=BLACK, width=2)
        y += 10

    if now_event or remaining:
        if now_event:
            block("NOW", now_event, big=False, color=RED)
            dashed()
        if remaining:
            block("NEXT", remaining[0], big=True)
            rows("LATER", remaining[1:3])
        rows("TOMORROW", tomorrow[:2])
    else:  # evening or empty day
        d.text((0, y), "DONE FOR TODAY" if today else "TODAY", font=font(12, 800), fill=BLACK)
        msg = f"{len(today)} events today" if today else "Nothing scheduled"
        d.text((0, y + 17), msg, font=font(18, 700), fill=BLACK)
        y += 45
        dashed()
        if tomorrow:
            block("FIRST TOMORROW", tomorrow[0], big=True)
            rows("THEN", tomorrow[1:3])
        else:
            d.text((0, y), "Tomorrow is free too", font=font(15, 700), fill=BLACK)


def draw_weather(d, w, y):
    x = RIGHT_X
    temp = f"{round(w['temp'])}°"
    d.text((x, y - 4), weather_icon(w["main"], w["is_day"]), font=icon_font(36), fill=BLACK)
    d.text((x + 50, y - 6), temp, font=font(38, 800), fill=BLACK)
    tx = x + 58 + d.textlength(temp, font=font(38, 800))
    d.text((tx, y), w["condition"].capitalize()[:16], font=font(14, 700), fill=BLACK)
    hl = f"H {round(w['high'])}°  L {round(w['low'])}°  "
    d.text((tx, y + 19), hl, font=font(13, 600), fill=BLACK)
    if w["pop"] >= 30:
        color = RED if w["pop"] >= 50 else BLACK
        d.text((tx + d.textlength(hl, font=font(13, 600)), y + 19), f"{w['pop']}%", font=font(13, 800), fill=color)

    # next 12 hours
    y += 50
    d.line([(x, y), (SAFE_W, y)], fill=BLACK, width=1)
    col = (SAFE_W - x) / 4
    for i, s in enumerate(w["hours"][:4]):
        cx = x + col * i + col / 2
        hour = datetime.fromtimestamp(s["dt"], tz).strftime("%H")
        icon = weather_icon(s["weather"][0]["main"], s["weather"][0]["icon"].endswith("d"))
        for text, f, dy in [(hour, font(12, 600), 6), (icon, icon_font(18), 22), (f"{round(s['main']['temp'])}°", font(14, 700), 50)]:
            d.text((cx - d.textlength(text, font=f) / 2, y + dy), text, font=f, fill=BLACK)

    # next days
    y += 72
    d.line([(x, y), (SAFE_W, y)], fill=BLACK, width=1)
    for s in w["days"][:3]:
        y += 6
        main, t = s["weather"][0]["main"], f"{round(s['main']['temp'])}°"
        d.text((x, y), datetime.fromtimestamp(s["dt"], tz).strftime("%a"), font=font(14, 700), fill=BLACK)
        d.text((x + 40, y - 1), weather_icon(main, True), font=icon_font(14), fill=BLACK)
        d.text((x + 70, y), main, font=font(13, 600), fill=BLACK)
        d.text((SAFE_W - d.textlength(t, font=font(14, 700)), y), t, font=font(14, 700), fill=BLACK)
        y += 14


def draw_status(d, now, deadlines, macros, y):
    mid = 300
    d.line([(0, y - 8), (SAFE_W, y - 8)], fill=BLACK, width=2)
    d.line([(mid, y - 2), (mid, y + 22)], fill=BLACK, width=1)

    # nearest deadline, red badge if within 2 days
    d.text((0, y + 4), "DUE", font=font(12, 800), fill=RED if deadlines else BLACK)
    if not deadlines:
        d.text((36, y + 2), "Nothing due this week", font=font(14, 600), fill=BLACK)
    else:
        days = (day_of(deadlines[0]) - now.date()).days
        badge = "today" if days == 0 else f"{days}d"
        bw = d.textlength(badge, font=font(12, 800)) + 10
        urgent = days <= 2
        d.rectangle([36, y + 2, 36 + bw, y + 20], fill=RED if urgent else WHITE, outline=RED if urgent else BLACK, width=2)
        d.text((41, y + 4), badge, font=font(12, 800), fill=WHITE if urgent else BLACK)
        title = shorten_title(clean_title(deadlines[0]["title"]), 24)
        more = f"  +{len(deadlines) - 1}" if len(deadlines) > 1 else ""
        d.text((42 + bw, y + 2), title + more, font=font(14, 700), fill=BLACK)

    # food, progress bars against targets
    x = mid + 14
    if not macros:
        d.text((x, y + 4), "FOOD", font=font(12, 800), fill=BLACK)
        d.text((x + 46, y + 2), "Nothing logged yet today", font=font(14, 600), fill=BLACK)
        return
    cell = (SAFE_W - x) / 3
    for i, name in enumerate(["kcal", "protein", "carbs"]):
        value = macros[name]
        target = float(os.getenv(f"TARGET_{name.upper()}") or {"kcal": 2900, "protein": 160, "carbs": 360}[name])
        pct = min(value / target, 1)
        color = RED if name == "protein" and now.hour >= 18 and pct < 0.8 else BLACK  # behind late in day
        cx = x + cell * i
        num = str(round(value))
        d.text((cx, y - 2), num, font=font(14, 700), fill=color)
        d.text((cx + d.textlength(num, font=font(14, 700)) + 3, y), f"/{round(target)} {name}", font=font(11, 600), fill=BLACK)
        d.rectangle([cx, y + 16, cx + cell - 10, y + 24], outline=BLACK, width=2)
        d.rectangle([cx, y + 16, cx + (cell - 10) * pct, y + 24], fill=color)


def render_frame(weather, events, brief, macros=None):
    """Draws the dashboard. events = the next 7 days from all calendars."""
    now = datetime.now(tz)
    agenda = [e for e in events if not is_deadline(e)]
    today = [e for e in agenda if day_of(e) == now.date()]
    tomorrow = [e for e in agenda if (day_of(e) - now.date()).days == 1]
    deadlines = []
    for e in events:
        if is_deadline(e) and day_of(e) >= now.date():
            if "T" in e["end"] and to_time(e["end"]) < now:
                continue  # passed earlier today
            deadlines.append(e)

    canvas = Image.new("RGB", (SAFE_W, SAFE_H), WHITE)
    d = ImageDraw.Draw(canvas)
    d.fontmode = "1"  # pure black/red pixels, no grey edges on e-paper

    draw_header(d, now, weather)
    draw_agenda(d, now, today, tomorrow, 38, 262)
    d.line([(DIVIDER_X, 38), (DIVIDER_X, 256)], fill=BLACK, width=2)
    draw_weather(d, weather, 42)
    draw_status(d, now, deadlines, macros, 276)

    # brief (wrapping like my old version, max 3 lines)
    d.line([(0, 316), (SAFE_W, 316)], fill=BLACK, width=2)
    for i, line in enumerate(textwrap.wrap(brief or "", width=76)[:4]):
        d.text((0, 324 + i * 22), line, font=font(17), fill=BLACK)

    # paste into the visible part of the full screen
    img = Image.new("RGB", (800, 480), WHITE)
    img.paste(canvas, (SAFE_X, SAFE_Y))
    return img