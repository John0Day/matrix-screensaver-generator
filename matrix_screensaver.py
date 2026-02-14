import numpy as np
from moviepy import VideoClip
from PIL import Image, ImageDraw, ImageFont
import os
import random
import string

# === Einstellungen ===
W, H = 1920, 1080          # Full HD
DURATION = 30              # Sekunden
FPS = 30                   # Bildrate
FONT_SIZE = 18             # Größe der Matrix-Zeichen
SPEED = 160                # Basisgeschwindigkeit pro Sekunde
SPEED_VARIATION = 0.6      # +/- Anteil der Basisgeschwindigkeit
STREAM_MIN_LENGTH = 12     # minimale Anzahl Zeichen pro Stream
STREAM_MAX_LENGTH = 34     # maximale Anzahl Zeichen pro Stream
STREAMS_PER_COLUMN = 3     # Anzahl unabhängiger Streams pro Spalte
PAUSE_PROBABILITY = 0.35   # Anteil der Streams mit kurzer Pause vor Start
PAUSE_RANGE = (0.2, 1.5)   # Dauer einer Pause in Sekunden
FLICKER_PROBABILITY = 0.04 # Wahrscheinlichkeit, dass ein Zeichen leicht flackert
TAIL_FADE_POWER = 2.2      # bestimmt Intensität der Ausblendung
COLUMNS = W // FONT_SIZE
ROWS = H // FONT_SIZE
OUTPUT = os.path.expanduser("~/Desktop/matrix_screensaver.mp4")

# === Zeichensatz (Katakana + ASCII + Zahlen) ===
katakana = [chr(code) for code in range(0x30A0, 0x30FF)]
charset = list(string.ascii_letters + string.digits) + katakana

# === Schriftart ===
try:
    font = ImageFont.truetype("Menlo.ttc", FONT_SIZE)
except:
    font = ImageFont.load_default()

def random_char():
    return random.choice(charset)


def create_stream(x):
    length = random.randint(STREAM_MIN_LENGTH, STREAM_MAX_LENGTH)
    speed = SPEED * random.uniform(1 - SPEED_VARIATION, 1 + SPEED_VARIATION)
    head_y = random.uniform(-H, H)
    return {
        "x": x,
        "length": length,
        "speed": speed,
        "y": head_y,
        "cell_index": int(head_y // FONT_SIZE),
        "chars": [random_char() for _ in range(length)],
        "pause": random.uniform(*PAUSE_RANGE) if random.random() < PAUSE_PROBABILITY else 0.0,
        "last_t": 0.0,
    }


def reset_stream(stream, current_t):
    length = random.randint(STREAM_MIN_LENGTH, STREAM_MAX_LENGTH)
    stream["length"] = length
    stream["speed"] = SPEED * random.uniform(1 - SPEED_VARIATION, 1 + SPEED_VARIATION)
    stream["y"] = random.uniform(-H, -FONT_SIZE)
    stream["cell_index"] = int(stream["y"] // FONT_SIZE)
    stream["chars"] = [random_char() for _ in range(length)]
    stream["pause"] = random.uniform(*PAUSE_RANGE) if random.random() < PAUSE_PROBABILITY else 0.0
    stream["last_t"] = current_t


# === Streams vorbereiten (individuelle Geschwindigkeit & Länge) ===
streams = [
    create_stream(col_idx * FONT_SIZE)
    for col_idx in range(COLUMNS)
    for _ in range(STREAMS_PER_COLUMN)
]

def make_frame(t):
    """Erzeugt ein einzelnes Frame für den gegebenen Zeitpunkt t."""
    img = Image.new("RGB", (W, H), (0, 0, 0))
    draw = ImageDraw.Draw(img)

    for stream in streams:
        last_t = stream.get("last_t", t)
        dt = max(0.0, t - last_t)
        stream["last_t"] = t

        if stream["pause"] > 0:
            stream["pause"] = max(0.0, stream["pause"] - dt)
            if stream["pause"] > 0:
                continue

        stream["y"] += stream["speed"] * dt
        length = stream["length"]
        current_cell = int(stream["y"] // FONT_SIZE)
        steps = current_cell - stream["cell_index"]
        if steps > 0:
            for _ in range(steps):
                stream["chars"].pop(0)
                stream["chars"].append(random_char())
            stream["cell_index"] = current_cell

        # leichtes Flackern einzelner Zeichen für mehr Variation
        for idx in range(len(stream["chars"]) - 1):
            if random.random() < FLICKER_PROBABILITY:
                stream["chars"][idx] = random_char()

        for j, char in enumerate(stream["chars"]):
            y = stream["y"] - (length - 1 - j) * FONT_SIZE
            if y < 0 or y >= H:
                continue

            progress = (j + 1) / length  # 0 -> Tail, 1 -> Head
            tail_fade = progress ** TAIL_FADE_POWER
            green_value = int(70 + 185 * tail_fade)
            if j == length - 1:
                color = (180, 255, 200)  # heller Kopf
            else:
                color = (0, min(255, green_value), 0)
            draw.text((stream["x"], y), char, font=font, fill=color)

        if stream["y"] - (length - 1) * FONT_SIZE > H + FONT_SIZE:
            reset_stream(stream, t)

    return np.array(img)

print("🎬 Rendering Matrix Screensaver... das dauert ca. 1–2 Minuten.")
clip = VideoClip(make_frame, duration=DURATION)
clip.write_videofile(OUTPUT, fps=FPS, codec='libx264', audio=False)
print(f"✅ Fertig! Datei gespeichert unter: {OUTPUT}")
