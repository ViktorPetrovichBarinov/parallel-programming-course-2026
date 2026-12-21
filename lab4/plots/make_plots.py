#!/usr/bin/env python3
"""Строит графики пункта 7 лабораторной 4."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
FONT = "/usr/share/fonts/TTF/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"

# Среднее время трёх запусков, мс. seed=404, map-workers=4.
PARTITIONS = [1, 2, 4, 8]
LEVEL1_MS = [1142.4, 1367.1, 1566.8, 1700.8]
LEVEL2_MS = [466.1, 463.1, 465.9, 479.3]
SHUFFLE = [("Level 1", 33422), ("Level 2", 1200), ("Level 4", 1233)]

BG = (255, 255, 255)
INK = (28, 32, 38)
MUTED = (90, 98, 110)
GRID = (226, 230, 236)
AXIS = (70, 78, 90)
BLUE = (37, 99, 180)
GREEN = (22, 128, 92)
BARS = [(37, 99, 180), (22, 128, 92), (180, 92, 37)]


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def text_size(draw, text, fnt):
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def draw_centered(draw, xy, text, fnt, fill=INK):
    w, h = text_size(draw, text, fnt)
    draw.text((xy[0] - w / 2, xy[1] - h / 2), text, font=fnt, fill=fill)


def save_scalability():
    width, height = 1100, 680
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    title = font(26, bold=True)
    label = font(16)
    small = font(14)
    tick = font(13)

    draw_centered(draw, (width / 2, 36), "Время выполнения от числа партиций P", title)

    left, right, top, bottom = 100, 1040, 90, 560
    plot_w, plot_h = right - left, bottom - top
    y_max = 2000

    def x_of(p):
        return left + (PARTITIONS.index(p) + 0.5) * plot_w / len(PARTITIONS)

    def y_of(ms):
        return bottom - (ms / y_max) * plot_h

    for value in range(0, y_max + 1, 250):
        y = y_of(value)
        draw.line((left, y, right, y), fill=GRID, width=1)
        tw, th = text_size(draw, str(value), tick)
        draw.text((left - 12 - tw, y - th / 2), str(value), font=tick, fill=MUTED)

    draw.line((left, top, left, bottom), fill=AXIS, width=2)
    draw.line((left, bottom, right, bottom), fill=AXIS, width=2)

    for p in PARTITIONS:
        x = x_of(p)
        draw.line((x, bottom, x, bottom + 6), fill=AXIS, width=2)
        draw_centered(draw, (x, bottom + 24), str(p), tick, MUTED)

    def draw_series(values, color):
        points = [(x_of(p), y_of(v)) for p, v in zip(PARTITIONS, values)]
        draw.line(points, fill=color, width=3)
        for (x, y), value in zip(points, values):
            draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=color, outline=BG, width=2)
            draw_centered(draw, (x, y - 18), f"{value:.0f}", small, color)

    draw_series(LEVEL1_MS, BLUE)
    draw_series(LEVEL2_MS, GREEN)

    draw_centered(draw, ((left + right) / 2, 620), "Число партиций P", label)
    ylabel = "Время выполнения, мс"
    yw, yh = text_size(draw, ylabel, label)
    rotated = Image.new("RGBA", (yw + 4, yh + 4), (0, 0, 0, 0))
    ImageDraw.Draw(rotated).text((2, 2), ylabel, font=label, fill=INK)
    rotated = rotated.rotate(90, expand=True)
    img.paste(rotated, (28, int((top + bottom) / 2 - rotated.size[1] / 2)), rotated)

    legend_y = 648
    draw.line((360, legend_y, 400, legend_y), fill=BLUE, width=3)
    draw.ellipse((374, legend_y - 5, 386, legend_y + 7), fill=BLUE)
    draw.text((410, legend_y - 10), "Level 1", font=small, fill=INK)
    draw.line((520, legend_y, 560, legend_y), fill=GREEN, width=3)
    draw.ellipse((534, legend_y - 5, 546, legend_y + 7), fill=GREEN)
    draw.text((570, legend_y - 10), "Level 2", font=small, fill=INK)

    img.save(OUT / "graph1-scalability.png")


def save_shuffle():
    width, height = 1000, 640
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    title = font(24, bold=True)
    label = font(16)
    small = font(14)
    tick = font(13)

    draw_centered(draw, (width / 2, 36), "Количество записей в журнале shuffle", title)

    left, right, top, bottom = 110, 940, 90, 520
    plot_w, plot_h = right - left, bottom - top
    y_max = 40000

    def y_of(value):
        return bottom - (value / y_max) * plot_h

    for value in range(0, y_max + 1, 5000):
        y = y_of(value)
        draw.line((left, y, right, y), fill=GRID, width=1)
        text = f"{value:,}".replace(",", " ")
        tw, th = text_size(draw, text, tick)
        draw.text((left - 12 - tw, y - th / 2), text, font=tick, fill=MUTED)

    draw.line((left, top, left, bottom), fill=AXIS, width=2)
    draw.line((left, bottom, right, bottom), fill=AXIS, width=2)

    slot = plot_w / len(SHUFFLE)
    bar_w = 120
    for i, ((name, value), color) in enumerate(zip(SHUFFLE, BARS)):
        cx = left + (i + 0.5) * slot
        x0, x1 = cx - bar_w / 2, cx + bar_w / 2
        y = y_of(value)
        draw.rectangle((x0, y, x1, bottom), fill=color)
        label_text = f"{value:,}".replace(",", " ")
        draw_centered(draw, (cx, y - 16), label_text, small, INK)
        draw_centered(draw, (cx, bottom + 24), name, tick, MUTED)

    draw_centered(draw, ((left + right) / 2, 575), "Уровень задания", label)
    ylabel = "Число записей shuffle"
    yw, yh = text_size(draw, ylabel, label)
    rotated = Image.new("RGBA", (yw + 4, yh + 4), (0, 0, 0, 0))
    ImageDraw.Draw(rotated).text((2, 2), ylabel, font=label, fill=INK)
    rotated = rotated.rotate(90, expand=True)
    img.paste(rotated, (28, int((top + bottom) / 2 - rotated.size[1] / 2)), rotated)

    img.save(OUT / "graph2-shuffle.png")


if __name__ == "__main__":
    save_scalability()
    save_shuffle()
    print(OUT / "graph1-scalability.png")
    print(OUT / "graph2-shuffle.png")
