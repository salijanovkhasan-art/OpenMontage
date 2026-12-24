"""PRESSA promo-red reel: shots → hyperframes/assets/bg.mp4, voice → mix.wav, graphics → index.html.
Usage: python3 build.py [shots] [voice] [html] [sNN…]   (no args = all)"""
import html as H, json, os, random, subprocess, sys
from PIL import ImageFont
import plan

FPS, T = plan.FPS, plan.TOTAL
A = "hyperframes/assets"
FD = "/tmp/claude-0/s/265108507017/scratchpad/kit/fonts/"
SAFE = {"l": 87, "r": 993, "t": 227, "b": 1621, "boxl": 890, "boxt": 1022}   # user's safe zone
MAXW = 840                                                                      # widest graphic, centred at 540


def run(*a):
    subprocess.run(list(a), check=True)


# ---------- text measuring (Montserrat static instances) ----------
_F = {}


def font(w, px, sub):
    k = (w, px, sub)
    if k not in _F:
        _F[k] = ImageFont.truetype(f"{FD}m{w}-{sub}.ttf", px)
    return _F[k]


def width(text, px, w=900, ls=0.0):
    tot = 0.0
    for ch in text:
        sub = "cyrillic" if 0x400 <= ord(ch) <= 0x4ff else "latin"
        tot += font(w, px, sub).getlength(ch) + ls * px
    return tot - ls * px


def fit(text, px, maxw, w=900, ls=0.0):
    while px > 20 and width(text, px, w, ls) > maxw:
        px -= 2
    return px


