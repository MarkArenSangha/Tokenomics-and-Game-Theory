# Explainer video: "Tokenomics & Game Theory — who pays for security?"
# Each scene is drawn frame by frame with PIL and piped into its own ffmpeg encode.
import math, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
F = "/usr/share/fonts/opentype/inter/"
def font(w, s): return ImageFont.truetype(F + {"r": "Inter-Regular.otf", "m": "Inter-Medium.otf", "s": "Inter-SemiBold.otf", "b": "Inter-Bold.otf", "d": "InterDisplay-Bold.otf", "ds": "InterDisplay-SemiBold.otf"}[w], s)
NAVY, PAPER, INK, MUTE, ORANGE, BLUE, BLUEL, GREY, PANEL, LINE = "#0E1726", "#F4F2EC", "#14213D", "#A9B8CC", "#FF9F43", "#1F5FBF", "#3DA5FF", "#A39A8C", "#16233A", "#2C3E5C"
RUST = "#C2410C"

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def seg(t, a, b): return ease((t - a) / (b - a))
def hexa(c, a):  # blend colour towards transparent via alpha tuple
    c = c.lstrip("#"); return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), int(255 * max(0, min(1, a))))

class Frame:
    def __init__(self, bg):
        self.im = Image.new("RGBA", (W, H), bg); self.d = ImageDraw.Draw(self.im, "RGBA")
    def text(self, xy, s, f, c, a=1, anchor="la"):
        if a > 0: self.d.text(xy, s, font=f, fill=hexa(c, a), anchor=anchor)
    def wrap(self, xy, s, f, c, width, a=1, lh=1.25):
        words, line, y = s.split(), "", xy[1]
        for w_ in words:
            t = (line + " " + w_).strip()
            if self.d.textlength(t, font=f) > width and line:
                self.text((xy[0], y), line, f, c, a); y += f.size * lh; line = w_
            else: line = t
        self.text((xy[0], y), line, f, c, a); return y + f.size * lh
    def poly(self, pts, c, w, a=1, frac=1.0):
        if len(pts) < 2 or frac <= 0: return
        L = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; tot = sum(L); goal = tot * frac; out = [pts[0]]
        for i, l in enumerate(L):
            if goal >= l: out.append(pts[i + 1]); goal -= l
            else:
                r = goal / l if l else 0; out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * r, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * r)); break
        self.d.line(out, fill=hexa(c, a), width=w, joint="curve")
        for p in (out[0], out[-1]): self.d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=hexa(c, a))
    def rect(self, b, c, a=1, r=0, outline=None, ow=2):
        self.d.rounded_rectangle(b, radius=r, fill=hexa(c, a), outline=hexa(outline, a) if outline else None, width=ow)
    def dot(self, x, y, r, c, a=1): self.d.ellipse([x - r, y - r, x + r, y + r], fill=hexa(c, a))
    def rgb(self): return self.im.convert("RGB").tobytes()

def kicker(fr, s, dark, a=1): fr.text((128, 110), s.upper(), font("s", 26), ORANGE if dark else "#B45309", a)
def title(fr, s, dark, a=1, size=64, y=152): fr.wrap((128, y), s, font("ds", size), "#EAF0F7" if dark else INK, 1664, a, 1.12)
def caption(fr, s, dark, a=1): fr.wrap((128, 970), s, font("r", 26), "#7E8FA8" if dark else "#6B7280", 1664, a)

