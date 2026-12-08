"""Render docs/demo.gif from the demo review and the recorded benchmark numbers."""

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 675
MONO = "/System/Library/Fonts/Menlo.ttc"


def frame(blocks):
    image = Image.new("RGB", (W, H), "#0d1117")
    draw = ImageDraw.Draw(image)
    y = 48
    for text, colour, size in blocks:
        draw.text((56, y), text, fill=colour, font=ImageFont.truetype(MONO, size))
        y += int(size * 1.7)
    return image


W_, G, R, Y, D = "#e6edf3", "#3fb950", "#ff7b72", "#d29922", "#8b949e"
title = [("PR Review Agent", W_, 34), ("", D, 12)]
diff = title + [
    ("examples/search.py", D, 22),
    ("5 + return db.execute(f\"... LIKE '%{term}%'\")", G, 22),
    ("9 + handle = open(path, \"w\")", G, 22),
]
review = diff + [
    ("", D, 18),
    ("high    line 5: SQL injection, term is formatted into the query", R, 21),
    ("medium  line 9: the file is never closed", Y, 21),
]
results = title + [
    ("But are the comments any good? 30 benchmark diffs", W_, 24),
    ("", D, 18),
    ("model / strategy        bugs   precision  noise", D, 22),
    ("3.5-flash-lite plain    17/20     77%     0.20", W_, 22),
    ("3.5-flash-lite verify   18/20     86%     0.10", G, 22),
    ("3.1-flash-lite plain    18/20     55%     1.00", R, 22),
    ("3.1-flash-lite verify   19/20     86%     0.20", G, 22),
    ("", D, 18),
    ("noise = comments per clean diff", D, 18),
]
frames = [frame(diff), frame(review), frame(results)]
frames[0].save("docs/demo.gif", save_all=True, append_images=frames[1:], duration=[2000, 3500, 6000], loop=0)
frames[2].save("out/card.jpg", quality=90)
