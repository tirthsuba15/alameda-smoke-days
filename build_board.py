"""
Lays the printed slides out on a standard 36" x 48" tri-fold board.
Each slide prints at 11" x 8.5" (US Letter, landscape), so this is also the assembly map.
Writes slides/Trifold_Board.pdf (full size, 100 dpi) and slides/Trifold_Board.png (preview).
Run after build_slides.py:  python build_board.py
"""
import pymupdf
from PIL import Image, ImageDraw, ImageFont

DPI = 100
W, H = 48 * DPI, 36 * DPI                  # whole board
LEFT, CENTER = 12 * DPI, 24 * DPI          # panel widths (right = 12")
SW, SH = int(11 * DPI), int(11 * 7.5 / 13.333 * DPI)   # one 16:9 slide printed 11" wide on letter paper
GAP = int(1.0 * DPI)

src = pymupdf.open("slides/Smoke_Days_at_School_PRINT.pdf")
slides = []
for page in src:
    pix = page.get_pixmap(dpi=2 * DPI)   # render sharp, then shrink to 11" wide
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).resize((SW, SH), Image.LANCZOS)
    slides.append(img)

board = Image.new("RGB", (W, H), "white")
draw = ImageDraw.Draw(board)


def column(x0, width, numbers, top):
    """Stack slides (1-based numbers) in one column, centered in a panel."""
    x = x0 + (width - SW) // 2
    y = top
    for n in numbers:
        board.paste(slides[n - 1], (x, y))
        draw.rectangle([x, y, x + SW - 1, y + SH - 1], outline="#BBBBBB", width=2)
        y += SH + GAP


stack_h = 3 * SH + 2 * GAP
top = (H - stack_h) // 2

# Left panel: question, data, method
column(0, LEFT, [2, 3, 4], top)
# Center panel: title on top, then results 1-4 in a 2x2 grid
column(LEFT, CENTER, [1], top)
gx = LEFT + (CENTER - 2 * SW - GAP) // 2
for i, n in enumerate([5, 6, 7, 8]):
    x = gx + (i % 2) * (SW + GAP)
    y = top + SH + GAP + (i // 2) * (SH + GAP)
    board.paste(slides[n - 1], (x, y))
    draw.rectangle([x, y, x + SW - 1, y + SH - 1], outline="#BBBBBB", width=2)
# Right panel: limitations, conclusion (+QR)
column(LEFT + CENTER, LEFT, [9, 10], top + (SH + GAP) // 2)

# Fold lines
for fx in (LEFT, LEFT + CENTER):
    for y in range(0, H, 40):
        draw.line([fx, y, fx, y + 20], fill="#999999", width=3)

board.save("slides/Trifold_Board.pdf", resolution=DPI)
board.resize((W // 4, H // 4), Image.LANCZOS).save("slides/Trifold_Board.png")
print("Built slides/Trifold_Board.pdf (48x36 in) and slides/Trifold_Board.png")