# ---------------------------------------------------------------- scenes
def s_title(t):
    fr = Frame(NAVY); a = seg(t, 0, 1.0)
    fr.text((128, 250), "RESEARCH PROJECT · BLOCKCHAIN & CRYPTOCURRENCY", font("s", 28), ORANGE, a)
    fr.wrap((128, 310), "Tokenomics and game theory: who pays for security?", font("d", 104), "#EAF0F7", 1500, seg(t, .3, 1.4), 1.08)
    fr.text((128, 600), "Supply · incentives · network effects · governance · sustainability", font("r", 36), MUTE, seg(t, 1.0, 2.0))
    fr.text((128, 660), "Mark Aren Sangha · IE University · November 2026", font("m", 32), "#EAF0F7", seg(t, 1.4, 2.4))
    names = ["Issuance", "Stakers", "Users", "Governance", "Burn"]
    for i, n in enumerate(names):
        x = 128 + i * 340; aa = seg(t, 2.0 + i * .25, 2.6 + i * .25)
        fr.rect([x, 790, x + 270, 900], ORANGE if i == 4 else PANEL, aa, 18, outline=ORANGE if i == 4 else BLUEL, ow=3)
        fr.text((x + 24, 830), n, font("b", 34), INK if i == 4 else "#EAF0F7", aa)
        if i < 4: fr.d.line([x + 278, 845, x + 332, 845], fill=hexa(BLUEL, aa), width=4)
    for j in range(6):
        p = ((t * 0.22) + j / 6) % 1; x = 128 + p * 1600
        if j == 0: fr.d.line([128, 950, 1600, 950], fill=hexa("#24344F", seg(t, 3, 3.5)), width=3)
        fr.dot(x, 950, 10, "#FFD08A", seg(t, 3, 3.5) * (1 if x < 1520 else max(0, 1 - (x - 1520) / 150)))
    return fr

def s_jobs(t):
    fr = Frame(PAPER); kicker(fr, "The problem", False, seg(t, 0, .6)); title(fr, "One token does three jobs, and they pull against each other", False, seg(t, .2, 1))
    cards = [("01", "Fee currency", "Users want it cheap and plentiful.", BLUE), ("02", "Security collateral", "Stakers want high, reliable yield.", BLUE), ("03", "Governance vote", "Votes follow tokens: whales decide.", "#B45309")]
    for i, (n, h, b, c) in enumerate(cards):
        a = seg(t, 1 + i * .5, 1.7 + i * .5); x = 128 + i * 560; y = 420 + (1 - a) * 40
        fr.rect([x, y, x + 520, y + 380], "#FFFFFF", a, 22, outline="#DDD8CC")
        fr.text((x + 44, y + 40), n, font("d", 72), c, a); fr.text((x + 44, y + 150), h, font("s", 40), INK, a); fr.wrap((x + 44, y + 220), b, font("r", 30), "#4A5568", 430, a)
    caption(fr, "Every rule that helps one job costs another: issuance pays stakers but dilutes holders; a burn rewards holders but taxes users.", False, seg(t, 3.2, 4))
    return fr

def chart_axes(fr, L, R, T, B, ys, fmt, dark):
    for v, y in ys:
        fr.d.line([L, y, R, y], fill=hexa("#24344F" if dark else "#DDD8CC", 1), width=2)
        fr.text((L - 16, y), fmt(v), font("r", 26), MUTE if dark else "#4A5568", 1, "rm")

