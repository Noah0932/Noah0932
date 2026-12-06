#!/usr/bin/env python3
"""
Minecraft-themed dual-mode (Overworld Night / Overworld Day) SVG generator
for Noah0932's GitHub Profile README.

Zero third-party dependencies (pure Python 3 standard library).
Can run locally or inside GitHub Actions with GITHUB_TOKEN.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import random
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "Noah0932"
EXCLUDED_LANG_REPOS = {f"{USERNAME}.github.io".lower(), USERNAME.lower()}
PER_REPO_LANG_CAP = 350_000  # Avoid single bundled dist file eclipsing real source repos

FONT_MONO = (
    "'JetBrains Mono', 'Cascadia Code', 'SFMono-Regular', Consolas, "
    "'Source Han Mono SC', 'Noto Sans Mono CJK SC', 'DejaVu Sans Mono', ui-monospace, monospace"
)
FONT_SANS = (
    "'SF Pro Text', -apple-system, BlinkMacSystemFont, 'Segoe UI', "
    "'PingFang SC', 'Source Han Sans SC', 'Microsoft YaHei', 'DejaVu Sans', sans-serif"
)

# 5x7 crisp pixel bitmap font for unmistakable Minecraft headings & numbers
PIXEL_FONT: dict[str, list[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00", "00", "00", "00", "00", "11", "11"],
    "!": ["1", "1", "1", "1", "1", "0", "1"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    ":": ["00", "11", "11", "00", "11", "11", "00"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
}

# Hand-crafted Minecraft pixel sprites (each char maps to palette key; '.' is transparent)
SPRITE_PICKAXE = [
    "......oooo......",
    "....ooDDDDoo....",
    "...oDDllllDDo...",
    "..oDlDDDDDDllo..",
    "..oDDo....oDDo..",
    "..oo....ooDDDo..",
    ".......oSSoDDo..",
    "......oSSo.oDo..",
    ".....oSSo...oo..",
    "....oSSo........",
    "...oSSo.........",
    "..oSSo..........",
    ".oSSo...........",
    ".oSo............",
    "..o.............",
    "................",
]

SPRITE_STAR = [
    ".......oo.......",
    "......oYYo......",
    "......oLLo......",
    ".....oYLYYo.....",
    ".ooooYLLLLYo0oo.",
    "oYYYYLLLLLLYYYYo",
    ".oGGYYLLLLYYGGo.",
    "..ooGGYLLYGGoo..",
    "....oGYLLYGo....",
    "...oGYYLLYYGo...",
    "...oGYGooGYGo...",
    "..oGGoo..ooGGo..",
    "..ooo......ooo..",
    "................",
    "................",
    "................",
]

SPRITE_EMERALD = [
    ".....oooooo.....",
    "....oEEEEEEo....",
    "...oEllllEEEo...",
    "..oElEEEEEdEEo..",
    "..oElEllllEdEo..",
    "..oElElEEEdEEo..",
    "..oElElEEdEdEo..",
    "..oEEElEEdEdEo..",
    "..oEEEEdddEdEo..",
    "..oEEdEdddddEo..",
    "...oEEdddddEo...",
    "....oEdddddEo...",
    ".....oEdddEo....",
    "......ooooo.....",
    "................",
    "................",
]

SPRITE_REDSTONE = [
    ".......oo.......",
    ".....ooRRo......",
    "....oRRllRo.....",
    "...oRRlRRRRo....",
    "..oRRRllRRRRo...",
    ".oRRdRRRRRRdRo..",
    ".oRddRRllRRddo..",
    "oRRdRRRRRRRdRRo.",
    "oRRddRRRRRddRRo.",
    ".oRRdddRRdddRo..",
    "..ooRRddddRRo...",
    "....ooRRRRoo....",
    "......oooo......",
    "................",
    "................",
    "................",
]

SPRITE_BOOK = [
    "....oooooooo....",
    "...oPPllllPPo...",
    "..oPPlPPPPdPPo..",
    "..oPPPGPPPGPPo..",
    "..oPPGGGGGGPPo..",
    "..oPPPGPPPGPPo..",
    "..oPPdPPPPddPo..",
    "..oPPdPPPPddPo..",
    "..oPddPPPPddPo..",
    "..oWddddddddWo..",
    "..oWWWWWWWWWWo..",
    "...oWWWWWWWWo...",
    "....oooooooo....",
    "................",
    "................",
    "................",
]

SPRITE_HEART = [
    ".oo...oo.",
    "oRRo.oRRo",
    "oWLRoRRRo",
    "oRRRRRRRo",
    "oRRRRRRdo",
    ".oRRRRdo.",
    "..oRRdo..",
    "...odo...",
    "....o....",
]

SPRITE_ARMOR = [
    ".oo...oo.",
    "oDDo.oDDo",
    "oLDDoDDDo",
    "oDDDDDDDo",
    "oDDDDDDdo",
    ".oDDDDdo.",
    ".oDDDDdo.",
    "..oDDdo..",
    "...ooo...",
]

# Developer voxel character portrait (14x14) with symmetric classic Minecraft eyes
SPRITE_AVATAR = [
    "....oooooo....",
    "...oHHHHHHo...",
    "..oHHHHHHHHo..",
    ".oCHHHHHHHHCo.",
    ".oCHSSSSSSHCo.",
    ".oCSSSSSSSSCo.",
    ".oCSWESSEWSCo.",
    "..oSSSSSSSSo..",
    "...oSSMMSSo...",
    "....oSSSSo....",
    "..ooGGGGGGoo..",
    ".oGGDDDDDDGGo.",
    ".oGGDDDDDDGGo.",
    ".oooooooooooo.",
]

# 16x16 Minecraft-styled Hotbar Tech Icons
HOTBAR_SPRITES: dict[str, tuple[list[str], dict[str, str]]] = {
    "Rust": (
        [
            "......oooo......",
            ".....oCCCCo.....",
            "..oooCCllCCooo..",
            ".oCCllCCCCllCCo.",
            ".oClCCooooCClCo.",
            "..oCCo....oCCo..",
            "ooCCo.oOOo.oCCoo",
            "oCClo.oOlo.oCCCo",
            "oCClo.oOOo.oCCCo",
            "ooCCo..oo..oCCoo",
            "..oCCo....oCCo..",
            ".oCdCCooooCCdCo.",
            ".oCCddCCCCddCCo.",
            "..oooCCddCCooo..",
            ".....oCCCCo.....",
            "......oooo......",
        ],
        {"o": "#1a110d", "C": "#d96b38", "l": "#f59d6c", "d": "#9c4119", "O": "#fbbf24"},
    ),
    "Python": (
        [
            ".....oooooo.....",
            "....oBBBBBBoo...",
            "...oBWWBBBBBB...",
            "...oBWWBBBBBBo..",
            "...oBBBBBBBBBo..",
            ".oooBBBBBBBooo..",
            "oBBBBBBBBBYYYYo.",
            "oBBBBBBBBYYYYYYo",
            "oBBBBBBYYYYYYYYo",
            ".oBBBBYYYYYYYYYo",
            "..oooYYYYYYYooo.",
            "..oYYYYYYYYYo...",
            "..oYYYYYYWWYo...",
            "...oYYYYYWWYo...",
            "....ooYYYYYYo...",
            "......oooooo....",
        ],
        {"o": "#101622", "B": "#3b82f6", "Y": "#facc15", "W": "#ffffff"},
    ),
    "TypeScript": (
        [
            "................",
            "..oooooooooooo..",
            ".oBBBBllllBBBBo.",
            ".oBBBBBBBBBBBBo.",
            ".oBBBBBBBBBBBBo.",
            ".oBWWWWBWWWWBBo.",
            ".oBBWBBBWWBBBBo.",
            ".oBBWBBBBWWBBBo.",
            ".oBBWBBBBBBWBBo.",
            ".oBBWBBBWWWWBBo.",
            ".oBBWBBBBBBBBBo.",
            ".oBBddddddddddo.",
            ".oBBBBBBBBBBBBo.",
            "..oooooooooooo..",
            "................",
            "................",
        ],
        {"o": "#0d1b2e", "B": "#3178c6", "l": "#60a5fa", "d": "#1d4ed8", "W": "#f8fafc"},
    ),
    "Java": (
        [
            ".....o....o.....",
            "....oS...oS.....",
            ".....oS...o.....",
            "....oS...oS.....",
            "................",
            "..oooooooooo....",
            ".oCCllllCCCCooo.",
            ".oCCAAAAAAAAoCo.",
            ".oCCAAAAAAAAoCo.",
            ".oCCAAAAAAAAoCo.",
            ".oCCddddddddooo.",
            "..oCCCCCCCCo....",
            "...oooooooo.....",
            ".oooooooooooo...",
            "..oCCCCCCCCo....",
            "...oooooooo.....",
        ],
        {"o": "#1b1410", "C": "#e2e8f0", "l": "#ffffff", "d": "#94a3b8", "A": "#ea580c", "S": "#f97316"},
    ),
    "Go": (
        [
            "................",
            "....oooooooo....",
            "..ooCCllllCCoo..",
            ".oCClCCCCCCCCCo.",
            ".oCCWWCCWWCCCCo.",
            ".oCCWKCCWKCCCCo.",
            ".oCCCCCCCCCCCCo.",
            "oCCCCWWWWCCCCCCo",
            "oCCCWWKKWWCCCCCo",
            ".oCCCCWWCCCCCCo.",
            ".oCCddddddddCCo.",
            "..oCCCCCCCCCCo..",
            "...ooCCCCCCoo...",
            ".....oooooo.....",
            "................",
            "................",
        ],
        {"o": "#09212c", "C": "#00add8", "l": "#67e8f9", "d": "#0284c7", "W": "#ffffff", "K": "#111827"},
    ),
    "Linux": (
        [
            ".....oooooo.....",
            "....oKKKKKKo....",
            "...oKKllllKKo...",
            "...oKWWKKWWKo...",
            "...oKWKYYKWKo...",
            "...oKKYYYYKKo...",
            "..oKKKWWWWKKKo..",
            "..oKKWWWWWWKKo..",
            ".oKKWWWWWWWWKKo.",
            ".oKKWWWWWWWWKKo.",
            "..oKKWWWWWWKKo..",
            "..oYYKWWWWKYYo..",
            ".oYYYYKKKKYYYYo.",
            ".oYYYYo..oYYYYo.",
            "..oooo....oooo..",
            "................",
        ],
        {"o": "#0b0f17", "K": "#272e3b", "l": "#4b5563", "W": "#f8fafc", "Y": "#f59e0b"},
    ),
    "AI Agent": (
        [
            ".oooooooooooooo.",
            "oTTllTTTTTTllTTo",
            "oTlTTTTTTTTTTlTo",
            "oTTToooooooTTTTo",
            "oTTToCCPPCCoTTTo",
            "oTTToCGGGGCoTTTo",
            "oTTToPGWWGPoTTTo",
            "oTTToPGWWGPoTTTo",
            "oTTToCGGGGCoTTTo",
            "oTTToCCPPCCoTTTo",
            "oTTToooooooTTTTo",
            "oTTddddddddddTTo",
            "oTdTTTTTTTTTTdTo",
            "oTTddTTTTTTddTTo",
            ".oooooooooooooo.",
            "................",
        ],
        {
            "o": "#1c120d",
            "T": "#c67f53",
            "l": "#eab388",
            "d": "#8e5130",
            "C": "#38bdf8",
            "P": "#c084fc",
            "G": "#4ade80",
            "W": "#ffffff",
        },
    ),
    "Cloudflare": (
        [
            "................",
            "......oooo......",
            "....ooOOlloo....",
            "...oOOllllOOo...",
            "..oOOlOOOOOOOo..",
            ".ooOOOOOOOOOOoo.",
            "oOOlOOOOOYYYYOOo",
            "oOOOOOOOOYYOOOOo",
            "oOOOOOOOYYYYOOOo",
            "oOOOOOOddYYddOOo",
            ".oOOOOddddddddo.",
            "..oooooooooooo..",
            "................",
            "................",
            "................",
            "................",
        ],
        {"o": "#271408", "O": "#f97316", "l": "#fdba74", "d": "#c2410c", "Y": "#fef08a"},
    ),
    "Docker": (
        [
            "................",
            ".......oo.......",
            "....ooBBoBBoo...",
            "....oBBoBBoBo...",
            "..ooBBoBBoBBo...",
            "..oBBoBBoBBoo.oo",
            ".oooooooooooo.oB",
            "oBBllllBBBBBBooB",
            "oBBBBBBBBBBBBBB.",
            "oBBWBBBBBBBBBB..",
            "oBBBBBBBBBBBB...",
            ".oBBddddddddo...",
            "..ooBBBBBBoo....",
            "....oooooo......",
            "................",
            "................",
        ],
        {"o": "#0a1d36", "B": "#2596be", "l": "#7dd3fc", "d": "#0369a1", "W": "#ffffff"},
    ),
}

LANG_ORE_COLORS: dict[str, tuple[str, str]] = {
    "Rust": ("#e06c40", "#f6a57a"),
    "JavaScript": ("#eab308", "#fde047"),
    "TypeScript": ("#3b82f6", "#93c5fd"),
    "Python": ("#22c55e", "#86efac"),
    "Java": ("#f97316", "#fdba74"),
    "Go": ("#06b6d4", "#67e8f9"),
    "HTML": ("#ef4444", "#fca5a5"),
    "CSS": ("#a855f7", "#d8b4fe"),
    "Shell": ("#10b981", "#6ee7b7"),
    "Ruby": ("#f43f5e", "#fda4af"),
    "C": ("#64748b", "#cbd5e1"),
    "C++": ("#ec4899", "#f9a8d4"),
    "Vue": ("#10b981", "#6ee7b7"),
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def render_sprite(
    matrix: list[str],
    palette: dict[str, str],
    x: float,
    y: float,
    px: int = 2,
    extra_cls: str = "",
) -> str:
    """Render a pixel art matrix into crisp SVG <rect> elements, merging horizontal runs."""
    cls_attr = f' class="{extra_cls}"' if extra_cls else ""
    parts = [f'<g shape-rendering="crispEdges"{cls_attr}>']
    for r, row in enumerate(matrix):
        c = 0
        n = len(row)
        while c < n:
            ch = row[c]
            if ch == "." or ch not in palette:
                c += 1
                continue
            start = c
            while c < n and row[c] == ch:
                c += 1
            w = (c - start) * px
            parts.append(
                f'<rect x="{x + start * px}" y="{y + r * px}" '
                f'width="{w}" height="{px}" fill="{palette[ch]}"/>'
            )
    parts.append("</g>")
    return "".join(parts)


def pixel_text_width(text: str, px: int = 2, gap: int = 1) -> int:
    width = 0
    up = text.upper()
    for i, ch in enumerate(up):
        glyph = PIXEL_FONT.get(ch, PIXEL_FONT[" "])
        width += len(glyph[0]) * px
        if i + 1 < len(up):
            width += gap * px
    return width


def render_pixel_text(
    text: str,
    x: float,
    y: float,
    px: int = 2,
    fill: str = "#ffffff",
    shadow: str | None = "#111111",
    gap: int = 1,
    center: bool = False,
) -> str:
    """Render crisp bitmap pixel text with optional 1-pixel shadow."""
    up = text.upper()
    total_w = pixel_text_width(up, px=px, gap=gap)
    start_x = x - total_w / 2 if center else x
    shadow_rects: list[str] = []
    main_rects: list[str] = []
    cur_x = start_x
    for ch in up:
        glyph = PIXEL_FONT.get(ch, PIXEL_FONT[" "])
        gw = len(glyph[0])
        for r, row in enumerate(glyph):
            c = 0
            while c < gw:
                if row[c] == "1":
                    s = c
                    while c < gw and row[c] == "1":
                        c += 1
                    rw = (c - s) * px
                    rx = cur_x + s * px
                    ry = y + r * px
                    if shadow:
                        shadow_rects.append(
                            f'<rect x="{rx + px}" y="{ry + px}" width="{rw}" height="{px}" fill="{shadow}"/>'
                        )
                    main_rects.append(
                        f'<rect x="{rx}" y="{ry}" width="{rw}" height="{px}" fill="{fill}"/>'
                    )
                else:
                    c += 1
        cur_x += (gw + gap) * px
    return (
        '<g shape-rendering="crispEdges">'
        + "".join(shadow_rects)
        + "".join(main_rects)
        + "</g>"
    )


def render_mc_logo_title(
    text: str, cx: float, y: float, px: int = 7, dark: bool = True
) -> str:
    """
    Render an authentic 3D-extruded blocky Minecraft stone/diamond logo title!
    """
    up = text.upper()
    gap = 1
    total_w = pixel_text_width(up, px=px, gap=gap)
    start_x = cx - total_w / 2

    outline_color = "#080b10"
    extrude_dark = "#1c2433" if dark else "#364152"
    extrude_mid = "#2c3648" if dark else "#4b5563"

    outline_rects: list[str] = []
    extrude_rects: list[str] = []
    face_rects: list[str] = []

    cur_x = start_x
    for idx, ch in enumerate(up):
        glyph = PIXEL_FONT.get(ch, PIXEL_FONT[" "])
        gw = len(glyph[0])
        is_accent = ch.isdigit()
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit != "1":
                    continue
                rx = cur_x + c * px
                ry = y + r * px

                # Outer dark silhouette drawn strictly behind extrusion & face layers
                outline_rects.append(
                    f'<rect x="{rx - 2}" y="{ry - 2}" width="{px + 4}" height="{px + 12}" fill="{outline_color}"/>'
                )
                extrude_rects.append(
                    f'<rect x="{rx}" y="{ry + px}" width="{px}" height="{px + 2}" fill="{extrude_dark}"/>'
                )
                extrude_rects.append(
                    f'<rect x="{rx}" y="{ry + px - 1}" width="{px}" height="4" fill="{extrude_mid}"/>'
                )

                # Stone-white for NOAH, crisp Diamond/Emerald tint for 0932
                if is_accent:
                    if dark:
                        base_cols = ["#b8fff5", "#72f5e6", "#4aedd9", "#34d6c2", "#28b8a6", "#1f9d8d", "#188275"]
                    else:
                        base_cols = ["#d1fae5", "#6ee7b7", "#34d399", "#10b981", "#059669", "#047857", "#065f46"]
                else:
                    if dark:
                        base_cols = ["#ffffff", "#f1f5f9", "#e2e8f0", "#cbd5e1", "#b6c2d2", "#9aa9bc", "#8494a9"]
                    else:
                        base_cols = ["#ffffff", "#f8fafc", "#edf2f7", "#dce4ee", "#c5d0df", "#aebcc9", "#94a3b8"]

                col = base_cols[min(r, len(base_cols) - 1)]
                face_rects.append(
                    f'<rect x="{rx}" y="{ry}" width="{px}" height="{px}" fill="{col}"/>'
                )
                # Subtle Minecraft stone top highlight pixel
                if r == 0 or glyph[r - 1][c] == "0":
                    face_rects.append(
                        f'<rect x="{rx}" y="{ry}" width="{px}" height="2" fill="#ffffff" fill-opacity="0.72"/>'
                    )
                # Subtle stone crack / speckle texture
                if (r + c + idx) % 5 == 0 and r in (2, 4, 5):
                    face_rects.append(
                        f'<rect x="{rx + 2}" y="{ry + 2}" width="2" height="2" fill="#000000" fill-opacity="0.14"/>'
                    )
        cur_x += (gw + gap) * px

    return (
        '<g shape-rendering="crispEdges">'
        + "".join(outline_rects)
        + "".join(extrude_rects)
        + "".join(face_rects)
        + "</g>"
    )


def mc_gui_window(w: int, h: int, dark: bool) -> str:
    """Authentic Minecraft corner-notched beveled GUI panel background."""
    if dark:
        outer = "#05070a"
        panel = "#1b1f27"
        hi = "#363e4d"
        sh = "#0e1116"
    else:
        outer = "#1a1a1a"
        panel = "#c6c6c6"
        hi = "#ffffff"
        sh = "#555555"

    # Corner-notched pixel rectangle (4px notch)
    return f"""
    <g shape-rendering="crispEdges">
      <!-- Outer pixel border -->
      <rect x="4" y="0" width="{w - 8}" height="{h}" fill="{outer}"/>
      <rect x="0" y="4" width="{w}" height="{h - 8}" fill="{outer}"/>
      <rect x="2" y="2" width="{w - 4}" height="{h - 4}" fill="{outer}"/>
      <!-- Main panel surface -->
      <rect x="4" y="4" width="{w - 8}" height="{h - 8}" fill="{panel}"/>
      <!-- Top & left bevel highlight -->
      <rect x="4" y="4" width="{w - 10}" height="4" fill="{hi}"/>
      <rect x="4" y="4" width="4" height="{h - 10}" fill="{hi}"/>
      <!-- Bottom & right bevel shadow -->
      <rect x="6" y="{h - 8}" width="{w - 10}" height="4" fill="{sh}"/>
      <rect x="{w - 8}" y="6" width="4" height="{h - 10}" fill="{sh}"/>
      <!-- Corner transitions -->
      <rect x="{w - 8}" y="4" width="4" height="4" fill="{panel}"/>
      <rect x="4" y="{h - 8}" width="4" height="4" fill="{panel}"/>
    </g>
    """


def mc_recessed_slot(
    x: int,
    y: int,
    w: int,
    h: int,
    dark: bool,
    selected: bool = False,
) -> str:
    """Authentic recessed Minecraft inventory slot (optional bright hotbar selection border)."""
    if dark:
        bg = "#12151b"
        sh = "#07090c"
        hi = "#323946"
        mid = "#1c2029"
    else:
        bg = "#8b8b8b"
        sh = "#373737"
        hi = "#ffffff"
        mid = "#8b8b8b"

    sel = ""
    if selected:
        # Classic bright white double-framed Minecraft active hotbar selector!
        sel_outer = "#f8fafc" if dark else "#ffffff"
        sel_glow = "#4aedd9" if dark else "#16a34a"
        sel = f"""
        <rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" fill="none" stroke="{sel_glow}" stroke-width="2" stroke-opacity="0.7" class="slot-pulse"/>
        <rect x="{x - 3}" y="{y - 3}" width="{w + 6}" height="3" fill="{sel_outer}"/>
        <rect x="{x - 3}" y="{y + h}" width="{w + 6}" height="3" fill="{sel_outer}"/>
        <rect x="{x - 3}" y="{y - 3}" width="3" height="{h + 6}" fill="{sel_outer}"/>
        <rect x="{x + w}" y="{y - 3}" width="3" height="{h + 6}" fill="{sel_outer}"/>
        """

    return f"""
    <g shape-rendering="crispEdges">
      <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{bg}"/>
      <rect x="{x}" y="{y}" width="{w - 2}" height="2" fill="{sh}"/>
      <rect x="{x}" y="{y}" width="2" height="{h - 2}" fill="{sh}"/>
      <rect x="{x + 2}" y="{y + h - 2}" width="{w - 2}" height="2" fill="{hi}"/>
      <rect x="{x + w - 2}" y="{y + 2}" width="2" height="{h - 2}" fill="{hi}"/>
      <rect x="{x + w - 2}" y="{y}" width="2" height="2" fill="{mid}"/>
      <rect x="{x}" y="{y + h - 2}" width="2" height="2" fill="{mid}"/>
      {sel}
    </g>
    """


def render_terrain_strip(
    w: int, y_grass: int, h_total: int, dark: bool, seed: int = 42
) -> str:
    """Render Minecraft Grass -> Dirt -> Stone/Deepslate + glowing Ores pixel cutaway."""
    rng = random.Random(seed)
    p = 4  # 4px voxel micro-pixel
    cols = (w + p - 1) // p
    rows = (h_total + p - 1) // p

    if dark:
        grass_top = ["#2d6a34", "#367d3d", "#24582a", "#3f8e47"]
        dirt_cols = ["#422d1f", "#4d3524", "#38261a", "#573d2a"]
        stone_cols = ["#212630", "#272d39", "#1c2029", "#2e3543"]
        bedrock_cols = ["#11141a", "#191d26", "#0b0d12", "#242a36"]
    else:
        grass_top = ["#5da135", "#6db83e", "#4e8b2c", "#7bc949"]
        dirt_cols = ["#7a5233", "#8a5e3c", "#6c472c", "#966844"]
        stone_cols = ["#7a7e85", "#868b92", "#6e7278", "#91969e"]
        bedrock_cols = ["#3f434a", "#525760", "#2e3138", "#656b75"]

    parts = ['<g shape-rendering="crispEdges">']
    overhang = [rng.choice([2, 2, 3, 3, 4]) for _ in range(cols)]

    for r in range(rows):
        ry = y_grass + r * p
        for c in range(cols):
            rx = c * p
            if r < overhang[c]:
                col = rng.choice(grass_top)
                if r == 0:
                    col = grass_top[1] if rng.random() > 0.35 else grass_top[3]
            elif r < 7:
                col = rng.choice(dirt_cols)
            elif r < rows - 2:
                col = rng.choice(stone_cols)
            else:
                col = rng.choice(bedrock_cols)
            parts.append(f'<rect x="{rx}" y="{ry}" width="{p}" height="{p}" fill="{col}"/>')

    # Embed glowing Minecraft Ores in the stone layer!
    ores = [
        (132, y_grass + 36, "#4aedd9", "#a7fff5", "ore-glow-1"),  # Diamond Ore
        (316, y_grass + 40, "#ff3b3b", "#ff8a8a", "ore-glow-2"),  # Redstone Ore
        (560, y_grass + 36, "#facc15", "#fef08a", "ore-glow-1"),  # Gold Ore
        (736, y_grass + 40, "#22e564", "#86efac", "ore-glow-2"),  # Emerald Ore
    ]
    ore_pattern = [(0, 0), (4, 0), (8, 4), (4, 8), (12, 4), (0, 8), (12, 8)]
    for ox, oy, c1, c2, anim in ores:
        parts.append(f'<g class="{anim}">')
        for i, (dx, dy) in enumerate(ore_pattern):
            parts.append(
                f'<rect x="{ox + dx}" y="{oy + dy}" width="4" height="4" fill="{c2 if i % 2 == 0 else c1}"/>'
            )
        parts.append("</g>")

    parts.append("</g>")
    return "".join(parts)


def render_oak_tree(x: int, y_ground: int, dark: bool) -> str:
    """Crisp pixel-art Minecraft Oak Tree standing on grass line."""
    p = 4
    bark = ["#3e2b1d", "#4f3726", "#312116"] if dark else ["#6b4c32", "#7d5a3b", "#593d27"]
    leaf = ["#1e4d28", "#276233", "#317940", "#163a1e"] if dark else ["#387a24", "#48962e", "#5ab03c", "#2b601c"]
    parts = ['<g shape-rendering="crispEdges">']
    # Trunk: 3 micro-pixels wide x 10 tall
    for r in range(10):
        for c in range(3):
            col = bark[(r + c) % len(bark)]
            parts.append(
                f'<rect x="{x + 28 + c * p}" y="{y_ground - (r + 1) * p}" width="{p}" height="{p}" fill="{col}"/>'
            )
    # Canopy layers
    canopy_rows = [
        (0, 17, 10),
        (0, 17, 11),
        (0, 17, 12),
        (1, 16, 13),
        (2, 15, 14),
        (3, 14, 15),
        (4, 13, 16),
        (5, 12, 17),
    ]
    rng = random.Random(101)
    for c_start, c_end, row_up in canopy_rows:
        for c in range(c_start, c_end):
            if (row_up in (10, 17)) and (c in (c_start, c_end - 1)) and rng.random() > 0.45:
                continue
            if row_up >= 15:
                col = rng.choice([leaf[1], leaf[2], leaf[2]])
            elif row_up <= 11:
                col = rng.choice([leaf[0], leaf[3], leaf[0]])
            else:
                col = rng.choice(leaf)
            parts.append(
                f'<rect x="{x + c * p}" y="{y_ground - (row_up + 1) * p}" width="{p}" height="{p}" fill="{col}"/>'
            )
    parts.append("</g>")
    return "".join(parts)


def render_crafting_and_lever(x: int, y_ground: int, dark: bool) -> str:
    """Minecraft Crafting Table + Cobblestone with glowing active Lever (nod to Noah0932/Lever!)."""
    p = 4
    parts = ['<g shape-rendering="crispEdges">']

    # --- Crafting Table (8x8 micro-pixels = 32x32) ---
    cx, cy = x, y_ground - 32
    wood_hi = "#9c6d41" if dark else "#bd8b57"
    wood_md = "#7a5330" if dark else "#9c6e42"
    wood_dk = "#52361f" if dark else "#6f4b2b"
    iron = "#94a3b8" if dark else "#cbd5e1"
    # Base oak block
    parts.append(f'<rect x="{cx}" y="{cy}" width="32" height="32" fill="{wood_md}"/>')
    # Border & top grid bar
    parts.append(f'<rect x="{cx}" y="{cy}" width="32" height="4" fill="{wood_dk}"/>')
    parts.append(f'<rect x="{cx}" y="{cy + 4}" width="32" height="4" fill="{wood_hi}"/>')
    parts.append(f'<rect x="{cx}" y="{cy + 28}" width="32" height="4" fill="{wood_dk}"/>')
    parts.append(f'<rect x="{cx}" y="{cy}" width="4" height="32" fill="{wood_dk}"/>')
    parts.append(f'<rect x="{cx + 28}" y="{cy}" width="4" height="32" fill="{wood_dk}"/>')
    # Top grid notches
    for gx in (8, 16, 24):
        parts.append(f'<rect x="{cx + gx}" y="{cy}" width="4" height="4" fill="{wood_hi}"/>')
    # Hanging saw & pliers on side
    parts.append(f'<rect x="{cx + 8}" y="{cy + 12}" width="4" height="12" fill="{iron}"/>')
    parts.append(f'<rect x="{cx + 16}" y="{cy + 12}" width="8" height="4" fill="{iron}"/>')
    parts.append(f'<rect x="{cx + 20}" y="{cy + 16}" width="4" height="8" fill="{wood_dk}"/>')

    # --- Cobblestone Block + Glowing Lever (Easter egg for Noah's Lever Mod!) ---
    lx, ly = x + 36, y_ground - 32
    cobble = ["#475060", "#5b6475", "#353c48", "#6b7485"] if dark else ["#7c8087", "#9398a0", "#61656b", "#adb2ba"]
    rng = random.Random(77)
    for r in range(8):
        for c in range(8):
            parts.append(
                f'<rect x="{lx + c * p}" y="{ly + r * p}" width="{p}" height="{p}" fill="{rng.choice(cobble)}"/>'
            )
    # Lever cobblestone base on top of block
    parts.append(f'<rect x="{lx + 8}" y="{ly - 6}" width="16" height="6" fill="#525866"/>')
    parts.append(f'<rect x="{lx + 10}" y="{ly - 6}" width="12" height="2" fill="#8b94a3"/>')
    # Lever wooden stick tilted right (ON state!)
    parts.append(f'<rect x="{lx + 14}" y="{ly - 12}" width="4" height="6" fill="#7c5330"/>')
    parts.append(f'<rect x="{lx + 18}" y="{ly - 18}" width="4" height="8" fill="#9c6b3f"/>')
    parts.append(f'<rect x="{lx + 22}" y="{ly - 22}" width="4" height="6" fill="#b88150"/>')
    # Glowing Redstone active tip & floating sparks!
    parts.append(
        f'<g class="ore-glow-2">'
        f'<rect x="{lx + 22}" y="{ly - 24}" width="6" height="4" fill="#ff3b3b"/>'
        f'<rect x="{lx + 24}" y="{ly - 24}" width="2" height="2" fill="#ffd1d1"/>'
        f"</g>"
    )
    parts.append(
        f'<g class="spark-float">'
        f'<rect x="{lx + 20}" y="{ly - 32}" width="3" height="3" fill="#ff4d4d"/>'
        f'<rect x="{lx + 28}" y="{ly - 36}" width="2" height="2" fill="#ff9494"/>'
        f"</g>"
    )

    # --- Torch in dark mode (warm flickering glow) or Flowers in light mode ---
    if dark:
        tx, ty = x - 18, y_ground - 20
        parts.append(f'<circle cx="{tx + 2}" cy="{ty}" r="34" fill="url(#torchGlow)" class="torch-flicker"/>')
        parts.append(f'<rect x="{tx}" y="{ty + 4}" width="4" height="16" fill="#7a512e"/>')
        parts.append(f'<rect x="{tx}" y="{ty}" width="4" height="4" fill="#fbbf24"/>')
        parts.append(f'<rect x="{tx + 1}" y="{ty - 2}" width="2" height="2" fill="#fffbeb"/>')
    else:
        # Red Poppy & Yellow Dandelion
        fx = x - 20
        parts.append(f'<rect x="{fx}" y="{y_ground - 10}" width="3" height="10" fill="#2d7a2d"/>')
        parts.append(f'<rect x="{fx - 3}" y="{y_ground - 16}" width="9" height="6" fill="#e11d48"/>')
        parts.append(f'<rect x="{fx}" y="{y_ground - 14}" width="3" height="3" fill="#1f2937"/>')
        dx = x - 34
        parts.append(f'<rect x="{dx}" y="{y_ground - 8}" width="3" height="8" fill="#2d7a2d"/>')
        parts.append(f'<rect x="{dx - 2}" y="{y_ground - 13}" width="7" height="5" fill="#facc15"/>')

    parts.append("</g>")
    return "".join(parts)


def build_hero_svg(dark: bool) -> str:
    w, h = 900, 260
    y_ground = 196
    border = "#30363d" if dark else "#cbd5e1"
    sky_stops = (
        [("0%", "#070c18"), ("45%", "#0f1b33"), ("80%", "#182c4f"), ("100%", "#213a63")]
        if dark
        else [("0%", "#4f8df5"), ("45%", "#7bb0fc"), ("82%", "#a9d2ff"), ("100%", "#d2e9ff")]
    )
    mtn_far = "#111e36" if dark else "#7daae0"
    mtn_near = "#172846" if dark else "#6498d1"
    cloud_top = "#33476b" if dark else "#ffffff"
    cloud_bot = "#21304d" if dark else "#dbeafe"

    # Stars (dark mode)
    stars_svg = ""
    if dark:
        rng = random.Random(2026)
        star_items = []
        for i in range(34):
            sx = rng.randint(14, w - 14)
            sy = rng.randint(10, 126)
            sz = rng.choice([2, 2, 3])
            cls = f"star-{(i % 3) + 1}"
            col = rng.choice(["#ffffff", "#dbeafe", "#fef08a", "#a5f3fc"])
            star_items.append(
                f'<rect x="{sx}" y="{sy}" width="{sz}" height="{sz}" fill="{col}" class="{cls}"/>'
            )
        stars_svg = f'<g shape-rendering="crispEdges">{"".join(star_items)}</g>'

    # Celestial body (Square Minecraft Moon / Sun)
    if dark:
        celestial = """
        <g shape-rendering="crispEdges">
          <rect x="64" y="20" width="44" height="44" fill="#93c5fd" fill-opacity="0.14"/>
          <rect x="70" y="26" width="32" height="32" fill="#e2e8f0"/>
          <rect x="74" y="30" width="24" height="24" fill="#f8fafc"/>
          <rect x="78" y="34" width="6" height="6" fill="#cbd5e1"/>
          <rect x="88" y="44" width="6" height="6" fill="#cbd5e1"/>
          <rect x="76" y="46" width="4" height="4" fill="#dbeafe"/>
        </g>
        """
    else:
        celestial = """
        <g shape-rendering="crispEdges">
          <rect x="60" y="16" width="52" height="52" fill="#fef08a" fill-opacity="0.28"/>
          <rect x="68" y="24" width="36" height="36" fill="#fde047"/>
          <rect x="74" y="30" width="24" height="24" fill="#fffbeb"/>
        </g>
        """

    # Animated drifting Minecraft pixel clouds
    clouds = f"""
    <g shape-rendering="crispEdges" opacity="{'0.48' if dark else '0.92'}">
      <g class="cloud-slow">
        <rect x="150" y="30" width="84" height="10" fill="{cloud_top}"/>
        <rect x="164" y="24" width="44" height="6" fill="{cloud_top}"/>
        <rect x="150" y="40" width="84" height="4" fill="{cloud_bot}"/>
      </g>
      <g class="cloud-med">
        <rect x="460" y="22" width="100" height="10" fill="{cloud_top}"/>
        <rect x="482" y="16" width="48" height="6" fill="{cloud_top}"/>
        <rect x="460" y="32" width="100" height="4" fill="{cloud_bot}"/>
      </g>
      <g class="cloud-slow">
        <rect x="710" y="84" width="76" height="8" fill="{cloud_top}"/>
        <rect x="722" y="78" width="36" height="6" fill="{cloud_top}"/>
        <rect x="710" y="92" width="76" height="4" fill="{cloud_bot}"/>
      </g>
    </g>
    """

    # Stepped voxel mountain range silhouettes
    mountains = f"""
    <g shape-rendering="crispEdges">
      <path d="M0,196 L0,164 L32,164 L32,152 L72,152 L72,140 L120,140 L120,156 L168,156 L168,168 L228,168 L228,156 L276,156 L276,144 L336,144 L336,160 L416,160 L416,172 L520,172 L520,154 L580,154 L580,138 L644,138 L644,152 L704,152 L704,164 L784,164 L784,148 L844,148 L844,160 L900,160 L900,196 Z" fill="{mtn_far}"/>
      <path d="M0,196 L0,176 L56,176 L56,168 L136,168 L136,180 L256,180 L256,170 L348,170 L348,182 L560,182 L560,170 L664,170 L664,178 L772,178 L772,168 L856,168 L856,176 L900,176 L900,196 Z" fill="{mtn_near}"/>
    </g>
    """

    # Floating glowing XP orbs
    xp_orbs = """
    <g shape-rendering="crispEdges">
      <g class="orb-1">
        <rect x="134" y="156" width="8" height="8" fill="#84cc16" fill-opacity="0.35"/>
        <rect x="136" y="158" width="4" height="4" fill="#a3e635"/>
        <rect x="136" y="158" width="2" height="2" fill="#fef08a"/>
      </g>
      <g class="orb-2">
        <rect x="740" y="144" width="8" height="8" fill="#22c55e" fill-opacity="0.35"/>
        <rect x="742" y="146" width="4" height="4" fill="#86efac"/>
        <rect x="742" y="146" width="2" height="2" fill="#ffffff"/>
      </g>
    </g>
    """

    # Top-right classic Minecraft Advancement Toast!
    pickaxe_palette = {
        "o": "#0e1518",
        "D": "#4aedd9",
        "l": "#b8fff5",
        "S": "#8b5a2b",
    }
    advancement_toast = f"""
    <g transform="translate(618, 14)">
      <g shape-rendering="crispEdges">
        <rect x="3" y="0" width="262" height="50" fill="#000000"/>
        <rect x="0" y="3" width="268" height="44" fill="#000000"/>
        <rect x="3" y="3" width="262" height="44" fill="#212121"/>
        <rect x="3" y="3" width="262" height="3" fill="#555555"/>
        <rect x="3" y="3" width="3" height="44" fill="#555555"/>
        <rect x="3" y="44" width="262" height="3" fill="#121212"/>
        <rect x="262" y="3" width="3" height="44" fill="#121212"/>
        <!-- Icon frame -->
        <rect x="11" y="9" width="32" height="32" fill="#121212"/>
        <rect x="13" y="11" width="28" height="28" fill="#2b2b2b"/>
      </g>
      {render_sprite(SPRITE_PICKAXE, pickaxe_palette, 11, 9, px=2)}
      <text x="52" y="23" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="#ffff55">Advancement Made!</text>
      <text x="52" y="39" font-family="{FONT_SANS}" font-size="11.5" font-weight="600" fill="#f1f5f9">Open Source Crafter · 开源工匠</text>
    </g>
    """

    # Center 3D Blocky Logo Title + Bouncing Yellow Splash Text
    title_logo = render_mc_logo_title("NOAH0932", cx=450, y=54, px=7, dark=dark)
    splash_text = f"""
    <g transform="translate(682, 108) rotate(-10)">
      <g class="splash-bounce">
        <text x="1.5" y="1.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" fill="#3f3f00">Now with AI Agents!</text>
        <text x="0" y="0" text-anchor="middle" font-family="{FONT_MONO}" font-size="13.5" font-weight="800" fill="#ffff55">Now with AI Agents!</text>
      </g>
    </g>
    """

    # Clean Minecraft HUD Chat/Sign Subtitle Bar
    plate_bg = "rgba(11, 16, 28, 0.78)" if dark else "rgba(18, 25, 38, 0.76)"
    plate_hi = "#475569" if dark else "#94a3b8"
    subtitle_plate = f"""
    <g transform="translate(166, 128)">
      <g shape-rendering="crispEdges">
        <rect x="2" y="0" width="564" height="52" fill="#000000" fill-opacity="0.72"/>
        <rect x="0" y="2" width="568" height="48" fill="#000000" fill-opacity="0.72"/>
        <rect x="2" y="2" width="564" height="48" fill="{plate_bg}"/>
        <rect x="2" y="2" width="564" height="2" fill="{plate_hi}" fill-opacity="0.45"/>
        <rect x="2" y="48" width="564" height="2" fill="#000000" fill-opacity="0.6"/>
      </g>
      <text x="284" y="22" text-anchor="middle" font-family="{FONT_MONO}" font-size="13" font-weight="700" fill="#55ffff">AI Agent  ·  Linux / Rust Systems  ·  Full-Stack Builder</text>
      <text x="284" y="41" text-anchor="middle" font-family="{FONT_SANS}" font-size="12.5" font-weight="500" fill="#e2e8f0">「万物有灵且美，愿你我皆有光」  ·  @OnanaRobotics-MMAgent</text>
    </g>
    """

    stop_tags = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in sky_stops)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Noah0932 Minecraft Overworld Banner">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">{stop_tags}</linearGradient>
    <radialGradient id="torchGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fbbf24" stop-opacity="0.48"/>
      <stop offset="55%" stop-color="#f59e0b" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="heroClip">
      <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="8" ry="8"/>
    </clipPath>
  </defs>
  <style>
    @keyframes twinkle {{ 0%,100% {{ opacity: 0.25; }} 50% {{ opacity: 1; }} }}
    @keyframes cloudSlow {{ 0%,100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(18px); }} }}
    @keyframes cloudMed {{ 0%,100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(-22px); }} }}
    @keyframes splashPulse {{ 0%,100% {{ transform: scale(1); }} 50% {{ transform: scale(1.07); }} }}
    @keyframes oreGlow {{ 0%,100% {{ opacity: 0.72; }} 50% {{ opacity: 1; }} }}
    @keyframes bob {{ 0%,100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-6px); }} }}
    @keyframes spark {{ 0% {{ opacity: 0.2; transform: translateY(2px); }} 50% {{ opacity: 1; transform: translateY(-4px); }} 100% {{ opacity: 0.2; transform: translateY(-8px); }} }}
    @keyframes flicker {{ 0%,100% {{ opacity: 0.85; }} 50% {{ opacity: 1; }} }}
    .star-1 {{ animation: twinkle 2.8s ease-in-out infinite; }}
    .star-2 {{ animation: twinkle 3.7s ease-in-out 0.9s infinite; }}
    .star-3 {{ animation: twinkle 4.5s ease-in-out 1.7s infinite; }}
    .cloud-slow {{ animation: cloudSlow 12s ease-in-out infinite; }}
    .cloud-med {{ animation: cloudMed 15s ease-in-out infinite; }}
    .splash-bounce {{ animation: splashPulse 1.8s ease-in-out infinite; }}
    .ore-glow-1 {{ animation: oreGlow 2.6s ease-in-out infinite; }}
    .ore-glow-2 {{ animation: oreGlow 3.2s ease-in-out 1.1s infinite; }}
    .orb-1 {{ animation: bob 2.9s ease-in-out infinite; }}
    .orb-2 {{ animation: bob 3.4s ease-in-out 0.8s infinite; }}
    .spark-float {{ animation: spark 2.2s ease-in-out infinite; }}
    .torch-flicker {{ animation: flicker 1.9s ease-in-out infinite; }}
  </style>
  <g clip-path="url(#heroClip)">
    <rect width="{w}" height="{h}" fill="url(#sky)"/>
    {stars_svg}
    {celestial}
    {clouds}
    {mountains}
    {render_oak_tree(24, y_ground, dark)}
    {render_crafting_and_lever(780, y_ground, dark)}
    {xp_orbs}
    {render_terrain_strip(w, y_ground, h - y_ground, dark, seed=42)}
    {advancement_toast}
    {title_logo}
    {splash_text}
    {subtitle_plate}
  </g>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="8" ry="8" fill="none" stroke="{border}" stroke-width="2"/>
</svg>"""