# ---------- shots ----------
def shot(sid, clip, src, s, e, z0, z1, o):
    n = int(round(e * FPS)) - int(round(s * FPS))
    fy, speed = o.get("fy", 0.5), o.get("speed", 1.0)
    grade = "eq=contrast=1.06:saturation=1.12"
    if o.get("dark"):
        grade = "gblur=sigma=26,eq=brightness=-0.16:saturation=0.9:contrast=1.0"
    zp = (f"zoompan=z='{z0}+({z1}-{z0})*on/{n}':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*{fy}':d=1:s=1080x1920:fps={FPS},"
          f"{grade},unsharp=5:5:0.4,format=yuv420p")
    crop = f"crop={o['crop']}," if o.get("crop") else ""
    vf = (f"{crop}setpts=PTS/{speed},fps={FPS},tpad=stop_mode=clone:stop_duration=1,"
          f"scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840,setsar=1,{zp}")
    if o.get("blur", 1) and not o.get("dark"):
        # the sample's cut: first frame heavily blurred, sharp by frame 2
        vf += ",split[a][b];[b]gblur=sigma=34[c];[a][c]blend=all_expr='A*min(1\\,N/2)+B*(1-min(1\\,N/2))',format=yuv420p"
    run("ffmpeg", "-v", "error", "-y", "-ss", str(src), "-i", f"assets/source/{clip}.mp4", "-frames:v", str(n),
        "-filter_complex", vf, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17", f"assets/video/{sid}.mp4")
    print(sid, n, flush=True)


def rep_track():
    """Reporter video cut exactly like the voice (edl.KEEP), full frame, no zoom/grade: lanczos 720x1280 → 1080x1920, 30 fps."""
    with open("assets/video/rep_list.txt", "w") as f:
        for i, (a, b) in enumerate(plan.KEEP):
            run("ffmpeg", "-v", "error", "-y", "-ss", f"{a}", "-i", f"assets/source/{plan.REP}.mp4", "-t", f"{b - a:.3f}",
                "-vf", "fps=60", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "6", f"assets/video/rp{i:02d}.mp4")
            f.write(f"file 'rp{i:02d}.mp4'\n")
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "assets/video/rep_list.txt", "-vf",
        f"fps={FPS},scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int,setsar=1,format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "10", "assets/video/rep_edit.mp4")


def rep_shot(sid, s, e):
    f0, f1 = int(round(s * FPS)), int(round(e * FPS))
    run("ffmpeg", "-v", "error", "-y", "-i", "assets/video/rep_edit.mp4", "-vf",
        f"select='between(n\\,{f0}\\,{f1 - 1})',setpts=N/{FPS}/TB,tpad=stop_mode=clone:stop_duration=1",
        "-frames:v", str(f1 - f0), "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "10", "-r", str(FPS), f"assets/video/{sid}.mp4")
    print(sid, f1 - f0, flush=True)


def shots(only=None):
    if not only or "rep" in only:
        rep_track()
    for sid, clip, src, s, e, z0, z1, o in plan.SHOTS:
        if not only or sid in only or (clip == "REP" and "rep" in only):
            if clip == "REP":
                rep_shot(sid, s, e)
            else:
                shot(sid, clip, src, s, e, z0, z1, o)
    with open("assets/video/list.txt", "w") as f:
        for x in plan.SHOTS:
            f.write(f"file '{x[0]}.mp4'\n")
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "assets/video/list.txt", "-c:v", "libx264", "-preset", "slow", "-crf", "11",
        "-pix_fmt", "yuv420p", "-r", str(FPS), f"{A}/bg.mp4")   # one clean stream (mixed encoder params confuse the browser decoder)


def vo_edit():
    import numpy as np, soundfile as sf
    a, sr = sf.read("assets/audio/rep48.wav")
    fade = int(sr * 0.008)
    out = []
    for s, e in plan.KEEP:
        seg = a[int(s * sr):int(e * sr)].copy()
        r = np.linspace(0, 1, fade)
        seg[:fade] *= r; seg[-fade:] *= r[::-1]
        out.append(seg)
    sf.write(plan.VO, np.concatenate(out), sr, subtype="PCM_24")


def voice():
    vo_edit()
    run("ffmpeg", "-v", "error", "-y", "-i", plan.VO, "-af", "highpass=f=80,afftdn=nf=-30,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=9",
        "-ar", "48000", "-ac", "2", "assets/audio/vo_norm.wav")
    run("ffmpeg", "-v", "error", "-y", "-i", "assets/audio/vo_norm.wav", "-af",
        f"apad=whole_dur={T},atrim=0:{T},afade=t=out:st={T-0.25:.2f}:d=0.25", "-c:a", "pcm_s24le", f"{A}/mix.wav")


# ---------- graphics ----------
e = H.escape
PHONE_SVG = ('<svg viewBox="0 0 24 24"><path fill="#fff" d="M6.6 10.8c1.4 2.8 3.8 5.1 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20'
             'c0 .6-.4 1-1 1C10.6 21 3 13.4 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1L6.6 10.8z"/></svg>')
CHECK_SVG = '<svg viewBox="0 0 40 40"><path class="tick" d="M10 21 l7 7 l14 -16" fill="none" stroke="#fff" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
PIN_SVG = ('<svg viewBox="0 0 100 130"><path fill="var(--red)" d="M50 0C22.4 0 0 22.4 0 50c0 34 50 80 50 80s50-46 50-80C100 22.4 77.6 0 50 0z"/>'
           '<circle cx="50" cy="48" r="17" fill="#fff"/></svg>')


def item_html(i, it):
    t, iid = it["type"], f"i{i}"
    if t == "date":
        bp = fit(it["big"], 236, MAXW, 900, -0.02)
        pp = fit(it["pill"], 64, MAXW - 90, 800, 0.08)
        return (f'<div class="it date" id="{iid}"><div class="row mask" style="top:{455}px;height:{int(bp*0.86)}px">'
                f'<div class="big" style="font-size:{bp}px;line-height:{int(bp*0.86)}px">{e(it["big"])}</div></div>'
                f'<div class="row" style="top:{690}px"><div class="pill r" style="font-size:{pp}px">{e(it["pill"])}</div></div></div>')
    if t == "tilt":
        p = fit(it["text"], 84, MAXW - 110, 900, 0.03)
        return (f'<div class="it" id="{iid}"><div class="row" style="top:{562}px"><div class="tilt" style="font-size:{p}px">'
                f'{e(it["text"])}</div></div></div>')
    if t == "stack":
        p1 = fit(it["top"], 66, MAXW - 80, 800, 0.06)
        p2 = fit(it["bottom"], 66, MAXW - 80, 800, 0.06)
        p = min(p1, p2)
        return (f'<div class="it" id="{iid}"><div class="row" style="top:530px"><div class="pill r a" style="font-size:{p}px">{e(it["top"])}</div></div>'
                f'<div class="row" style="top:664px"><div class="pill w b" style="font-size:{p}px">{e(it["bottom"])}</div></div></div>')
    if t == "prize":
        p = fit(it["text"], 84, MAXW - 110, 900, 0.03)
        kick = ""
        if it.get("kick"):
            kp = fit(it["kick"], 64, MAXW - 90, 800, 0.08)
            kick = f'<div class="row kick" style="top:232px"><div class="pill r" style="font-size:{kp}px">{e(it["kick"])}</div></div>'
        return (f'<div class="it" id="{iid}"><div class="pz"><img src="assets/prizes/{it["img"]}" alt=""><div class="sh"></div></div>'
                f'{kick}<div class="row lab"><div class="tilt" style="font-size:{p}px">{e(it["text"])}</div></div></div>')
    if t == "cert":
        p = fit(it["text"], 84, MAXW - 110, 900, 0.03)
        t1 = fit(it.get("brand", "TGI FRIDAYS"), 58, 490, 900, 0.02)
        t2 = fit("ПОДАРОЧНЫЙ", 38, 490, 800, 0.14)
        t3 = fit("СЕРТИФИКАТ", 80, 490, 900, 0.01)
        return (f'<div class="it" id="{iid}"><div class="cert"><div class="pat"></div><div class="fr"></div><div class="rb"></div>'
                f'<div class="bw l"></div><div class="bw r"></div><div class="kn"></div>'
                f'<div class="tx"><div class="t1" style="font-size:{t1}px">{e(it.get("brand", "TGI FRIDAYS"))}</div>'
                f'<div class="t2" style="font-size:{t2}px">ПОДАРОЧНЫЙ</div><div class="t3" style="font-size:{t3}px">СЕРТИФИКАТ</div><div class="ln2"></div></div>'
                f'<div class="sh"></div></div>'
                f'<div class="row lab"><div class="tilt" style="font-size:{p}px">{e(it["text"])}</div></div></div>')
    if t == "sticker":
        bp = fit(it["big"], 210, 330, 900, -0.03)
        rays = "".join(f'<div class="ray" style="transform:rotate({a}deg)"><div class="ln"></div></div>'
                       for a in (8, 38, 66, 98, 128, 156, 188, 218, 246, 278, 308, 336))
        small = f'<div class="sm">{e(it.get("small", ""))}</div>' if it.get("small") else ""
        return (f'<div class="it" id="{iid}"><div class="rays">{rays}</div><div class="stk"><div class="ring"></div>'
                f'<div class="sb" style="font-size:{bp}px">{e(it["big"])}</div>{small}</div></div>')
    if t == "phone":
        np_ = fit(it["number"], 150, MAXW, 900, -0.01)
        nm = fit(it["name"], 104, 700, 900, 0.0)
        rnd = random.Random(7)
        snow = "".join(f'<i style="left:{rnd.randint(0, 790)}px;top:{rnd.randint(-40, 1300)}px;width:{(d:=rnd.choice((4,5,6,7,9)))}px;'
                       f'height:{d}px;opacity:{rnd.uniform(.35, .85):.2f}" data-v="{rnd.uniform(120, 260):.0f}" data-x="{rnd.uniform(-30, 30):.0f}"></i>'
                       for _ in range(46))
        return (f'<div class="it" id="{iid}"><div class="shade"></div><div class="snow">{snow}</div>'
                f'<div class="row nm" style="top:470px;font-size:{nm}px"><span>{e(it["name"])}</span></div>'
                f'<div class="call"><div class="ci">{PHONE_SVG}</div></div>'
                f'<div class="row mask" style="top:{800}px;height:{int(np_*0.9)}px"><div class="big num" style="font-size:{np_}px;line-height:{int(np_*0.9)}px">{e(it["number"])}</div></div>'
                f'<div class="uline"></div></div>')
    if t == "loc":
        tp = fit(it["title"], 132, MAXW, 900, 0.0)
        pp = fit(it["pill"], 50, MAXW - 70, 800, 0.06)
        return (f'<div class="it" id="{iid}"><div class="pin">{PIN_SVG}</div>'
                f'<div class="row mask" style="top:600px;height:{int(tp*0.88)}px"><div class="big" style="font-size:{tp}px;line-height:{int(tp*0.88)}px">{e(it["title"])}</div></div>'
                f'<div class="row" style="top:{744}px"><div class="pill r" style="font-size:{pp}px;padding:0 30px;height:92px;line-height:92px">{e(it["pill"])}</div></div></div>')
    if t == "check":
        tp = fit(it["title"], 60, MAXW - 90, 800, 0.06)
        rows = ""
        for k, (txt, _) in enumerate(it["rows"]):
            rp = fit(txt, 64, 560, 900, 0.01)
            rows += (f'<div class="ck" style="top:{170 + k * 150}px"><div class="bx">{CHECK_SVG}</div>'
                     f'<div class="ct" style="font-size:{rp}px">{e(txt)}</div></div>')
        return (f'<div class="it" id="{iid}"><div class="row" style="top:300px"><div class="pill r ttl" style="font-size:{tp}px">{e(it["title"])}</div></div>'
                f'<div class="chk">{rows}</div></div>')
    raise ValueError(t)


CAP_TOP, CAP_PITCH, CAP_PX, CAP_MAXW = 1146, 66, 48, 680


def caps_html():
    out = []
    for p, page in enumerate(plan.CAPS):
        lines = [" ".join(w[0] for w in ln) for ln in page]
        px = min(CAP_PX, *(fit(l, CAP_PX, CAP_MAXW - 20 * len(l.split()), 800, 0.0) for l in lines))
        rows = "".join(
            f'<div class="cl" style="top:{li * CAP_PITCH}px">' + "".join(f'<span class="cw">{e(w[0])}</span>' for w in ln) + "</div>"
            for li, ln in enumerate(page))
        out.append(f'<div class="pg" id="p{p}" style="font-size:{px}px">{rows}</div>')
    return "".join(out)


def html():
    tpl = open("template.html", encoding="utf-8").read()
    items = "\n".join(item_html(i, it) for i, it in enumerate(plan.ITEMS))
    cfg = {"items": [{k: v for k, v in it.items() if k in ("type", "at", "out", "lab_at", "rows")} for it in plan.ITEMS],
           "caps": [[[w[1:] for w in ln] for ln in page] for page in plan.CAPS], "capsOff": plan.CAPS_OFF}
    out = (tpl.replace("{{TITLE}}", plan.TITLE).replace("{{TOTAL}}", f"{T:.2f}").replace("{{ITEMS}}", items)
           .replace("{{CAPS}}", caps_html()).replace("{{CFG}}", json.dumps(cfg, ensure_ascii=False)))
    open("hyperframes/index.html", "w", encoding="utf-8").write(out)


if __name__ == "__main__":
    which = sys.argv[1:] or ["shots", "voice", "html"]
    only = [w for w in which if w.startswith("s") and w[1:3].isdigit()]
    if "shots" in which or only: shots(only or None)
    if "voice" in which: voice()
    if "html" in which: html()