def s_cliff(t):
    fr = Frame(PAPER); kicker(fr, "Result 1 · Token supply", False, seg(t, 0, .6)); title(fr, "A cap is a cliff: staking yield fell 89% in one month", False, seg(t, .2, 1))
    L, R, T, B = 230, 1500, 360, 880; X = lambda m: L + (m - 1) / 11 * (R - L); Y = lambda v: B - v / 14 * (B - T)
    chart_axes(fr, L, R, T, B, [(v, Y(v)) for v in (0, 4, 8, 12)], lambda v: f"{v}%", False)
    for m in range(1, 13): fr.text((X(m), B + 34), str(m), font("r", 24), "#4A5568", 1, "mm")
    fr.text(((L + R) / 2, B + 76), "Month", font("r", 26), "#4A5568", 1, "mm")
    capped = [12.58] * 6 + [2.3] + [1.36] * 5; unc = [12.58] * 12
    fr.poly([(X(i + 1), Y(v)) for i, v in enumerate(unc)], BLUE, 6, 1, seg(t, 1, 3.5))
    fr.poly([(X(i + 1), Y(v)) for i, v in enumerate(capped)], RUST, 8, 1, seg(t, 1.3, 3.8))
    a = seg(t, 3.6, 4.2); fr.d.line([X(7), T, X(7), B], fill=hexa(INK, a * .6), width=2); fr.text((X(7) + 12, T + 10), "Cap reached", font("b", 30), INK, a)
    a2 = seg(t, 4.2, 4.8); fr.dot(X(8), Y(1.36), 14, RUST, a2); fr.text((X(8) + 24, Y(1.36) - 52), "1.4%: fees only", font("b", 36), RUST, a2)
    fr.text((X(1), Y(12.58) - 50), "12.6%", font("b", 36), INK, seg(t, 1.5, 2))
    fr.text((1540, 420), "Uncapped issuance", font("s", 30), BLUE, seg(t, 3, 3.5)); fr.text((1540, 470), "Fixed cap", font("s", 30), RUST, seg(t, 3.3, 3.8))
    fr.wrap((1540, 560), "And under the cap, a 1% burn just made room for 25,564 more tokens to be minted.", font("r", 28), "#4A5568", 300, seg(t, 5.2, 6))
    caption(fr, "Local simulation of 1,511 transactions on Ethereum's current rules; results/results.json", False, seg(t, 1, 2))
    return fr

def s_sepolia(t):
    fr = Frame(NAVY); kicker(fr, "Result 2 · Live Sepolia testnet", True, seg(t, 0, .6)); title(fr, "Glamsterdam makes new state 3–7× more expensive", True, seg(t, .2, 1))
    rows = [("Deploy governor", 3544510, 24685550), ("Deploy token", 2196620, 14726573), ("First delegation", 70499, 334459), ("First stake", 85472, 349532), ("Create proposal", 38439, 126459), ("Transfer with 1% burn", 47761, 135781), ("Transfer, existing holders", 12001, 12001)]
    L, Wd = 620, 900
    for i, (n, m, s) in enumerate(rows):
        y = 380 + i * 78; r = s / m; a = seg(t, .8 + i * .2, 1.6 + i * .2)
        fr.text((L - 24, y + 26), n, font("m", 30), "#EAF0F7", a, "rm")
        fr.rect([L, y + 4, L + max(6, r / 7.2 * Wd * a), y + 52], ORANGE if r > 3.9 else "#E8A06A" if r > 2 else GREY, 1 if a > 0 else 0, 8)
        fr.text((L + r / 7.2 * Wd + 20, y + 26), f"{r:.1f}×", font("b", 32), "#EAF0F7", seg(t, 1.6 + i * .2, 2.0 + i * .2), "lm")
    caption(fr, "Priced on live publicnode.com nodes, 8 Nov 2026, with eth_estimateGas and state-override calls; nothing was broadcast", True, seg(t, 2, 3))
    return fr

