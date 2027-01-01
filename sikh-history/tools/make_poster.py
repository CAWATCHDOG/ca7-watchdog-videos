#!/usr/bin/env python3
"""Daily Sikh history picture post (1080x1350, Punjabi only). usage: make_poster.py day.json art_dir out.jpg
Reads "poster" in the day file: title (2-3 short lines), ribbon, strip, steps (exactly 4: when, head, text).
art_dir holds hero.jpg (wide) and s1.jpg ... s4.jpg (square). Art shows places and objects only, never the Gurus or shaheeds.
All words are set here with a real Gurmukhi font, never by the picture generator."""
import html, json, os, re, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "..", "hukamnama", "tools", "fonts", "NotoSansGurmukhi.ttf")
COL = ["#d98a12", "#2f78b0", "#b8431a", "#2c2a78"]

def main():
    j = json.load(open(sys.argv[1])); p = j["poster"]; art = os.path.abspath(sys.argv[2]); out = os.path.abspath(sys.argv[3])
    assert len(p["steps"]) == 4, "poster needs exactly 4 steps"
    e = html.escape
    words = p["title"] + [p["ribbon"], p["strip"]] + [s[k] for s in p["steps"] for k in ("when", "head", "text")]
    if re.search("[A-Za-z]", " ".join(words)):
        print("WARNING: English letters on the poster")
    steps = "".join(f'''<div class="c" style="--c:{COL[i]}"><div class="top"></div><div class="n">{i+1}</div>
      <img src="file://{art}/s{i+1}.jpg"><div class="w">{e(s["when"])}</div><h3>{e(s["head"])}</h3><i></i><p>{e(s["text"])}</p></div>'''
      for i, s in enumerate(p["steps"]))
    title = "".join(f'<div class="fit">{e(t)}</div>' for t in p["title"])
    page = f'''<meta charset="utf-8"><style>
    @font-face{{font-family:G;src:url("file://{FONT}");font-weight:100 900}}
    *{{box-sizing:border-box;margin:0}} body{{width:1080px;height:1350px;font-family:G,Inter,"DejaVu Sans";position:relative;overflow:hidden;background:#f8ecd2}}
    .hero{{position:absolute;inset:0 0 auto;height:690px;background:linear-gradient(#0b1030d0 0,#0b103070 45%,#0000 70%),url("file://{art}/hero.jpg") center/cover;
      border-bottom:7px solid #c9962e;border-radius:0 0 50% 50%/0 0 46px 46px}}
    .k{{position:absolute;top:26px;font:64px "DejaVu Sans";color:#f2c14e;text-shadow:0 2px 6px #000}}
    .t{{position:absolute;top:22px;left:110px;right:110px;text-align:center;font-weight:900;line-height:1.32}}
    .t div{{white-space:nowrap;width:max-content;margin:auto;font-size:104px;background:linear-gradient(#fff3b8,#f6c544 50%,#dd8a12);-webkit-background-clip:text;color:transparent;
      filter:drop-shadow(0 3px 0 #7c1d0c) drop-shadow(0 6px 9px #000a)}}
    .r{{position:absolute;left:50%;transform:translateX(-50%);white-space:nowrap;padding:9px 46px;color:#fff3d0;border:3px solid #e3b04b;font-weight:700}}
    .rib{{background:#8a1a14;font-size:29px;clip-path:polygon(0 0,100% 0,97.5% 50%,100% 100%,0 100%,2.5% 50%)}}
    .strip{{top:664px;background:#143c86;font-size:33px;border-radius:12px}}
    .g{{position:absolute;top:768px;left:26px;right:26px;display:grid;grid-template-columns:repeat(4,1fr);gap:16px}}
    .c{{position:relative;height:416px;background:#fffaf0;border:3px solid #d2a54a;border-radius:24px;text-align:center;padding:30px 10px 0;overflow:visible}}
    .top{{position:absolute;inset:0 0 auto;height:130px;background:var(--c);border-radius:20px 20px 0 0}}
    .n{{position:absolute;top:-27px;left:50%;margin-left:-27px;width:54px;height:54px;border-radius:50%;background:var(--c);border:4px solid #f0cf85;color:#fff;font:800 28px/46px Inter,G;z-index:2}}
    .c img{{position:relative;width:184px;height:184px;object-fit:cover;border-radius:50%;border:5px solid #e6bd62;display:block;margin:0 auto 4px}}
    .w{{color:var(--c);font-weight:800;font-size:23px;line-height:1.35}} h3{{color:#4a1210;font-size:25px;font-weight:800;line-height:1.35}}
    .c i{{display:block;width:70px;height:2px;background:#d2a54a;margin:4px auto}} .c p{{font-size:20.5px;line-height:1.42;color:#2b2118;font-weight:500}}
    .f{{position:absolute;bottom:42px;left:40px;width:590px;height:98px;border:3px solid #c9962e;border-radius:18px;color:#7a1712;font-weight:800;font-size:28px;line-height:1.5;text-align:center;padding-top:4px}}
    .b{{position:absolute;bottom:42px;right:40px;width:390px;height:98px;background:#7a1712;border:4px solid #e3b04b;border-radius:18px;text-align:center;color:#ffd97a;font-weight:900;font-size:36px;line-height:1.35;padding-top:0}}
    .b small{{display:block;font-size:20px;font-weight:600;color:#fff3d0;line-height:1.3}} .a{{position:absolute;bottom:9px;width:100%;text-align:center;font-size:17px;color:#7b6a4c}}
    </style><div class="hero"></div><div class="k" style="left:30px">☬</div><div class="k" style="right:30px">☬</div>
    <div class="t">{title}</div><div class="r rib">{e(p["ribbon"])}</div><div class="r strip">{e(p["strip"])}</div><div class="g">{steps}</div>
    <div class="f">ਵਾਹਿਗੁਰੂ ਜੀ ਕਾ ਖ਼ਾਲਸਾ,<br>ਵਾਹਿਗੁਰੂ ਜੀ ਕੀ ਫ਼ਤਹਿ</div><div class="b">ਹੁਕਮਨਾਮਾ<small>ਅੱਜ ਦਾ ਸਿੱਖ ਇਤਿਹਾਸ</small></div>
    <div class="a">ਤਸਵੀਰਾਂ ਕੰਪਿਊਟਰ (ਏ.ਆਈ.) ਨਾਲ ਬਣਾਈਆਂ ਗਈਆਂ ਹਨ</div>'''
    tmp = out + ".html"; open(tmp, "w").write(page)
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=2)
        pg.goto("file://" + tmp); pg.evaluate("document.fonts.ready")
        for w in pg.evaluate('''()=>{const W=[];document.querySelectorAll(".fit").forEach(d=>{let s=104;while(d.offsetWidth>840&&s>50)d.style.fontSize=--s+"px"});
          const t=document.querySelector(".t").getBoundingClientRect(),r=document.querySelector(".rib");r.style.top=t.bottom+12+"px";
          if(r.offsetWidth>1000)W.push("ribbon too long"); if(t.bottom>460)W.push("title too tall");
          document.querySelectorAll(".c").forEach((c,i)=>{if(c.scrollHeight>c.clientHeight+28||c.querySelector("p").getBoundingClientRect().bottom>c.getBoundingClientRect().bottom-8)W.push("card "+(i+1)+" text too long")});
          document.querySelectorAll("img").forEach(i=>{if(!i.naturalWidth)W.push("missing "+i.src)});return W}'''):
            print("WARNING:", w)
        pg.screenshot(path=out, type="jpeg", quality=92); b.close()
    os.remove(tmp); print("done", out)

if __name__ == "__main__": main()
