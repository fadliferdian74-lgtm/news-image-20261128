"""Build the news-image-20261128 broadsheet.

Authored fresh in this session for Saturday 28 November 2026.
Renders one 1024x1024 PNG (entry.png) from an SVG page drawn in code:
cream broadsheet, 13 illustrated panels, dot-grid world map, 23 more
stories, a date-check box. No network, no files read at build time.
"""
import math
import os
import random
from xml.sax.saxutils import escape

from PIL import Image, ImageFont
import cairosvg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "entry.png")

PAPER = "#f7f2e7"
INK = "#1a2332"
RED = "#b33a2b"
CREAM2 = "#efe6cf"
RULE = "#c8b184"

PAGE = 2048
M = 44                      # page margin
CW = PAGE - 2 * M           # content width = 1960

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
_FONTS = {}


def _font(path, size):
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]


def _measure(text, size, bold=False, serif=False):
    name = "DejaVuSerif-Bold.ttf" if (serif and bold) else \
        "DejaVuSerif.ttf" if serif else \
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return _font(os.path.join(FONT_DIR, name), size).getlength(text)


def _fam(bold=False, serif=False):
    if serif:
        return "DejaVu Serif, serif"
    return "DejaVu Sans, sans-serif"


def wrap(text, size, width, bold=False, serif=False):
    """Greedy word wrap measured with the real font; returns line list."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if _measure(trial, size, bold, serif) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- svg bits

def _f(v):
    return "%.1f" % v


def rect(x, y, w, h, fill, op=1.0):
    return ('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" opacity="%s"/>'
            % (_f(x), _f(y), _f(w), _f(h), fill, op))


def rrect(x, y, w, h, r, fill, op=1.0):
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" opacity="%s"/>'
            % (_f(x), _f(y), _f(w), _f(h), _f(r), fill, op))


def circ(cx, cy, r, fill, op=1.0):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s" opacity="%s"/>' % (
        _f(cx), _f(cy), _f(r), fill, op)


def ell(cx, cy, rx, ry, fill, op=1.0):
    return ('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s" opacity="%s"/>'
            % (_f(cx), _f(cy), _f(rx), _f(ry), fill, op))


def poly(points, fill, op=1.0):
    pts = " ".join("%s,%s" % (_f(x), _f(y)) for x, y in points)
    return '<polygon points="%s" fill="%s" opacity="%s"/>' % (pts, fill, op)


def pth(d, fill, stroke=None, sw=0, op=1.0):
    s = '<path d="%s" fill="%s" opacity="%s"' % (d, fill, op)
    if stroke:
        s += (' stroke="%s" stroke-width="%s" stroke-linecap="round" '
              'stroke-linejoin="round"' % (stroke, sw))
    return s + "/>"


def ln(x1, y1, x2, y2, stroke, sw=4, op=1.0):
    return ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round" opacity="%s"/>'
            % (_f(x1), _f(y1), _f(x2), _f(y2), stroke, sw, op))


def tx(x, y, s, size, fill=INK, anchor="start", bold=False, serif=False,
       ls=None):
    a = ('<text x="%s" y="%s" text-anchor="%s" font-family="%s" font-size="%s" '
         'font-weight="%s" fill="%s"'
         % (_f(x), _f(y), anchor, _fam(bold, serif), size,
            "bold" if bold else "normal", fill))
    if ls is not None:
        a += ' letter-spacing="%s"' % _f(ls)
    return a + ">%s</text>" % escape(s)


def grad(uid, top, bottom):
    return ('<linearGradient id="%s" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
            '</linearGradient>' % (uid, top, bottom))


def grad_rect(uid, top, bottom, w, h):
    return ('<defs>%s</defs><rect width="%s" height="%s" fill="url(#%s)"/>'
            % (grad(uid, top, bottom), _f(w), _f(h), uid))


def puffs(cx, cy, r, color, seed=3, spread=2.4, op=0.9):
    rng = random.Random(seed)
    out = []
    n = 7
    for i in range(n):
        t = i / (n - 1) - 0.5
        px = cx + t * r * spread
        py = cy + rng.uniform(-0.16, 0.16) * r - abs(t) * r * 0.22
        pr = r * rng.uniform(0.62, 1.05) * (1 - abs(t) * 0.25)
        out.append(circ(px, py, pr, color, op))
    return "".join(out)


def flame(cx, base, w, h, fill):
    d = ('M%s,%s C %s,%s %s,%s %s,%s C %s,%s %s,%s %s,%s Z'
         % (_f(cx - w / 2), _f(base), _f(cx - w / 2), _f(base - h * 0.45),
            _f(cx - w * 0.16), _f(base - h * 0.60), _f(cx + w * 0.14), _f(base - h),
            _f(cx + w * 0.36), _f(base - h * 0.58), _f(cx + w / 2), _f(base - h * 0.40),
            _f(cx + w / 2), _f(base)))
    return pth(d, fill)


def star(cx, cy, r_out, r_in, n=12, rot=-90):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180.0 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def head(cx, base, r, color=INK):
    """Standing-silhouette head + shoulders, base at feet line."""
    bw = r * 1.9
    body = ('M%s,%s L%s,%s A%s,%s 0 0 1 %s,%s L%s,%s Z'
            % (_f(cx - bw), _f(base), _f(cx - bw), _f(base - r * 2.6),
               _f(bw), _f(bw), _f(cx + bw), _f(base - r * 2.6),
               _f(cx + bw), _f(base)))
    return pth(body, color) + circ(cx, base - r * 3.4, r, color)


VW, VH = 620, 190   # scene viewport


# ---------------------------------------------------------------- story data
# Panels: (headline, summary, chip). Chip names the story's sources.
PANELS = [
    ("M5.0 QUAKE SHAKES LOS ANGELES",
     "A magnitude 5.0 quake struck off Manhattan Beach at 9:30 a.m., "
     "with a M4.5 aftershock and 40+ tremors. Ceiling tiles fell at LAX; "
     "no major damage.",
     "CONFIRMED \u00b7 CNN \u00b7 AP \u00b7 USA TODAY"),
    ("SAUDI DEFENCES STOP HOUTHI MISSILES",
     "Saudi defences intercepted Houthi projectiles, including a cruise "
     "missile aimed at Riyadh. The Houthis claimed strikes on the airport "
     "and energy sites.",
     "CONFIRMED \u00b7 Reuters \u00b7 AP"),
    ("RUSSIAN DRONES KILL AT LEAST 10 IN UKRAINE",
     "Drone attacks killed at least 10 across Ukraine: one dead in Kyiv, "
     "seven in Nizhyn. Russia said it downed 1,246 Ukrainian drones "
     "overnight.",
     "CONFIRMED \u00b7 AP \u00b7 The Independent \u00b7 Kyiv24"),
    ("MYANMAR STRIKE ON SCHOOL KILLS AT LEAST 30",
     "A military airstrike hit a school and monastery in Sinbaungwe during "
     "a ceremony, killing at least 30. First reported today; the strike "
     "itself was Thursday 26 Nov.",
     "CONFIRMED \u00b7 Reuters \u00b7 The Business Standard"),
    ("BLAST BESIDE AFGHAN SCHOOL KILLS 10",
     "An explosion at a mining depot beside a school in Kunar killed 10 "
     "and injured 110, mostly children. Early reports put the toll lower.",
     "CONFIRMED \u00b7 CNN \u00b7 Reuters \u00b7 AP"),
    ("TAIWAN VOTES: DPP DOUBLES ITS SEATS",
     "The ruling DPP won 10 of 22 mayor and county posts, doubling its 5, "
     "while the KMT held Taipei, New Taipei and Taoyuan. Turnout 65.0%.",
     "CONFIRMED \u00b7 Wikipedia \u00b7 Focus Taiwan \u00b7 Taiwan News"),
    ("TAIWAN VOTES TO END NUCLEAR-FREE POLICY",
     "Referendum No. 22 passed: 7,434,677 yes (62.0%) to 4,557,768 no, "
     "clearing the 25% threshold. Any restarts still depend on safety checks.",
     "CONFIRMED \u00b7 Taipei Times \u00b7 Focus Taiwan (CNA)"),
    ("NETANYAHU OFFERS RIVAL FIRST TURN AS PM",
     "Netanyahu offered Gadi Eisenkot the first turn as premier in a "
     "rotating unity government after the inconclusive 27 Oct election. "
     "They meet Sunday.",
     "CONFIRMED \u00b7 Reuters \u00b7 CNN \u00b7 The Times"),
    ("IRAN SAYS IT DOWNED DRONE OVER HORMUZ",
     "Iran's army said it shot down an \u201cenemy\u201d drone over the "
     "Strait of Hormuz and said the strait stays closed. The claim is "
     "Iranian-only and unconfirmed.",
     "REPORTED \u00b7 Press TV \u00b7 Anadolu \u00b7 MEM"),
    ("LABOR ROUTED IN VICTORIA AFTER 12 YEARS",
     "The Liberal\u2013National coalition won a landslide in Victoria; "
     "Premier Ben Carroll conceded and lost his own seat. Jess Wilson, 36, "
     "is set to lead.",
     "CONFIRMED \u00b7 Xinhua \u00b7 Al Jazeera \u00b7 Arab News"),
    ("BLACK FRIDAY ONLINE SALES HIT $13.1BN",
     "US online spending hit a record $13.1bn on Black Friday, up 11.1% "
     "on last year, beating Adobe's $12.9bn forecast. AI-driven traffic "
     "doubled.",
     "CONFIRMED \u00b7 Reuters \u00b7 Fox Business"),
    ("EL NI\u00d1O FLOODS HIT PERU AND ECUADOR",
     "Record rain flooded northern Peru and coastal Ecuador: 34 dead in "
     "Ecuador since late August, 47,000 affected; a hospital moved "
     "patients in Piura.",
     "CONFIRMED \u00b7 AFP \u00b7 Al Jazeera \u00b7 Euronews"),
    ("ALBANIA PROTEST TURNS VIOLENT",
     "Thousands protested in Tirana on Independence Day demanding the PM "
     "quit over corruption. Police used water cannon and tear gas; injury "
     "counts disputed: 8 to 35+.",
     "CONFIRMED \u00b7 Reuters \u00b7 AP"),
]

# Also-on: (number, headline, sources line)
ALSO = [
    (14, "Greece: 2 dead, 41 rescued off Gavdos; 1,000+ migrants ashore off Crete",
     "Reuters \u00b7 AP"),
    (15, "Ukraine strikes three Russian oil sites overnight",
     "Ukrinform \u00b7 112.ua"),
    (16, "Court rejects Argentina bid to halt Falklands oil drilling, 18\u20133",
     "Reuters \u00b7 CNN \u00b7 UN News"),
    (17, "Coalition strikes hit Sanaa, wounding about 15",
     "AP \u00b7 Insight Intl \u2014 Houthi-reported"),
    (18, "Honduras bus crash kills at least 9, injures 28",
     "Reuters \u00b7 Reuters"),
    (19, "Palmeiras win fourth Copa Libertadores, 1\u20130",
     "Reuters \u00b7 FIFA"),
    (20, "Real Madrid stunned 2\u20131 by Alav\u00e9s at the Bernab\u00e9u",
     "Reuters \u00b7 USA Today \u00b7 SuperSport"),
    (21, "Kabayel keeps WBC belt with two-round TKO",
     "Reuters \u00b7 Sky Sports \u00b7 AP"),
    (22, "Bloodline win WarGames; The Rock returns in Houston",
     "USA Today \u00b7 Sports Illustrated"),
    (23, "Mexico women reach 2027 World Cup and LA28 Olympics",
     "Reuters \u00b7 FIFA \u00b7 USA Today"),
    (24, "Brentford thrash Manchester United 4\u20130 at Old Trafford",
     "Reuters \u00b7 The Times \u00b7 NBC Sports"),
    (25, "France marches: turnout sharply down at 44,500",
     "Reuters \u00b7 Particle News"),
    (26, "India and Denmark adopt five-year action plan",
     "ANI \u00b7 PTI"),
    (27, "Eight countries urge Palestinian elections by early 2027",
     "Reuters \u00b7 Devdiscourse"),
    (28, "Sri Lanka panel to study 1983 Black July riots",
     "Pulse Line \u00b7 Asia Daily \u00b7 The Hindu"),
    (29, "Karthigai Deepam lit at Thiruparankundram under court order",
     "Daily Jagran (ANI) \u00b7 Hindusthan Samachar"),
    (30, "IFFI closes: Golden Peacock to \u201cAqu\u00ed\u201d; Best Actor to Rishab Shetty",
     "PIB India \u00b7 Variety India"),
    (31, "Kerala court acquits director Liju Krishna in 2022 rape case",
     "Cinema Express \u00b7 Mirror Now"),
    (32, "UN chief condemns Kuwait drone attack that killed two Italians",
     "IANS \u00b7 QNA \u2014 condemnation is the 28 Nov news"),
    (33, "Musk: Google wants to rent more SpaceX compute",
     "Reuters \u00b7 TBS News"),
    (34, "China's J-35A stealth fighter arrives at Zhuhai airshow",
     "Global Times \u00b7 Xinhua"),
    (35, "SpaceX USSF-380 launch scrubbed, retargeted to Sunday",
     "Spaceflight Now \u00b7 Vandenberg SFB"),
    (36, "MSF condemns Gaza clinic strike; IDF names the dead",
     "Reuters \u00b7 AFP \u2014 condemnation is the 28 Nov news"),
]

# Map pins: (story no., lon, lat) — 1-13 numbered; 14-36 small dots.
PINS = [
    (1, -118.41, 33.88), (2, 46.68, 24.71), (3, 30.52, 50.45),
    (4, 95.00, 19.50), (5, 71.15, 34.87), (6, 121.56, 25.03),
    (7, 121.56, 25.03), (8, 35.21, 31.77), (9, 56.30, 26.50),
    (10, 144.96, -37.81), (11, -74.01, 40.71), (12, -80.63, -5.19),
    (13, 19.82, 41.33),
]
DOTS = [
    (14, 24.08, 34.83), (15, 50.15, 53.20), (16, 9.99, 53.55),
    (17, 44.21, 15.35), (18, -87.64, 14.45), (19, -56.15, -34.89),
    (20, -3.69, 40.45), (21, 6.77, 51.26), (22, -95.37, 29.76),
    (23, -97.10, 32.56), (24, -2.29, 53.46), (25, 2.35, 48.86),
    (26, 77.21, 28.61), (27, 2.35, 48.86), (28, 79.86, 6.93),
    (29, 78.07, 9.88), (30, 73.83, 15.49), (31, 76.27, 9.93),
    (32, 47.98, 29.38), (33, -118.33, 33.92), (34, 113.58, 22.27),
    (35, -120.57, 34.73), (36, 34.44, 31.52),
]

UTC = [
    ("05:30", "Blast beside Afghan school, Kunar"),
    ("11:48", "Explosions in Kyiv; woman killed"),
    ("16:49", "Iran says drone downed over Hormuz"),
    ("17:30", "M5.0 quake off Los Angeles"),
    ("EVE", "Taiwan votes counted: DPP doubles seats"),
    ("EVE", "Labor routed in Victoria, Australia"),
    ("EVE", "Real Madrid fall 2\u20131; Kabayel keeps belt"),
    ("EVE", "Bloodline win WarGames, Houston"),
]

NUMBERS = [
    ("5.0", "magnitude of the Los Angeles quake"),
    ("$13.1bn", "record Black Friday online sales"),
    ("1,246", "Ukrainian drones Russia said it downed"),
    ("62.0%", "yes vote, Taiwan nuclear referendum"),
    ("65.0%", "turnout, Taiwan local elections"),
    ("40,279", "record crowd, WWE Survivor Series"),
]

REGIONS = [
    ("ASIA", "11"), ("EUROPE", "9"), ("NORTH AMERICA", "7"),
    ("MIDDLE EAST", "6"), ("SOUTH AMERICA", "2"), ("OCEANIA", "1"),
]


# ---------------------------------------------------------------- scenes
# Each scene is drawn in a 620x190 viewport, flat editorial style:
# sky, far masses, subject, foreground, tinted ground shadow.

def scene_quake():
    o = [grad_rect("sq", "#e3e7ea", "#f2ead8", VW, VH)]
    o.append(rect(0, 78, VW, 62, "#ccd2cc"))
    for bx, bw, bh in ((16, 52, 46), (84, 40, 62), (470, 56, 54), (540, 44, 40)):
        o.append(rect(bx, 140 - bh, bw, bh, "#b9c0bd"))
    o.append(ell(310, 152, 250, 9, "#8a7a56", 0.30))
    o.append('<g transform="rotate(-5 168 140)">')
    o.append(rect(118, 62, 100, 78, "#d9cfb2"))
    o.append(rect(118, 62, 100, 8, "#8a7a5c"))
    for wy in (78, 98, 118):
        for wx in (132, 162, 192):
            o.append(rect(wx, wy, 14, 12, "#35507a", 0.85))
    o.append("</g>")
    o.append(rect(248, 44, 110, 96, "#e0d6ba"))
    o.append(rect(248, 44, 110, 8, "#8a7a5c"))
    for wy in (62, 84, 106, 124):
        for wx in (262, 292, 322):
            o.append(rect(wx, wy, 14, 12, "#35507a", 0.85))
    o.append(pth("M312,52 L298,80 L316,100 L300,124 L312,140",
                 "none", stroke=INK, sw=4))
    o.append('<g transform="rotate(4 428 140)">')
    o.append(rect(382, 72, 96, 68, "#cfc2a2"))
    o.append(rect(382, 72, 96, 8, "#8a7a5c"))
    for wy in (88, 108, 124):
        for wx in (396, 426, 452):
            o.append(rect(wx, wy, 14, 12, "#35507a", 0.85))
    o.append("</g>")
    o.append(poly([(0, 140), (296, 140), (282, 190), (0, 190)], "#9a8a68"))
    o.append(poly([(330, 140), (620, 140), (620, 190), (318, 190)], "#8f7f5e"))
    o.append(poly([(296, 140), (312, 156), (300, 168), (318, 190),
                   (282, 190), (292, 166), (282, 154)], "#3a3348"))
    o.append(poly([(238, 154), (258, 154), (248, 144)], "#8a7a5c"))
    o.append(poly([(352, 160), (372, 160), (362, 150)], "#7d6f52"))
    o.append(puffs(168, 136, 13, "#d8cbb2", seed=61, op=0.8))
    o.append(puffs(452, 138, 12, "#d8cbb2", seed=62, op=0.8))
    return "".join(o)


def scene_missile():
    o = [grad_rect("sm", "#1d2b45", "#4a5a7d", VW, VH)]
    rng = random.Random(7)
    for _ in range(22):
        o.append(circ(rng.uniform(10, 610), rng.uniform(8, 70),
                      rng.uniform(1.0, 2.0), "#ffffff", 0.7))
    o.append(circ(540, 34, 18, "#f2c14e", 0.85))
    base = 158
    for bx, bw, bh in ((8, 62, 52), (78, 44, 74), (130, 70, 42), (392, 58, 64),
                       (458, 40, 46), (506, 66, 80), (578, 40, 54)):
        o.append(rect(bx, base - bh, bw, bh, "#141d2c"))
        for wy in range(base - bh + 10, base - 12, 16):
            for wx in range(bx + 9, bx + bw - 8, 15):
                if rng.random() < 0.4:
                    o.append(rect(wx, wy, 5, 6, "#f2c14e", 0.9))
    o.append(rect(0, 158, VW, 32, "#0e1526"))
    # interceptor burst, upper left
    o.append(poly(star(150, 52, 34, 17), "#f7d774"))
    o.append(poly(star(150, 52, 20, 10, rot=-74), "#fdf3d0"))
    o.append(circ(150, 52, 6, "#fdf3d0"))
    # incoming missile, diagonal, nose down-right with flame trail
    o.append('<g transform="rotate(38 420 78)">')
    o.append(rect(392, 70, 66, 12, "#f4ecd9"))
    o.append(poly([(458, 70), (476, 76), (458, 82)], RED))
    o.append(rect(392, 70, 10, 12, "#35507a"))
    o.append(flame(392, 76, 10, 34, "#e2703a"))
    o.append(flame(392, 76, 6, 24, "#f7d774"))
    o.append("</g>")
    o.append(pth("M180,60 C 260,44 330,52 408,70", "none",
                 stroke="#f7d774", sw=3, op=0.7))
    return "".join(o)


def scene_blast_city():
    o = [grad_rect("sb", "#463a5e", "#d98a54", VW, VH)]
    rng = random.Random(5)
    for _ in range(14):
        o.append(circ(rng.uniform(8, 612), rng.uniform(6, 50),
                      rng.uniform(1.0, 1.8), "#ffffff", 0.55))
    o.append(puffs(310, 40, 26, "#57465e", seed=51, spread=2.8))
    o.append(puffs(228, 56, 18, "#6e5a6e", seed=52))
    o.append(puffs(398, 58, 19, "#6e5a6e", seed=53))
    base = 150
    for bx, bw, bh in ((8, 62, 52), (78, 44, 74), (130, 70, 42), (392, 58, 64),
                       (458, 40, 46), (506, 66, 80), (578, 40, 54)):
        o.append(rect(bx, base - bh, bw, bh, "#2c2440"))
        for wy in range(base - bh + 10, base - 12, 16):
            for wx in range(bx + 9, bx + bw - 8, 15):
                if rng.random() < 0.4:
                    o.append(rect(wx, wy, 5, 6, "#f2c14e", 0.9))
    o.append(ell(310, 156, 250, 9, "#33203a", 0.45))
    o.append(poly(star(310, 96, 72, 36), "#e2703a"))
    o.append(poly(star(310, 96, 50, 26, rot=-74), "#f09a4e"))
    o.append(poly(star(310, 96, 30, 16, rot=-98), "#f7d774"))
    o.append(circ(310, 96, 13, "#fdf3d0"))
    for _ in range(10):
        a = rng.uniform(-0.4, math.pi + 0.4)
        r = rng.uniform(66, 92)
        o.append(circ(310 + r * math.cos(a), 96 + r * math.sin(a) * 0.72,
                      rng.uniform(1.6, 3.0), "#f7d774", 0.9))
    o.append(rect(0, 164, VW, 26, "#1d1830"))
    o.append(poly([(30, 164), (88, 142), (146, 164)], "#1d1830"))
    o.append(poly([(452, 164), (520, 138), (588, 164)], "#1d1830"))
    return "".join(o)


def scene_blast_school():
    o = [grad_rect("ss", "#dcebf2", "#f6efdd", VW, VH)]
    o.append(circ(528, 32, 18, "#f2c14e", 0.85))
    o.append(puffs(120, 34, 13, "#ffffff", seed=21, op=0.95))
    o.append(puffs(150, 52, 30, "#8d7683", seed=81, spread=2.6))
    o.append(puffs(470, 48, 26, "#6e5a6e", seed=82, spread=2.6))
    # school block, long and low
    o.append(rect(90, 104, 440, 62, "#e0d6ba"))
    o.append(rect(90, 104, 440, 10, "#8a7a5c"))
    o.append(poly([(90, 104), (530, 104), (512, 88), (108, 88)], "#b33a2b"))
    for wx in range(108, 520, 34):
        o.append(rect(wx, 122, 18, 16, "#35507a", 0.9))
    o.append(rect(296, 138, 28, 28, "#4a3f30"))
    o.append(rect(60, 166, 500, 24, "#9a8a68"))
    o.append(ell(310, 172, 230, 8, "#7d6f52", 0.35))
    # explosion bursting above the roof, right of centre
    o.append(poly(star(420, 62, 52, 26), "#e2703a"))
    o.append(poly(star(420, 62, 34, 18, rot=-74), "#f09a4e"))
    o.append(poly(star(420, 62, 20, 11, rot=-98), "#f7d774"))
    o.append(circ(420, 62, 9, "#fdf3d0"))
    rng = random.Random(83)
    for _ in range(8):
        a = rng.uniform(-0.3, math.pi + 0.3)
        r = rng.uniform(48, 66)
        o.append(circ(420 + r * math.cos(a), 62 + r * math.sin(a) * 0.7,
                      rng.uniform(1.6, 2.8), "#f7d774", 0.9))
    # flag on the school roof
    o.append(ln(120, 60, 120, 90, INK, 3))
    o.append(poly([(120, 60), (152, 66), (120, 74)], RED))
    return "".join(o)


def scene_blast_depot():
    o = [grad_rect("sd", "#e8d9b8", "#d9c9a8", VW, VH)]
    o.append(rect(0, 158, VW, 32, "#9a8a68"))
    o.append(rect(0, 152, VW, 7, "#b3a37e"))
    # small school at right
    o.append(rect(452, 116, 120, 42, "#e0d6ba"))
    o.append(rect(452, 116, 120, 7, "#8a7a5c"))
    o.append(poly([(452, 116), (572, 116), (560, 104), (464, 104)], "#35507a"))
    for wx in (466, 496, 526):
        o.append(rect(wx, 128, 14, 12, "#35507a", 0.9))
    # depot sheds at left
    o.append(rect(30, 128, 70, 30, "#b3a37e"))
    o.append(poly([(30, 128), (100, 128), (92, 116), (38, 116)], "#8a7a5c"))
    o.append(rect(116, 136, 56, 22, "#c9bb9c"))
    # fireball over the depot
    o.append(puffs(250, 52, 30, "#57465e", seed=91, spread=2.6))
    o.append(flame(250, 158, 120, 96, "#d94f30"))
    o.append(flame(250, 158, 84, 70, "#f07f3c"))
    o.append(flame(250, 158, 52, 46, "#f7b733"))
    o.append(flame(250, 158, 26, 26, "#fde9b8"))
    rng = random.Random(93)
    for _ in range(10):
        o.append(circ(rng.uniform(180, 330), rng.uniform(30, 90),
                      rng.uniform(1.6, 3.0), "#f7b733", 0.85))
    o.append(puffs(250, 150, 22, "#8d7683", seed=94, op=0.85))
    o.append(poly([(330, 158), (350, 158), (340, 148)], "#7d6f52"))
    o.append(poly([(180, 162), (202, 162), (191, 152)], "#8a7a5c"))
    return "".join(o)


def scene_vote_box():
    o = [rect(0, 0, VW, VH, "#e6dcc4")]
    o.append(rect(0, 0, VW, 44, "#ded0ac"))
    o.append(rect(0, 42, VW, 5, "#c8b184"))
    o.append(circ(90, 26, 14, "#f2c14e", 0.9))
    o.append(circ(530, 24, 11, "#f2c14e", 0.7))
    # ballot box, centre
    o.append(ell(310, 158, 150, 10, "#8a7a56", 0.30))
    o.append(poly([(250, 108), (370, 108), (356, 156), (264, 156)], RED))
    o.append(rect(238, 96, 144, 14, "#8a2f22"))
    o.append(rect(296, 99, 28, 7, "#1a2332"))
    # hand dropping a ballot from above
    o.append('<g transform="rotate(18 310 52)">')
    o.append(rect(300, 18, 20, 34, "#e8c39a"))
    o.append(rect(296, 46, 28, 12, "#e8c39a"))
    o.append("</g>")
    o.append(poly([(292, 58), (328, 58), (324, 92), (296, 92)], "#f7f2e7"))
    o.append(ln(300, 76, 320, 76, INK, 3))
    # big check mark on the box front
    o.append(pth("M282,132 L298,146 L334,116", "none", stroke="#f7f2e7", sw=7))
    # crowd heads along the bottom
    for i, cx in enumerate((60, 130, 200, 420, 490, 560)):
        o.append(head(cx, 190, 13 + (i % 2) * 2))
    o.append(rect(0, 176, VW, 14, "#c9b184", 0.55))
    return "".join(o)


def scene_reactor():
    o = [grad_rect("sr", "#e8d9b8", "#d9c9a8", VW, VH)]
    o.append(rect(0, 158, VW, 32, "#9a8a68"))
    o.append(rect(0, 152, VW, 7, "#b3a37e"))
    o.append(ell(210, 164, 140, 9, "#7d6f52", 0.35))
    # cooling tower, hyperbola silhouette
    o.append(pth("M150,158 C162,124 166,104 163,76 L257,76 "
                 "C254,104 258,124 270,158 Z", "#ddd3ba"))
    o.append(ell(210, 76, 47, 8, "#b7ab8d"))
    o.append(ell(210, 78, 39, 6, "#8f8468"))
    o.append(puffs(210, 56, 20, "#f0e9da", seed=41, op=0.95))
    o.append(puffs(210, 34, 15, "#f0e9da", seed=42, op=0.85))
    # reactor dome
    o.append(rect(330, 118, 150, 40, "#c9bb9c"))
    o.append(pth("M330,118 A75,44 0 0 1 480,118 Z", "#efe6d0"))
    o.append(rect(330, 118, 150, 6, "#8a7a5c"))
    o.append(rect(398, 66, 14, 16, "#4a3f30"))
    o.append(puffs(405, 50, 11, "#e6dcc4", seed=43))
    for wx in (348, 384, 420, 452):
        o.append(rect(wx, 130, 16, 14, "#35507a", 0.85))
    # fence posts
    for fx in range(20, 620, 44):
        o.append(ln(fx, 140, fx, 158, "#4a3f30", 3))
    o.append(ln(20, 146, 600, 146, "#4a3f30", 2, 0.8))
    return "".join(o)


def scene_summit():
    o = [rect(0, 0, VW, VH, "#e9dfc9")]
    o.append(rect(0, 0, VW, 120, "#eee2c8"))
    o.append(rect(0, 120, VW, 70, "#b39c72"))
    o.append(rect(0, 116, VW, 5, "#c8b184"))
    o.append(rect(30, 74, 560, 44, "#e2d2aa"))
    o.append(rect(30, 74, 560, 4, "#cbb384"))
    # two flags behind the table
    for fx, c1, c2 in ((150, "#35507a", "#f7f2e7"), (400, "#b33a2b", "#f7f2e7")):
        o.append(ln(fx, 16, fx, 76, INK, 4))
        o.append(pth("M%s,18 C %s,12 %s,24 %s,18 C %s,30 %s,26 %s,34 L%s,40 "
                     "C %s,32 %s,30 %s,36 Z"
                     % (_f(fx), _f(fx + 18), _f(fx + 38), _f(fx + 56),
                        _f(fx + 38), _f(fx + 18), _f(fx), _f(fx),
                        _f(fx + 18), _f(fx + 38), _f(fx + 56)), c1))
        if c2:
            o.append(pth("M%s,26 C %s,20 %s,32 %s,26 L%s,32 C %s,38 %s,28 %s,34 Z"
                         % (_f(fx), _f(fx + 18), _f(fx + 38), _f(fx + 56),
                            _f(fx + 56), _f(fx + 38), _f(fx + 18), _f(fx)), c2, op=0.9))
    o.append(ell(310, 164, 260, 11, "#7d6440", 0.35))
    o.append(poly([(70, 118), (550, 118), (576, 140), (44, 140)], "#7a4a35"))
    # two seated figures facing each other across the table
    for cx in (230, 390):
        bw = 26
        o.append(pth("M%s,140 A%s,%s 0 0 1 %s,140 Z"
                     % (_f(cx - bw), _f(bw), _f(bw * 0.92), _f(cx + bw)), INK))
        o.append(circ(cx, 140 - bw * 0.92 - 12, 11, INK))
    o.append(rect(44, 140, 532, 18, "#5f3826"))
    o.append(rect(44, 140, 532, 4, "#8a5a3b"))
    # name plates and a handshake pair of hands above the table
    o.append(rrect(217, 124, 26, 7, 2, PAPER, 0.95))
    o.append(rrect(377, 124, 26, 7, 2, PAPER, 0.95))
    o.append(poly([(296, 118), (310, 110), (324, 118), (310, 126)], "#e8c39a"))
    return "".join(o)


def scene_drone():
    o = [grad_rect("sd9", "#dcebf2", "#f6efdd", VW, VH)]
    o.append(circ(528, 32, 18, "#f2c14e", 0.85))
    o.append(puffs(120, 32, 12, "#ffffff", seed=21, op=0.95))
    # strait cliffs left and right
    o.append(poly([(0, 70), (120, 96), (150, 190), (0, 190)], "#8a7a5c"))
    o.append(poly([(620, 70), (500, 96), (470, 190), (620, 190)], "#9a8a68"))
    o.append(poly([(0, 70), (60, 82), (120, 96), (90, 70)], "#b3a37e"))
    o.append(poly([(620, 70), (560, 82), (500, 96), (530, 70)], "#b3a37e"))
    # sea
    o.append(rect(120, 120, 380, 70, "#2f6f8f"))
    o.append(rect(120, 150, 380, 40, "#27607e"))
    o.append(ell(310, 158, 180, 8, "#1d4e66", 0.45))
    # small tanker below
    o.append(poly([(252, 138), (368, 138), (352, 152), (268, 152)], "#22314a"))
    o.append(poly([(268, 152), (352, 152), (346, 158), (274, 158)], RED))
    o.append(rect(300, 126, 26, 12, "#eef0ea"))
    o.append(rect(300, 126, 26, 4, "#c8553d"))
    # quadcopter drone, centre sky
    cx, cy = 310, 58
    o.append(rect(cx - 34, cy - 6, 68, 12, INK))
    o.append(rect(cx - 8, cy - 6, 16, 20, "#3a4f6e"))
    o.append(circ(cx, cy + 16, 4, RED))
    for ax in (cx - 34, cx + 34):
        o.append(ln(ax, cy - 6, ax, cy - 22, INK, 3))
        o.append(ell(ax, cy - 24, 26, 3, "#8a97a8"))
    o.append(pth("M%s,%s L%s,%s" % (_f(cx - 20), _f(cy + 22), _f(cx - 6), _f(cy + 44)),
                 "none", stroke=RED, sw=3, op=0.8))
    o.append(pth("M%s,%s L%s,%s" % (_f(cx + 20), _f(cy + 22), _f(cx + 6), _f(cy + 44)),
                 "none", stroke=RED, sw=3, op=0.8))
    return "".join(o)


def scene_vote_arc():
    o = [rect(0, 0, VW, VH, "#e6dcc4")]
    o.append(rect(0, 0, VW, 40, "#ded0ac"))
    o.append(rect(0, 38, VW, 5, "#c8b184"))
    cx, cy = 310, 216
    parties = [(195, 262, RED), (262, 288, "#d9a441"), (288, 345, "#35507a")]
    for ring, r in enumerate((76, 96, 116, 136)):
        a = 196.0
        while a <= 344.0:
            x = cx + r * math.cos(math.radians(a))
            y = cy + r * math.sin(math.radians(a))
            col = next(c for lo, hi, c in parties if lo <= a < hi)
            o.append('<g transform="rotate(%s %s %s)">%s</g>'
                     % (_f(a + 90), _f(x), _f(y), rrect(x - 6, y - 4, 12, 8, 3, col)))
            a += 10.5 - ring * 0.9
    o.append(ell(cx, 172, 66, 13, "#c9b184"))
    o.append(ell(cx, 174, 50, 6, "#8a7a56", 0.3))
    o.append(rrect(cx - 26, 152, 52, 12, 3, "#6e4230"))
    o.append(rrect(cx - 40, 44, 80, 20, 4, RED))
    o.append(tx(cx, 59, "VOTE", 14, PAPER, anchor="middle", bold=True))
    return "".join(o)


def scene_chart():
    o = [rect(0, 0, VW, VH, "#141d2c")]
    for gx in range(80, VW, 92):
        o.append(ln(gx, 16, gx, 168, "#26334a", 2))
    for gy in (46, 88, 130):
        o.append(ln(30, gy, 590, gy, "#26334a", 2))
    pts = [(44, 152), (130, 136), (196, 144), (268, 108),
           (330, 118), (402, 80), (472, 90), (548, 44)]
    area = pts + [(548, 168), (44, 168)]
    o.append(poly(area, "#35b57a", 0.16))
    d = "M" + " L".join("%s,%s" % (_f(x), _f(y)) for x, y in pts)
    o.append(pth(d, "none", stroke="#35b57a", sw=6))
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    ang = math.atan2(y1 - y0, x1 - x0)
    ah = [(x1 + 18 * math.cos(ang - 2.65), y1 + 18 * math.sin(ang - 2.65)),
          (x1 + 18 * math.cos(ang + 2.65), y1 + 18 * math.sin(ang + 2.65))]
    o.append(poly([(x1 + 12 * math.cos(ang), y1 + 12 * math.sin(ang))] + ah, "#35b57a"))
    o.append(circ(x1, y1, 7, "#35b57a"))
    o.append(circ(x1, y1, 3, "#f2ede0"))
    o.append(ln(30, 168, 590, 168, "#3c4c68", 3))
    o.append(tx(150, 36, "$13.1bn", 30, "#f2ede0", bold=True))
    o.append(tx(44, 184, "BLACK FRIDAY ONLINE SALES", 11, "#93a5bd"))
    return "".join(o)


def scene_flood():
    o = [grad_rect("sf", "#46536c", "#7d8ba0", VW, VH)]
    o.append(puffs(150, 34, 30, "#5d6c86", seed=31, spread=2.2))
    o.append(puffs(360, 28, 34, "#667691", seed=32, spread=2.2))
    o.append(puffs(520, 40, 26, "#5d6c86", seed=33, spread=2.0))
    # half-submerged houses
    for hx, hw, hh in ((28, 120, 46), (196, 150, 58), (392, 118, 42), (520, 92, 52)):
        o.append(poly([(hx - 8, 148), (hx + hw / 2, 148 - hh), (hx + hw + 8, 148)], "#141d2c"))
        o.append(rect(hx, 148 - hh + 16, hw, 44, "#141d2c"))
        o.append(rect(hx + hw * 0.32, 148, 10, 10, "#f2c14e", 0.95))
    # water
    o.append(rect(0, 138, VW, 52, "#2f6f8f"))
    o.append(rect(0, 162, VW, 28, "#27607e"))
    for fx in range(16, 620, 34):
        o.append(pth("M%s,150 A17,6 0 0 1 %s,150" % (_f(fx), _f(fx + 34)),
                     "none", stroke="#dceef5", sw=3, op=0.7))
    # rescue boat with a standing figure
    o.append(poly([(270, 128), (360, 128), (344, 146), (286, 146)], "#c8553d"))
    o.append(rect(300, 112, 26, 16, "#eef0ea"))
    o.append(head(313, 114, 9, "#f2c14e"))
    o.append(ell(315, 148, 60, 5, "#1d4e66", 0.5))
    # rain
    rng = random.Random(9)
    for gx in range(14, 616, 30):
        for gy in (70, 100):
            x = gx + rng.uniform(-6, 6)
            y = gy + rng.uniform(-10, 10)
            o.append(ln(x, y, x - 6, y + 20, "#a9c6de", 3, 0.6))
    return "".join(o)


def scene_protest():
    o = [grad_rect("sp", "#e8d9b8", "#f2ead8", VW, VH)]
    o.append(circ(90, 30, 16, "#f2c14e", 0.9))
    o.append(rect(0, 130, VW, 60, "#b39c72"))
    o.append(rect(0, 126, VW, 5, "#c8b184"))
    # placards on sticks
    for px, py, c in ((120, 52, RED), (250, 44, "#35507a"), (380, 56, "#d9a441"),
                      (500, 48, RED)):
        o.append(ln(px + 18, py + 26, px + 18, 130, INK, 3))
        o.append(rect(px, py, 44, 26, c))
        o.append(ln(px + 8, py + 13, px + 36, py + 13, "#f7f2e7", 3))
    # water-cannon spray arcing in from the right
    o.append(pth("M620,96 C 540,84 480,92 430,110", "none",
                 stroke="#7fa8c9", sw=5, op=0.8))
    o.append(pth("M620,108 C 548,100 496,106 448,120", "none",
                 stroke="#9fc3d9", sw=4, op=0.7))
    o.append(pth("M620,120 C 556,114 512,120 470,130", "none",
                 stroke="#bcd6e6", sw=3, op=0.6))
    # crowd silhouettes, two rows
    rng = random.Random(101)
    for cx in range(30, 620, 46):
        o.append(head(cx + rng.uniform(-6, 6), 190, 13))
    for cx in range(55, 620, 52):
        o.append(head(cx, 168, 11, "#3a4a63"))
    return "".join(o)


SCENES = [scene_quake, scene_missile, scene_blast_city, scene_blast_school,
          scene_blast_depot, scene_vote_box, scene_reactor, scene_summit,
          scene_drone, scene_vote_arc, scene_chart, scene_flood,
          scene_protest]


# ---------------------------------------------------------------- world map
# Simplified continent outlines (lon/lat), hand-authored in this session
# for the dot-grid look. Coarse on purpose: pins are approximate.
CONTINENTS = [
    [(-168, 66), (-145, 70), (-125, 71), (-110, 73), (-95, 80), (-85, 76),
     (-75, 72), (-65, 60), (-55, 52), (-60, 47), (-70, 42), (-76, 35),
     (-80, 26), (-84, 30), (-90, 21), (-95, 16), (-100, 15), (-105, 20),
     (-112, 28), (-120, 34), (-125, 42), (-125, 49), (-135, 58),
     (-155, 58), (-168, 66)],
    [(-58, 64), (-52, 70), (-40, 76), (-25, 76), (-20, 70), (-32, 60),
     (-45, 60), (-58, 64)],
    [(-79, 8), (-70, 11), (-60, 8), (-52, 4), (-50, 0), (-44, -3),
     (-35, -8), (-38, -15), (-40, -22), (-48, -28), (-55, -34),
     (-62, -38), (-68, -45), (-70, -54), (-73, -50), (-73, -38),
     (-72, -22), (-75, -15), (-80, -6), (-81, 0), (-79, 8)],
    [(-17, 15), (-16, 21), (-10, 31), (-5, 35), (0, 36), (10, 37),
     (15, 32), (20, 32), (25, 32), (30, 31), (32, 31), (35, 28),
     (38, 22), (43, 12), (48, 11), (51, 10), (48, 2), (42, -2),
     (40, -10), (38, -18), (35, -24), (30, -28), (25, -33), (20, -35),
     (17, -32), (15, -27), (12, -18), (12, -10), (9, 4), (4, 6),
     (-8, 5), (-13, 8), (-17, 15)],
    [(-10, 36), (-9, 43), (-4, 48), (-2, 50), (2, 51), (5, 53), (8, 57),
     (10, 59), (18, 56), (21, 55), (24, 59), (28, 60), (30, 62),
     (32, 68), (40, 68), (50, 69), (60, 69), (70, 72), (80, 73),
     (90, 75), (100, 76), (110, 74), (120, 73), (130, 72), (140, 72),
     (150, 70), (160, 69), (170, 66), (178, 65), (175, 62), (170, 60),
     (162, 56), (158, 52), (150, 48), (142, 45), (140, 38), (135, 34),
     (130, 31), (127, 33), (122, 30), (120, 27), (115, 22), (110, 20),
     (108, 12), (105, 8), (100, 7), (98, 10), (95, 15), (92, 21),
     (90, 22), (86, 20), (80, 15), (77, 8), (75, 10), (73, 16),
     (70, 20), (66, 25), (62, 25), (58, 26), (56, 26), (52, 28),
     (50, 29), (48, 30), (44, 29), (42, 33), (40, 36), (36, 36),
     (33, 36), (30, 36), (27, 37), (26, 38), (23, 36), (22, 37),
     (20, 40), (18, 40), (15, 44), (12, 44), (10, 44), (8, 44),
     (6, 43), (3, 42), (0, 40), (-2, 37), (-6, 36), (-9, 37), (-10, 36)],
    [(-5, 50), (-4, 53), (-6, 56), (-3, 58), (-1, 57), (0, 54), (1, 51),
     (-2, 50), (-5, 50)],
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (141, 39),
     (142, 42), (144, 44), (142, 43), (140, 39), (137, 36), (134, 34),
     (131, 32), (130, 31)],
    [(95, 5), (98, 2), (100, -2), (103, -4), (106, -6), (110, -7),
     (114, -8), (118, -9), (122, -10), (126, -8), (130, -4), (132, -2),
     (136, -2), (140, -4), (138, -7), (132, -8), (126, -6), (120, -2),
     (114, 0), (108, 2), (104, 4), (98, 5), (95, 5)],
    [(113, -22), (114, -28), (115, -33), (118, -35), (124, -33),
     (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
     (145, -38), (148, -37), (150, -37), (153, -32), (153, -27),
     (150, -23), (147, -19), (143, -11), (140, -15), (137, -12),
     (135, -12), (132, -11), (130, -13), (126, -14), (123, -17),
     (120, -20), (116, -20), (113, -22)],
    [(167, -45), (169, -43), (172, -41), (174, -38), (177, -38),
     (178, -40), (175, -42), (172, -44), (169, -46), (167, -45)],
]

MAP_W, MAP_H = 620, 300
LAT_TOP, LAT_BOT = 85.0, -60.0


def _in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y):
            xint = xi + (y - yi) / (yj - yi) * (xj - xi)
            if x < xint:
                inside = not inside
        j = i
    return inside


def _on_land(lon, lat):
    return any(_in_poly(lon, lat, p) for p in CONTINENTS)


def _project(lon, lat):
    x = (lon + 180.0) / 360.0 * MAP_W
    y = (LAT_TOP - lat) / (LAT_TOP - LAT_BOT) * MAP_H
    return (x, y)


def map_svg():
    """Dot-grid world map (620x300 space) with numbered pins 1-13."""
    parts = ['<g fill="#7d8fa3">']
    spacing = 7.0
    y = spacing / 2.0
    row = 0
    while y < MAP_H:
        x = spacing / 2.0 + (spacing / 2.0 if row % 2 else 0.0)
        while x < MAP_W:
            lon = x / MAP_W * 360.0 - 180.0
            lat = LAT_TOP - y / MAP_H * (LAT_TOP - LAT_BOT)
            if _on_land(lon, lat):
                parts.append('<circle cx="%.1f" cy="%.1f" r="1.7"/>' % (x, y))
            x += spacing
        y += spacing
        row += 1
    parts.append("</g>")
    # small dots for stories 14-36
    for _n, lon, lat in DOTS:
        x, y = _project(lon, lat)
        parts.append(circ(x, y, 3.2, RED, 0.9))
    # numbered pins 1-13; 7 shares Taipei with 6, so offset it with a leader
    for n, lon, lat in PINS:
        x, y = _project(lon, lat)
        if n == 7:
            ox, oy = x + 18, y - 16
            parts.append(ln(x, y, ox, oy, INK, 2))
            x, y = ox, oy
        parts.append(circ(x, y, 11, RED))
        parts.append(circ(x, y, 11, "none"))
        parts.append('<circle cx="%.1f" cy="%.1f" r="11" fill="%s" '
                     'stroke="%s" stroke-width="1.5"/>'
                     % (x, y, RED, INK))
        parts.append(tx(x, y + 4.2, str(n), 12.5, "#ffffff",
                        anchor="middle", bold=True))
    return "".join(parts)


# ---------------------------------------------------------------- layout

def section_head(parts, x, y, label):
    parts.append(rect(x, y + 2, 14, 14, RED))
    parts.append(tx(x + 24, y + 16, label, 20, INK, bold=True, ls=1.0))
    parts.append(rect(x, y + 26, CW, 2, INK))
    return y + 34


def build_svg():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
             'viewBox="0 0 %d %d">' % (PAGE, PAGE, PAGE, PAGE)]
    parts.append(rect(0, 0, PAGE, PAGE, PAPER))
    parts.append(rect(0, 0, PAGE, 10, RED))
    parts.append(rect(0, PAGE - 10, PAGE, 10, RED))

    # ---- masthead
    y = 34
    parts.append(tx(M, y + 20, "THE WORLD IN ONE DAY  \u00b7  SATURDAY'S NEWS, ONE PAGE",
                    20, RED, bold=True, ls=3.0))
    title = "SATURDAY 28 NOVEMBER 2026"
    tsize = 76
    while _measure(title, tsize, bold=True, serif=True) > CW and tsize > 40:
        tsize -= 2
    y += 26
    parts.append(tx(M, y + tsize, title, tsize, INK, bold=True, serif=True))
    y += tsize + 34
    parts.append(tx(M, y, "36 stories first reported on Saturday 28 November 2026 "
                    "\u2014 every source named beneath its story.",
                    22, INK, serif=True))
    y += 12
    parts.append(rect(M, y, CW, 3, INK))
    y += 10
    parts.append(tx(M + CW / 2, y + 18,
                    "36 STORIES  \u00b7  6 REGIONS  \u00b7  13 ILLUSTRATED PANELS  "
                    "\u00b7  23 MORE BELOW  \u00b7  EVERY SOURCE NAMED",
                    18, INK, anchor="middle", bold=True))
    y += 30
    parts.append(rect(M, y, CW, 2, RULE))

    # ---- meta band: UTC timeline | numbers
    y += 14
    meta_top = y
    half = 980
    parts.append(tx(M, y + 18, "THE DAY IN UTC", 16, RED, bold=True, ls=1.5))
    parts.append(tx(M + half + 20, y + 18, "THE DAY IN NUMBERS", 16, RED,
                    bold=True, ls=1.5))
    y += 26
    # UTC: 4 columns x 2 rows
    utc_col_w = half / 4.0
    for i, (t, ev) in enumerate(UTC):
        cx = M + (i % 4) * utc_col_w
        cy = y + (i // 4) * 46
        parts.append(tx(cx, cy + 16, t, 15, RED, bold=True))
        for j, ln_ in enumerate(wrap(ev, 13.5, utc_col_w - 14)):
            parts.append(tx(cx, cy + 30 + j * 14, ln_, 13.5, INK))
    # Numbers: 3 columns x 2 rows
    num_x0 = M + half + 20
    num_col_w = (CW - half - 20) / 3.0
    for i, (num, lab) in enumerate(NUMBERS):
        cx = num_x0 + (i % 3) * num_col_w
        cy = y + (i // 3) * 46
        parts.append(tx(cx, cy + 24, num, 30, INK, bold=True, serif=True))
        for j, ln_ in enumerate(wrap(lab, 13, num_col_w - 14)):
            parts.append(tx(cx, cy + 40 + j * 15, ln_, 13, INK))
    y = meta_top + 124
    parts.append(rect(M, y, CW, 2, RULE))

    # ---- panels
    y += 12
    y = section_head(parts, M, y, "THE DAY'S LEADING STORIES")
    PANEL_W = 382
    GAP = 12.5
    IMG_H = PANEL_W * VH / VW
    ROW_H = IMG_H + 143 + 8
    for idx, (headline, summary, chip) in enumerate(PANELS):
        r, c = divmod(idx, 5)
        px = M + c * (PANEL_W + GAP)
        py = y + r * ROW_H
        parts.append('<svg x="%s" y="%s" width="%s" height="%s" '
                     'viewBox="0 0 %d %d">%s</svg>'
                     % (_f(px), _f(py), _f(PANEL_W), _f(IMG_H), VW, VH,
                        SCENES[idx]()))
        parts.append(rect(px, py, 28, 28, RED))
        parts.append(tx(px + 14, py + 21, str(idx + 1), 17, "#ffffff",
                        anchor="middle", bold=True))
        ty = py + IMG_H + 8
        for j, ln_ in enumerate(wrap(headline, 20, PANEL_W, bold=True, serif=True)):
            parts.append(tx(px, ty + j * 23, ln_, 20, INK, bold=True, serif=True))
        ty += 2 * 23 + 4
        for j, ln_ in enumerate(wrap(summary, 14.5, PANEL_W)):
            parts.append(tx(px, ty + j * 17, ln_, 14.5, INK))
        ty += 3 * 17 + 6
        chip_col = RED
        for j, ln_ in enumerate(wrap(chip, 11.5, PANEL_W, bold=True)):
            parts.append(tx(px, ty + j * 14, ln_, 11.5, chip_col, bold=True))
    y += 3 * ROW_H

    # ---- map section
    y += 6
    y = section_head(parts, M, y, "WHERE IT HAPPENED \u2014 36 STORIES, 6 REGIONS")
    map_w = 700
    map_h = map_w * MAP_H / MAP_W
    map_y = y
    parts.append('<svg x="%s" y="%s" width="%s" height="%s" '
                 'viewBox="0 0 %d %d">%s</svg>'
                 % (_f(M), _f(map_y), _f(map_w), _f(map_h), MAP_W, MAP_H,
                    map_svg()))
    parts.append(tx(M, map_y + map_h + 18,
                    "Numbered pins: the 13 leading stories.  Red dots: stories 14\u201336.",
                    14, INK))
    rx = M + map_w + 30
    rw = CW - map_w - 30
    parts.append(tx(rx, map_y + 20, "STORIES BY REGION", 16, RED, bold=True, ls=1.5))
    reg_y = map_y + 30
    for i, (name, count) in enumerate(REGIONS):
        cx = rx + (i % 3) * (rw / 3.0)
        cy = reg_y + (i // 3) * 56
        parts.append(tx(cx, cy + 26, count, 28, INK, bold=True, serif=True))
        parts.append(tx(cx, cy + 46, name, 13, INK, bold=True))
    dc_y = reg_y + 130
    parts.append(rect(rx, dc_y, rw, 2, RED))
    parts.append(tx(rx, dc_y + 24, "DATE CHECK \u2014 LEFT OUT ON PURPOSE",
                    16, RED, bold=True, ls=1.0))
    dc_text = (
        "First reported 27 Nov or earlier: the Kuwait drone strike itself "
        "(26 Nov); the Jazan refinery strike (27 Nov); Bitcoin below $60,000 "
        "(27 Nov); Putin's Perm submarine (27 Nov); the EU budget summit "
        "collapse (26\u201327 Nov); the Gaza clinic strike itself (27 Nov); "
        "the Canary Islands boat (27 Nov) \u2014 and 35 more items first "
        "reported before today.",
        "Not yet happened: Spain's general election (29 Nov); the USSF-380 "
        "launch (29 Nov); the OPEC+ meeting (29 Nov); Ecuador's local "
        "elections (29 Nov); Cyber Monday (30 Nov).")
    ty = dc_y + 52
    for para in dc_text:
        for j, ln_ in enumerate(wrap(para, 15, rw)):
            parts.append(tx(rx, ty + j * 19, ln_, 15, INK))
        ty += len(wrap(para, 15, rw)) * 19 + 8
    y = map_y + map_h + 30

    # ---- also on
    y = section_head(parts, M, y, "ALSO ON \u2014 THE REST OF THE DAY")
    COL_W = (CW - 3 * 20) / 4.0
    ITEM_H = 56
    for idx, (n, headline, sources) in enumerate(ALSO):
        col, row = divmod(idx, 6)
        ax = M + col * (COL_W + 20)
        ay = y + row * ITEM_H
        parts.append(tx(ax, ay + 16, "%d." % n, 15.5, RED, bold=True))
        num_w = _measure("%d. " % n, 15.5, bold=True) + 4
        hx = ax + num_w
        hw = COL_W - num_w
        for j, ln_ in enumerate(wrap(headline, 15.5, hw, bold=True)):
            parts.append(tx(hx, ay + 16 + j * 18, ln_, 15.5, INK, bold=True))
        sy = ay + 16 + 2 * 18
        for j, ln_ in enumerate(wrap(sources, 12, hw)):
            parts.append(tx(hx, sy + j * 15, ln_, 12, "#4a5568"))
    y += 6 * ITEM_H + 6

    # ---- footer
    parts.append(rect(M, y, CW, 2, INK))
    y += 8
    parts.append(tx(M + CW / 2, y + 18,
                    "SATURDAY 28 NOVEMBER 2026  \u00b7  36 STORIES, EACH FIRST "
                    "REPORTED 28 NOVEMBER 2026  \u00b7  SOURCES NAMED BENEATH "
                    "EVERY STORY  \u00b7  make.fun news-image-20261128",
                    15, INK, anchor="middle", bold=True))
    y += 30
    print("page bottom y =", round(y), "of", PAGE)
    assert y <= PAGE - 12, "page overflow: %s" % y
    parts.append("</svg>")
    return "".join(parts)


def main():
    svg = build_svg()
    with open(os.path.join(HERE, "page.svg"), "w") as f:
        f.write(svg)
    png = cairosvg.svg2png(bytestring=svg.encode("utf-8"),
                           output_width=PAGE, output_height=PAGE)
    img = Image.open(__import__("io").BytesIO(png))
    img = img.resize((1024, 1024), Image.LANCZOS)
    img.save(OUT, optimize=True)
    size = os.path.getsize(OUT)
    print("entry.png:", img.size, size, "bytes",
          "(limit 1048576, ok)" if size <= 1048576 else "(OVER LIMIT)")
    assert size <= 1048576, "entry.png over 1 MiB"


if __name__ == "__main__":
    main()