def s_staking(t):
    fr = Frame(NAVY); kicker(fr, "Result 3 · Incentives", True, seg(t, 0, .6)); title(fr, "The staking equilibrium predicts 36.2% staked. Reality: 36.1%", True, seg(t, .2, 1))
    L, R, T, B = 230, 1250, 360, 880; X = lambda r: L + (r - 1.5) / 6.5 * (R - L); Y = lambda v: B - v / 80 * (B - T)
    chart_axes(fr, L, R, T, B, [(v, Y(v)) for v in (0, 20, 40, 60, 80)], lambda v: f"{v}%", True)
    for r in range(2, 9): fr.text((X(r), B + 34), f"{r}%", font("r", 24), MUTE, 1, "mm")
    fr.text(((L + R) / 2, B + 76), "Outside yield given up by stakers", font("r", 26), MUTE, 1, "mm")
    D = lambda r: (166.3 / (r / 100)) ** 2 / 122.15e6 * 100
    pts = [(X(r / 100), Y(min(80, D(r / 100)))) for r in range(180, 801, 5)]
    fr.poly(pts, BLUEL, 7, 1, seg(t, 1, 3.5))
    for i, (r, lab, c) in enumerate([(2.5, "36.2% predicted", ORANGE), (4, "14.2%", "#EAF0F7"), (8, "3.5%", "#EAF0F7")]):
        a = seg(t, 3.5 + i * .4, 4 + i * .4); fr.dot(X(r), Y(D(r)), 14, c, a); fr.text((X(r) + 24, Y(D(r)) - 50), f"r = {r}%: {lab}", font("b", 32), c, a)
    a = seg(t, 5, 5.6); fr.rect([1330, 380, 1790, 760], PANEL, a, 20, outline=LINE)
    fr.text((1360, 420), "Wolfram closed form", font("s", 30), BLUEL, a); fr.text((1360, 490), "k/√D + f/D = r", font("m", 36), "#EAF0F7", a)
    fr.text((1360, 550), "f = 0  ⇒  D* = (k/r)²", font("m", 36), "#EAF0F7", a); fr.wrap((1360, 630), "Observed Oct 2026: 44.1M ETH, 36.1%, APR 2.5%", font("s", 28), ORANGE, 400, a)
    caption(fr, "At an 8% outside yield, the agent model's attacked-network share rose from 0% to 8.5%", True, seg(t, 6, 6.8))
    return fr

def s_adoption(t):
    fr = Frame(PAPER); kicker(fr, "Result 4 · Network effects", False, seg(t, 0, .6)); title(fr, "Subsidies tip networks mainly when users ignore dilution", False, seg(t, .2, 1))
    L, R, T, B = 230, 1200, 360, 880; X = lambda v: L + v / 75 * (R - L); Y = lambda v: B - v / 100 * (B - T)
    chart_axes(fr, L, R, T, B, [(v, Y(v)) for v in (0, 25, 50, 75, 100)], lambda v: f"{v}%", False)
    for v in (0, 25, 50, 75): fr.text((X(v), B + 34), f"{v}%", font("r", 24), "#4A5568", 1, "mm")
    fr.text(((L + R) / 2, B + 76), "Share of users who ignore dilution", font("r", 26), "#4A5568", 1, "mm")
    S = [("C  √-issuance + fee burn", [16.8, 17.0, 17.5, 20.7], GREY, 5), ("A  Fixed cap", [17.0, 24.7, 34.7, 40.8], "#7A6F5F", 5), ("B  Cap + burn + 10% APR", [26.3, 56.0, 88.2, 100], RUST, 9)]
    for i, (n, v, c, w) in enumerate(S):
        fr.poly([(X(x), Y(y)) for x, y in zip((0, 25, 50, 75), v)], c, w, 1, seg(t, 1 + i * .5, 3 + i * .5))
        fr.text((R + 30, Y(v[3]) + (12 if i == 0 else 0)), f"{n}: {round(v[3])}%", font("s", 28), c if i == 2 else INK, seg(t, 3 + i * .5, 3.5 + i * .5), "lm")
    a = seg(t, 4.5, 5.2); fr.d.line([X(50) - 20, Y(34.7), X(50) - 20, Y(88.2)], fill=hexa(RUST, a), width=4); fr.text((X(50) - 34, Y(61)), "+54 pts", font("b", 36), RUST, a, "rm")
    a = seg(t, 5.4, 6.1); fr.d.line([X(0) + 20, Y(17), X(0) + 20, Y(26.3)], fill=hexa(INK, a), width=4); fr.d.line([X(0) + 20, Y(17), X(0) + 60, Y(8)], fill=hexa(INK, a), width=2); fr.text((X(0) + 70, Y(8)), "+9 pts if users count dilution", font("b", 30), INK, a, "lm")
    caption(fr, "Agent-based model, 600 paths per point, 15 years, start at 15% adoption vs a 20% critical mass. The 10% reserve runs dry in about 3 years.", False, seg(t, 1, 2))
    return fr

