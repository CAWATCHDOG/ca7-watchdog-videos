#!/usr/bin/env python3
"""Daily Sikh history video with the painted poster as its picture (1080x1920), Punjabi only on screen.
usage: make_poster_video.py day.json art_dir out.mp4 [--stills]
Voice, speed, pauses and sound are the same as make_history.py. Needs "date_pa" and "poster" in the day file:
title (2-3 short lines), ribbon, steps (exactly 4: when, head, text) and show: for every narrated card (each section, then
the closing words) the list of step numbers to light up, [] = all of them. art_dir: hero.jpg (wide), s1.jpg ... s4.jpg (square).
Art shows places and objects only, never the Gurus, shaheeds or any real person. All words are set here with a real font."""
import html, json, os, re, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import make_history as h
from make_history import m
FONT = os.path.abspath(os.path.join(HERE, "..", "..", "hukamnama", "tools", "fonts", "NotoSansGurmukhi.ttf"))
COL = ["#c97a08", "#2568a0", "#b03c14", "#2c2a78"]

def page(j, art, lit):
    p = j["poster"]; e = html.escape
    steps = "".join(f'''<div class="c {'' if not lit or i + 1 in lit else 'off'} {'on' if i + 1 in lit else ''}" style="--c:{COL[i]}">
      <div class="h"><b>{i + 1}</b><div><small>{e(s["when"])}</small>{e(s["head"])}</div></div>
      <div class="x"><img src="file://{art}/s{i + 1}.jpg"><p>{e(s["text"])}</p></div></div>''' for i, s in enumerate(p["steps"]))
    title = "".join(f'<div class="fit">{e(t)}</div>' for t in p["title"])
    voice = "ਆਵਾਜ਼ ਅਤੇ ਤਸਵੀਰਾਂ ਏ.ਆਈ. ਨਾਲ ਬਣਾਈਆਂ ਗਈਆਂ ਹਨ"
    return f'''<meta charset="utf-8"><style>
    @font-face{{font-family:G;src:url("file://{FONT}");font-weight:100 900}}
    *{{box-sizing:border-box;margin:0}} body{{width:1080px;height:1920px;font-family:G,Inter,"DejaVu Sans";position:relative;overflow:hidden;background:#f8ecd2}}
    .hero{{position:absolute;inset:0 0 auto;height:850px;background:linear-gradient(#0b1840 0,#0b1840 15%,#0b103088 50%,#0000 72%),url("file://{art}/hero.jpg") center 125px/auto 100% no-repeat #0b1840;
      border-bottom:8px solid #c9962e;border-radius:0 0 50% 50%/0 0 46px 46px}}
    .show{{position:absolute;top:70px;width:100%;text-align:center;color:#fff3d0;font-weight:800;font-size:54px;line-height:1.35;text-shadow:0 3px 8px #000}}
    .show span{{font:52px "DejaVu Sans";color:#f2c14e;margin:0 22px}} .show small{{display:block;font-size:30px;font-weight:600;color:#e9dcc0}}
    .t{{position:absolute;top:196px;width:100%;text-align:center;font-weight:900;line-height:1.3}}
    .t div{{white-space:nowrap;width:max-content;margin:auto;font-size:112px;background:linear-gradient(#fff3b8,#f6c544 50%,#dd8a12);-webkit-background-clip:text;color:transparent;
      filter:drop-shadow(0 3px 0 #7c1d0c) drop-shadow(0 6px 9px #000a)}}
    .rib{{position:absolute;left:50%;transform:translateX(-50%);white-space:nowrap;padding:10px 52px;color:#fff3d0;border:3px solid #e3b04b;font-weight:700;background:#8a1a14;font-size:33px;
      clip-path:polygon(0 0,100% 0,97.5% 50%,100% 100%,0 100%,2.5% 50%)}}
    .g{{position:absolute;top:884px;left:76px;right:76px;display:grid;grid-template-columns:1fr 1fr;gap:22px}}
    .c{{height:346px;background:#fffaf0;border:4px solid #d2a54a;border-radius:26px;overflow:hidden}}
    .off{{opacity:.5}} .on{{border-color:#f0a91c;box-shadow:0 0 0 6px #f6c544,0 8px 26px #0006}}
    .h{{background:var(--c);color:#fff;display:flex;align-items:center;gap:14px;padding:6px 14px;height:112px;font-weight:800;font-size:33px;line-height:1.3}}
    .h b{{flex:none;width:56px;height:56px;border-radius:50%;border:4px solid #f0cf85;font:800 30px/48px Inter;text-align:center}} .h small{{display:block;font-size:25px;font-weight:600;color:#ffe9b5}}
    .x{{display:flex;align-items:center;gap:12px;height:226px;padding:0 12px}} .x img{{flex:none;width:156px;height:156px;object-fit:cover;border-radius:50%;border:5px solid #e6bd62}}
    .x p{{font-size:29px;line-height:1.4;color:#2b2118;font-weight:600}}
    .a{{position:absolute;top:1612px;width:100%;text-align:center;font-size:24px;color:#7b6a4c}}
    .f{{position:absolute;top:1668px;left:140px;right:140px;border:3px solid #c9962e;border-radius:18px;color:#7a1712;font-weight:800;font-size:34px;line-height:1.5;text-align:center;padding:8px}}
    </style><div class="hero"></div><div class="show"><span>☬</span>ਅੱਜ ਦਾ ਸਿੱਖ ਇਤਿਹਾਸ<span>☬</span><small>{e(j["date_pa"])}</small></div>
    <div class="t">{title}</div><div class="rib">{e(p["ribbon"])}</div><div class="g">{steps}</div><div class="a">{voice}</div>
    <div class="f">ਵਾਹਿਗੁਰੂ ਜੀ ਕਾ ਖ਼ਾਲਸਾ,<br>ਵਾਹਿਗੁਰੂ ਜੀ ਕੀ ਫ਼ਤਹਿ</div>'''