def build_stats_svg(stats: dict[str, Any], dark: bool) -> str:
    w, h = 900, 256
    title_col = "#f1f5f9" if dark else "#2b2b2b"
    sub_col = "#94a3b8" if dark else "#4b5563"
    val_col = "#ffffff" if dark else "#ffffff"
    val_shadow = "#090b0f" if dark else "#2f2f2f"
    slot_label = "#cbd5e1" if dark else "#f8fafc"
    xp_green = "#80ff20" if dark else "#9cff4d"
    xp_bar_fill = "#78f522" if dark else "#6be622"
    xp_bar_hi = "#c2ff8c" if dark else "#9cf263"
    xp_bar_empty = "#1c222a" if dark else "#464d55"
    sync_bg = "#14261c" if dark else "#4a5568"
    sync_fg = "#55ff55" if dark else "#d9f99d"

    stars = int(stats["stars"])
    contribs = int(stats["contributions"])
    public_repos = int(stats["public_repos"])
    followers = int(stats["followers"])
    languages: list[dict[str, Any]] = stats["languages"]
    updated_date = stats.get("updated_date", dt.date.today().isoformat())

    # Compute fun Minecraft Developer Level & XP bar progress from real GitHub activity
    xp_total = contribs * 12 + stars * 35 + public_repos * 25 + followers * 20
    level = max(1, int(xp_total // 100))
    xp_pct = int(xp_total % 100)

    # Sprites palettes
    avatar_pal = {
        "o": "#0e1116",
        "H": "#261c17",
        "C": "#38bdf8",
        "S": "#f1c29b",
        "E": "#1e293b",
        "W": "#ffffff",
        "M": "#c98566",
        "G": "#22c55e",
        "D": "#0ea5e9",
    }
    heart_pal = {"o": "#140808", "R": "#ef233c", "L": "#ff6b6b", "W": "#ffffff", "d": "#9b111e"}
    armor_pal = {"o": "#091821", "D": "#4aedd9", "L": "#b8fff5", "d": "#1a9e91"}
    star_pal = {"o": "#2b1d07", "Y": "#facc15", "L": "#fef9c3", "G": "#d97706", "0": "#2b1d07"}
    pick_pal = {"o": "#0e1518", "D": "#4aedd9", "l": "#b8fff5", "S": "#9c6b3f"}
    em_pal = {"o": "#082112", "E": "#17dd62", "l": "#9dffbe", "d": "#0d8a3c"}
    rs_pal = {"o": "#240808", "R": "#ff3030", "l": "#ff9e9e", "d": "#a81313"}
    bk_pal = {"o": "#1a0c26", "P": "#a855f7", "l": "#e9d5ff", "d": "#6b21a8", "G": "#facc15", "W": "#f8fafc"}

    # Header bar
    header_svg = f"""
    <g>
      {render_pixel_text("PLAYER STATUS & LIVE STATS", 24, 18, px=2, fill=title_col, shadow="#000000" if dark else "#ffffff")}
      <g transform="translate(698, 13)">
        <g shape-rendering="crispEdges">
          <rect x="0" y="0" width="178" height="22" fill="{sync_bg}"/>
          <rect x="0" y="0" width="178" height="2" fill="#000000" fill-opacity="0.35"/>
          <rect x="0" y="20" width="178" height="2" fill="#ffffff" fill-opacity="0.12"/>
          <rect x="8" y="8" width="6" height="6" fill="#55ff55"/>
        </g>
        <text x="22" y="15" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{sync_fg}">SYNCED · {esc(updated_date)}</text>
      </g>
    </g>
    """

    # Column 1: Player HUD Panel (x=22..282, y=46..234)
    hearts = "".join(render_sprite(SPRITE_HEART, heart_pal, 34 + i * 20, 126, px=2) for i in range(10))
    armors = "".join(render_sprite(SPRITE_ARMOR, armor_pal, 34 + i * 20, 150, px=2) for i in range(9))

    # Authentic 18-notch Minecraft XP Bar
    xp_x, xp_y, xp_w, xp_h = 34, 194, 232, 12
    filled_w = max(8, int(round((xp_w - 4) * xp_pct / 100.0)))
    notches = "".join(
        f'<rect x="{xp_x + 2 + i * 13}" y="{xp_y + 2}" width="1" height="{xp_h - 4}" fill="#000000" fill-opacity="0.38"/>'
        for i in range(1, 18)
    )
    player_hud = f"""
    <g>
      {mc_recessed_slot(22, 46, 258, 188, dark)}
      <!-- Avatar slot -->
      {mc_recessed_slot(34, 58, 56, 56, dark)}
      {render_sprite(SPRITE_AVATAR, avatar_pal, 41, 65, px=3)}
      <text x="103" y="77" font-family="{FONT_MONO}" font-size="16" font-weight="800" fill="#090b0f">Noah0932</text>
      <text x="102" y="76" font-family="{FONT_MONO}" font-size="16" font-weight="800" fill="#ffffff">Noah0932</text>
      <text x="103" y="95" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="#0f2406">Lv.{level} Dev Crafter</text>
      <text x="102" y="94" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{xp_green}">Lv.{level} Dev Crafter</text>
      <text x="102" y="110" font-family="{FONT_SANS}" font-size="10.5" fill="{'#94a3b8' if dark else '#f1f5f9'}">Survival · AI &amp; Systems</text>

      <!-- Hearts & Diamond Shield Bars -->
      {hearts}
      <text x="269" y="141" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" font-weight="800" fill="#140808">20</text>
      <text x="268" y="140" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" font-weight="800" fill="#ff8585">20</text>
      {armors}
      <text x="269" y="165" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" font-weight="800" fill="#071921">18</text>
      <text x="268" y="164" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" font-weight="800" fill="#7ef9ff">18</text>

      <!-- XP Level centered above XP bar -->
      <text x="{xp_x + xp_w // 2 + 1}" y="{xp_y - 4}" text-anchor="middle" font-family="{FONT_MONO}" font-size="13" font-weight="900" fill="#000000">Lv.{level}</text>
      <text x="{xp_x + xp_w // 2}" y="{xp_y - 5}" text-anchor="middle" font-family="{FONT_MONO}" font-size="13" font-weight="900" fill="{xp_green}">Lv.{level}</text>

      <!-- Segmented XP Bar -->
      <g shape-rendering="crispEdges">
        <rect x="{xp_x}" y="{xp_y}" width="{xp_w}" height="{xp_h}" fill="#05070a"/>
        <rect x="{xp_x + 2}" y="{xp_y + 2}" width="{xp_w - 4}" height="{xp_h - 4}" fill="{xp_bar_empty}"/>
        <rect x="{xp_x + 2}" y="{xp_y + 2}" width="{filled_w}" height="{xp_h - 4}" fill="{xp_bar_fill}"/>
        <rect x="{xp_x + 2}" y="{xp_y + 2}" width="{filled_w}" height="2" fill="{xp_bar_hi}"/>
        {notches}
      </g>
      <text x="{xp_x + xp_w // 2}" y="{xp_y + 26}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" fill="{'#94a3b8' if dark else '#f1f5f9'}">XP {xp_total:,}  ·  Next Level {xp_pct}%</text>
    </g>
    """

    # Column 2: 2x2 Recessed Live GitHub Metric Slots (x=292..588, y=46..234)
    metric_cards = [
        (292, 46, SPRITE_STAR, star_pal, f"{stars}", "Stars · 获星", "#fde047" if dark else "#fef08a"),
        (444, 46, SPRITE_PICKAXE, pick_pal, f"{contribs}", "Contribs · 贡献", "#67e8f9" if dark else "#cffafe"),
        (292, 144, SPRITE_EMERALD, em_pal, f"{public_repos}", "Repos · 公开库", "#4ade80" if dark else "#bbf7d0"),
        (444, 144, SPRITE_REDSTONE, rs_pal, f"{followers}", "Followers · 粉丝", "#fca5a5" if dark else "#fee2e2"),
    ]
    metrics_svg_parts = []
    for mx, my, sprite, pal, value_str, label_str, accent in metric_cards:
        metrics_svg_parts.append(
            f"""
            <g>
              {mc_recessed_slot(mx, my, 142, 90, dark)}
              {render_sprite(sprite, pal, mx + 12, my + 16, px=2)}
              <text x="{mx + 128}" y="{my + 43}" text-anchor="end" font-family="{FONT_MONO}" font-size="25" font-weight="800" fill="{val_shadow}">{esc(value_str)}</text>
              <text x="{mx + 126}" y="{my + 41}" text-anchor="end" font-family="{FONT_MONO}" font-size="25" font-weight="800" fill="{accent}">{esc(value_str)}</text>
              <text x="{mx + 14}" y="{my + 73}" font-family="{FONT_SANS}" font-size="11.5" font-weight="600" fill="{slot_label}">{esc(label_str)}</text>
            </g>
            """
        )
    metrics_svg = "".join(metrics_svg_parts)

    # Column 3: Top Languages / Ore Spectrum Panel (x=598..878, y=46..234)
    lang_rows = []
    bar_x = 614
    bar_w = 248
    for idx, item in enumerate(languages[:5]):
        ly = 86 + idx * 28
        lname = item["name"]
        pct = float(item["pct"])
        c_main, c_hi = LANG_ORE_COLORS.get(lname, (item.get("color") or "#60a5fa", "#dbeafe"))
        fw = max(6, int(round((bar_w - 4) * min(pct, 100.0) / 100.0)))
        bar_notches = "".join(
            f'<rect x="{bar_x + 2 + n * 24}" y="{ly + 11}" width="1" height="6" fill="#000000" fill-opacity="0.32"/>'
            for n in range(1, 10)
        )
        lang_rows.append(
            f"""
            <g>
              <rect x="{bar_x}" y="{ly - 2}" width="8" height="8" fill="{c_main}" shape-rendering="crispEdges"/>
              <text x="{bar_x + 14}" y="{ly + 5}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{val_col}">{esc(lname)}</text>
              <text x="{bar_x + bar_w}" y="{ly + 5}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{'#cbd5e1' if dark else '#f1f5f9'}">{pct:.1f}%</text>
              <g shape-rendering="crispEdges">
                <rect x="{bar_x}" y="{ly + 9}" width="{bar_w}" height="10" fill="#090c10"/>
                <rect x="{bar_x + 2}" y="{ly + 11}" width="{bar_w - 4}" height="6" fill="{'#1f2530' if dark else '#525861'}"/>
                <rect x="{bar_x + 2}" y="{ly + 11}" width="{fw}" height="6" fill="{c_main}"/>
                <rect x="{bar_x + 2}" y="{ly + 11}" width="{fw}" height="2" fill="{c_hi}"/>
                {bar_notches}
              </g>
            </g>
            """
        )

    langs_panel = f"""
    <g>
      {mc_recessed_slot(598, 46, 280, 188, dark)}
      {render_sprite(SPRITE_BOOK, bk_pal, 610, 52, px=2)}
      <text x="642" y="69" font-family="{FONT_SANS}" font-size="12.5" font-weight="700" fill="{'#e9d5ff' if dark else '#ffffff'}">Top Languages · 语言图谱</text>
      {"".join(lang_rows)}
    </g>
    """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Noah0932 Minecraft Player Stats">
  {mc_gui_window(w, h, dark)}
  {header_svg}
  {player_hud}
  {metrics_svg}
  {langs_panel}
</svg>"""


def build_hotbar_svg(dark: bool) -> str:
    w, h = 900, 176
    title_col = "#f1f5f9" if dark else "#2b2b2b"
    label_col = "#cbd5e1" if dark else "#2b2b2b"
    active_label_col = "#55ffff" if dark else "#0f766e"
    tooltip_bg = "#130b24" if dark else "#1b1429"
    tooltip_border = "#7c3aed" if dark else "#6d28d9"

    items = [
        ("Rust", "64", False),
        ("Python", "64", False),
        ("TypeScript", "64", False),
        ("Java", "32", False),
        ("Go", "32", False),
        ("Linux", "64", False),
        ("AI Agent", "64", True),  # Active Selected Slot!
        ("Cloudflare", "32", False),
        ("Docker", "32", False),
    ]

    slot_w = 82
    gap = 10
    total_w = len(items) * slot_w + (len(items) - 1) * gap
    start_x = (w - total_w) // 2
    slot_y = 52

    slots_parts = []
    for idx, (name, count, selected) in enumerate(items):
        sx = start_x + idx * (slot_w + gap)
        matrix, pal = HOTBAR_SPRITES[name]
        # Sprite is 16x16 * px=3 = 48x48, centered in 82x82 slot
        icon_x = sx + (slot_w - 48) // 2
        icon_y = slot_y + (slot_w - 48) // 2 - 2
        slots_parts.append(
            f"""
            <g>
              {mc_recessed_slot(sx, slot_y, slot_w, slot_w, dark, selected=selected)}
              {render_sprite(matrix, pal, icon_x, icon_y, px=3)}
              <!-- Classic Minecraft stack count bottom-right -->
              <text x="{sx + slot_w - 6}" y="{slot_y + slot_w - 6}" text-anchor="end" font-family="{FONT_MONO}" font-size="13" font-weight="900" fill="#000000">{count}</text>
              <text x="{sx + slot_w - 8}" y="{slot_y + slot_w - 8}" text-anchor="end" font-family="{FONT_MONO}" font-size="13" font-weight="900" fill="#ffffff">{count}</text>
              <!-- Slot label -->
              <text x="{sx + slot_w // 2}" y="{slot_y + slot_w + 20}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" font-weight="{'800' if selected else '700'}" fill="{active_label_col if selected else label_col}">{esc(name)}</text>
            </g>
            """
        )

    # Classic Minecraft Purple Enchantment Tooltip Badge for Selected Slot
    tooltip = f"""
    <g transform="translate(534, 12)">
      <g shape-rendering="crispEdges">
        <rect x="2" y="0" width="336" height="24" fill="#080410"/>
        <rect x="0" y="2" width="340" height="20" fill="#080410"/>
        <rect x="2" y="2" width="336" height="20" fill="{tooltip_bg}"/>
        <rect x="2" y="2" width="336" height="2" fill="{tooltip_border}"/>
        <rect x="2" y="20" width="336" height="2" fill="{tooltip_border}"/>
        <rect x="2" y="2" width="2" height="20" fill="{tooltip_border}"/>
        <rect x="336" y="2" width="2" height="20" fill="{tooltip_border}"/>
      </g>
      <text x="170" y="16" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="#55ffff">✦ [Command Block] AI Agent · Lv.MAX ✦</text>
    </g>
    """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Noah0932 Minecraft Tech Stack Hotbar">
  <style>
    @keyframes slotPulse {{ 0%,100% {{ stroke-opacity: 0.35; }} 50% {{ stroke-opacity: 1; }} }}
    .slot-pulse {{ animation: slotPulse 2.2s ease-in-out infinite; }}
  </style>
  {mc_gui_window(w, h, dark)}
  {render_pixel_text("TECH HOTBAR & INVENTORY", 24, 18, px=2, fill=title_col, shadow="#000000" if dark else "#ffffff")}
  {tooltip}
  {"".join(slots_parts)}
</svg>"""


def build_footer_svg(dark: bool) -> str:
    w, h = 900, 84
    border = "#30363d" if dark else "#cbd5e1"
    plate_bg = "rgba(10, 14, 22, 0.82)" if dark else "rgba(20, 26, 36, 0.78)"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Noah0932 Minecraft Footer">
  <defs>
    <clipPath id="footerClip">
      <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="8" ry="8"/>
    </clipPath>
  </defs>
  <style>
    @keyframes oreGlow {{ 0%,100% {{ opacity: 0.7; }} 50% {{ opacity: 1; }} }}
    .ore-glow-1 {{ animation: oreGlow 2.8s ease-in-out infinite; }}
    .ore-glow-2 {{ animation: oreGlow 3.4s ease-in-out 1s infinite; }}
  </style>
  <g clip-path="url(#footerClip)">
    {render_terrain_strip(w, 0, h, dark, seed=932)}
    <g transform="translate(180, 19)">
      <g shape-rendering="crispEdges">
        <rect x="2" y="0" width="536" height="46" fill="#000000" fill-opacity="0.72"/>
        <rect x="0" y="2" width="540" height="42" fill="#000000" fill-opacity="0.72"/>
        <rect x="2" y="2" width="536" height="42" fill="{plate_bg}"/>
        <rect x="2" y="2" width="536" height="2" fill="#64748b" fill-opacity="0.45"/>
      </g>
      <text x="270" y="20" text-anchor="middle" font-family="{FONT_MONO}" font-size="12" font-weight="700" fill="#55ff55">CRAFTED WITH REDSTONE &amp; CODE BY NOAH0932</text>
      <text x="270" y="36" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.5" fill="#e2e8f0">欢迎来我的方块世界做客 · Have a blocky &amp; inspiring day!</text>
    </g>
  </g>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="8" ry="8" fill="none" stroke="{border}" stroke-width="2"/>
</svg>"""


def fetch_github_stats(username: str, token: str) -> dict[str, Any]:
    """Fetch live public stats & weighted language breakdown from GitHub GraphQL API."""
    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          totalCount
          nodes {
            name
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        allPublicRepos: repositories(first: 1, ownerAffiliations: OWNER, privacy: PUBLIC) {
          totalCount
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Noah0932-Minecraft-Profile-Generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")

    user = data["data"]["user"]
    repos = user["repositories"]["nodes"]
    stars = sum(int(r.get("stargazerCount", 0)) for r in repos)
    public_repos = int(user["allPublicRepos"]["totalCount"])
    followers = int(user["followers"]["totalCount"])
    contributions = int(user["contributionsCollection"]["contributionCalendar"]["totalContributions"])

    lang_totals: dict[str, float] = {}
    lang_colors: dict[str, str] = {}
    for repo in repos:
        rname = (repo.get("name") or "").lower()
        if rname in EXCLUDED_LANG_REPOS:
            continue
        for edge in repo.get("languages", {}).get("edges", []):
            size = min(int(edge.get("size", 0)), PER_REPO_LANG_CAP)
            if size <= 0:
                continue
            lname = edge["node"]["name"]
            lang_totals[lname] = lang_totals.get(lname, 0.0) + size
            if edge["node"].get("color"):
                lang_colors[lname] = edge["node"]["color"]

    total_bytes = sum(lang_totals.values()) or 1.0
    sorted_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)[:5]
    top_sum = sum(v for _, v in sorted_langs) or 1.0
    languages = [
        {
            "name": name,
            "pct": round(val * 100.0 / top_sum, 1),
            "color": lang_colors.get(name, "#60a5fa"),
        }
        for name, val in sorted_langs
    ]

    return {
        "stars": stars,
        "contributions": contributions,
        "public_repos": public_repos,
        "followers": followers,
        "languages": languages,
        "updated_date": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d"),
    }


def default_fallback_stats() -> dict[str, Any]:
    return {
        "stars": 19,
        "contributions": 102,
        "public_repos": 14,
        "followers": 11,
        "languages": [
            {"name": "Rust", "pct": 33.0, "color": "#dea584"},
            {"name": "JavaScript", "pct": 31.8, "color": "#f1e05a"},
            {"name": "Java", "pct": 18.6, "color": "#b07219"},
            {"name": "HTML", "pct": 12.1, "color": "#e34c26"},
            {"name": "TypeScript", "pct": 4.5, "color": "#3178c6"},
        ],
        "updated_date": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Minecraft-themed GitHub profile SVGs.")
    parser.add_argument("--username", default=USERNAME)
    parser.add_argument("--out-dir", default="assets")
    parser.add_argument("--stats-only", action="store_true", help="Only generate live stats SVGs")
    parser.add_argument("--static-only", action="store_true", help="Only generate static hero/hotbar/footer SVGs")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not args.stats_only:
        (out_dir / "hero-dark.svg").write_text(build_hero_svg(dark=True), encoding="utf-8")
        (out_dir / "hero-light.svg").write_text(build_hero_svg(dark=False), encoding="utf-8")
        (out_dir / "hotbar-dark.svg").write_text(build_hotbar_svg(dark=True), encoding="utf-8")
        (out_dir / "hotbar-light.svg").write_text(build_hotbar_svg(dark=False), encoding="utf-8")
        (out_dir / "footer-dark.svg").write_text(build_footer_svg(dark=True), encoding="utf-8")
        (out_dir / "footer-light.svg").write_text(build_footer_svg(dark=False), encoding="utf-8")
        print(f"Generated static Minecraft SVGs in {out_dir}")

    if not args.static_only:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
        if token:
            try:
                stats = fetch_github_stats(args.username, token)
                print(f"Fetched live GitHub stats for {args.username}: {stats}")
            except (urllib.error.URLError, RuntimeError, KeyError) as exc:
                print(f"Warning: failed to fetch live GitHub stats ({exc}); using fallback.")
                stats = default_fallback_stats()
        else:
            print("No GITHUB_TOKEN found; using fallback stats.")
            stats = default_fallback_stats()

        (out_dir / "stats-dark.svg").write_text(build_stats_svg(stats, dark=True), encoding="utf-8")
        (out_dir / "stats-light.svg").write_text(build_stats_svg(stats, dark=False), encoding="utf-8")
        print(f"Generated live stats SVGs in {out_dir}")


if __name__ == "__main__":
    main()