def s_gov(t):
    fr = Frame(PAPER); kicker(fr, "Result 5 · Governance (11,916 Uniswap votes)", False, seg(t, 0, .6)); title(fr, "A Uniswap majority now needs 3 voters, down from 8", False, seg(t, .2, 1))
    nak = [8, 7, 6, 7, 8, 7, 8, 7, 8, 7, 8, 7, 7, 7, 7, 7, 7, 7, 6, 7, 7, 6, 6, 5, 4, 4, 8, 4, 4, 3, 3, 2, 3, 3, 3, 3]
    tp = [10.0, 10.5, 12.0, 11.4, 10.0, 12.7, 10.6, 11.3, 10.6, 12.1, 10.0, 10.6, 11.1, 10.8, 11.0, 9.5, 11.3, 10.6, 11.7, 11.6, 11.6, 12.9, 11.8, 15.1, 22.5, 18.5, 11.8, 23.9, 19.3, 20.6, 30.0, 29.1, 32.0, 31.3, 32.4, 32.4]
    L, R = 160, 1400; n = len(nak); X = lambda i: L + i / (n - 1) * (R - L); Y1 = lambda v: 640 - v / 9 * 260; Y2 = lambda v: 920 - v / 36 * 220
    fr.text((L, 330), "Nakamoto coefficient (fewest voters holding a majority)", font("s", 28), BLUE, seg(t, .8, 1.3))
    fr.poly([(X(i), Y1(v)) for i, v in enumerate(nak)], BLUE, 6, 1, seg(t, 1, 3.5))
    fr.text((L, 700), "Largest voter's share of votes cast", font("s", 28), RUST, seg(t, 1.2, 1.7))
    fr.poly([(X(i), Y2(v)) for i, v in enumerate(tp)], RUST, 5, 1, seg(t, 1.3, 3.8))
    fr.text((X(0) - 10, Y1(8) - 52), "8", font("b", 40), INK, seg(t, 1, 1.5)); fr.text((X(n - 1) + 24, Y1(3)), "3", font("b", 56), BLUE, seg(t, 3.5, 4), "lm")
    fr.text((X(0), Y2(10) - 60), "10%", font("b", 34), INK, seg(t, 1.3, 1.8)); fr.text((X(n - 1) + 24, Y2(32.4)), "32%", font("b", 48), RUST, seg(t, 3.8, 4.3), "lm")
    for i, (big, small) in enumerate([("4.8%", "median turnout"), ("72%", "cast by the top 10"), ("90%", "of votes below the rational threshold")]):
        a = seg(t, 4.5 + i * .4, 5 + i * .4); fr.text((1560, 420 + i * 170), big, font("d", 64), INK, a); fr.wrap((1560, 500 + i * 170), small, font("r", 26), "#4A5568", 300, a)
    caption(fr, "Etherscan VoteCast logs, Uniswap Governor Bravo, June 2024 – October 2026", False, seg(t, 1, 2))
    return fr

def s_attack(t):
    fr = Frame(NAVY); kicker(fr, "Result 5 · Flash-loan attack", True, seg(t, 0, .6)); title(fr, "A borrowed majority passes a naive vote; a snapshot stops it", True, seg(t, .2, 1))
    for k, (h, sub, res, col, w2) in enumerate([("Naive governor", "counts current balances", "Proposal passed", ORANGE, .8), ("Snapshot governor", "counts balances at proposal start", "Attacker weight: 0", BLUEL, .005)]):
        x = 128 + k * 850; a = seg(t, .8 + k * .3, 1.4 + k * .3)
        fr.rect([x, 380, x + 790, 900], PANEL, a, 22, outline=LINE)
        fr.text((x + 40, 420), h, font("b", 40), "#EAF0F7", a); fr.text((x + 40, 480), sub, font("r", 28), MUTE, a)
        fr.text((x + 40, 560), "Honest votes", font("m", 28), MUTE, a); fr.rect([x + 300, 552, x + 300 + 420 * .54 * seg(t, 2, 3), 600], GREY, a, 8)
        fr.text((x + 40, 650), "Flash-loan votes", font("m", 28), MUTE, a); fr.rect([x + 300, 642, x + 300 + max(4, 420 * w2 * seg(t, 3, 4)), 690], col, a, 8)
        fr.text((x + 40, 790), res, font("b", 48), col, seg(t, 4.3 + k * .3, 4.9 + k * .3))
    caption(fr, "20M tokens borrowed vs 13.7M honest votes (turnout ~5% of supply, the Uniswap median); one transaction, 173,408 gas", True, seg(t, 5.2, 6))
    return fr