def draw(j, art, bd):
    from playwright.sync_api import sync_playwright
    p = j["poster"]; n = len(j["sections"]) + 1; show = p["show"]
    assert len(p["steps"]) == 4 and len(show) == n, f"need 4 steps and {n} lists in show"
    words = p["title"] + [p["ribbon"], j["date_pa"]] + [s[k] for s in p["steps"] for k in ("when", "head", "text")]
    if re.search("[A-Za-z]", " ".join(words)): print("WARNING: English letters on the poster")
    out = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": m.W, "height": m.H})
        for i, lit in enumerate(show):
            f = f"{bd}/poster.html"; open(f, "w").write(page(j, art, lit)); pg.goto("file://" + f); pg.evaluate("document.fonts.ready.then(()=>1)")
            for w in pg.evaluate('''()=>{const W=[];document.querySelectorAll(".fit").forEach(d=>{let s=112;while(d.offsetWidth>900&&s>50)d.style.fontSize=--s+"px"});
              const t=document.querySelector(".t").getBoundingClientRect(),r=document.querySelector(".rib");r.style.top=t.bottom+14+"px";
              if(r.offsetWidth>980)W.push("ribbon too long");if(t.bottom>590)W.push("title too tall");
              document.querySelectorAll(".c").forEach((c,i)=>{const p=c.querySelector("p"),d=c.querySelector(".h>div");
                if(p.offsetHeight>222)W.push("step "+(i+1)+" text too long");if(d.offsetHeight>112)W.push("step "+(i+1)+" heading too long")});
              document.querySelectorAll("img").forEach(i=>{if(!i.naturalWidth)W.push("missing "+i.src)});return W}'''):
                if i == 0: print("WARNING:", w)
            pg.screenshot(path=f"{bd}/card_{i}.png"); out.append(Image.open(f"{bd}/card_{i}.png").convert("RGB"))
        b.close()
    return out

def main():
    j = json.load(open(sys.argv[1])); art, out = os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
    bd = os.path.join(os.path.dirname(out), "build_sh"); os.makedirs(bd, exist_ok=True)
    cards = draw(j, art, bd)
    if "--stills" in sys.argv: return
    durs = m.narrate([h.say(v) for v in [s["vo"] for s in j["sections"]] + [j["outro_vo"]]], bd, {"voice_lang": "pa"}, h.PACE, h.META_RATE)
    if m.assemble(cards, durs, bd, out) > 88: print("WARNING: over 88 s, shorten the narration")

if __name__ == "__main__": main()