def s_btc(t):
    fr = Frame(NAVY); kicker(fr, "Result 6 · The fee gap", True, seg(t, 0, .6)); title(fr, "To hold its security budget, Bitcoin needs 95× more fees by 2028", True, seg(t, .2, 1))
    D = [("2028", 95.2), ("2032", 142.3), ("2036", 165.8), ("2040", 177.6)]
    for i, (y, v) in enumerate(D):
        x = 300 + i * 340; h = v / 180 * 420 * seg(t, 1 + i * .3, 2 + i * .3)
        fr.rect([x, 900 - h, x + 200, 900], ORANGE, 1 if h > 0 else 0, 10)
        fr.text((x + 100, 900 - h - 40), f"{v:.0f}×", font("b", 44), "#EAF0F7", seg(t, 2 + i * .3, 2.4 + i * .3), "mm")
        fr.text((x + 100, 935), y, font("m", 30), MUTE, 1, "mm")
    fr.wrap((1640, 420), "Fees today: 0.53% of miner revenue", font("s", 28), "#EAF0F7", 200, seg(t, 3, 3.6))
    caption(fr, "Or the price must double by 2028 and rise ~15× by 2040. Wolfram: fee multiple = (1 − 2⁻ʰ)(1 − φ)/φ + 1", True, seg(t, 3.5, 4.3))
    return fr

def s_end(t):
    fr = Frame(ORANGE)
    fr.text((128, 250), "CONCLUSION", font("b", 28), INK, seg(t, 0, .6))
    fr.wrap((128, 310), "Caps, burns and subsidies only change who pays for security, and when.", font("d", 84), INK, 1600, seg(t, .3, 1.3), 1.1)
    fr.wrap((128, 540), "In the end, fees have to pay.", font("d", 84), INK, 1600, seg(t, 1.5, 2.5), 1.1)
    fr.wrap((128, 720), "Six design rules: fee-funded security · rewards by equilibrium · cap or burn, not both · real yield · snapshot governance · design for priced state", font("m", 32), INK, 1600, seg(t, 3, 3.8))
    fr.text((128, 900), "Code & data: github.com/MarkArenSangha/tokenomics-game-theory", font("s", 32), INK, seg(t, 4, 4.8))
    return fr

SCENES = [("01_title", s_title, 7), ("02_jobs", s_jobs, 7), ("03_cliff", s_cliff, 9), ("04_sepolia", s_sepolia, 8), ("05_staking", s_staking, 9), ("06_adoption", s_adoption, 9), ("07_gov", s_gov, 9), ("08_attack", s_attack, 8), ("09_btc", s_btc, 7), ("10_end", s_end, 8)]

def render(name, fn, dur, out="scenes"):
    os.makedirs(out, exist_ok=True); tmp = f"{out}/{name}.part.mp4"; n = int(dur * FPS)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-vf", f"fade=in:0:9,fade=out:{n-9}:9", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for k in range(n): p.stdin.write(fn(k / FPS).rgb())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, f"{out}/{name}.mp4")

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for name, fn, dur in SCENES: fn(dur - 0.5).im.convert("RGB").save(f"stills/{name}.jpg", quality=88)
    else:
        only = sys.argv[2:] or [s[0] for s in SCENES]
        for name, fn, dur in SCENES:
            if name in only: render(name, fn, dur); print("rendered", name, flush=True)
