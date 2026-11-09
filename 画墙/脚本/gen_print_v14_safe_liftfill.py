# -*- coding: utf-8 -*-
"""画墙定稿·无边距安全版 v14(2026-11-10):在 v13 基础上修一处:
  v13 的页面底色取自「抬黑位之前」的作品边色,B/C 档画面提亮后底色没跟着提,画面上下边缘会比底色亮,出现接缝。
  v14 先抬黑位、再取边色,底色与画面同调。其余(整幅不裁、SAFE 出血余量、从原图一次生成)与 v13 相同。
用法:python gen_print_v14_safe_liftfill.py   → F2 哈默修伊 B/C(A 档黑位 0,与 v13 相同,不重出)
输出 06_打印稿/定稿_无边距安全/,文件名带「_底色同调」,不覆盖 v13 的稿。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import gen_print_v6_frame as g
import gen_print_v13_safe_all as v13
Image.MAX_IMAGE_PIXELS = None

def make(name, path, landscape, lifts, label=None, out=None):
    src = g.to_srgb(Image.open(path))
    pw, ph = ((g.A4[1], g.A4[0]) if landscape else g.A4)
    aw, ah = pw - 2*v13.SAFE, ph - 2*v13.SAFE
    H = ah; W = H*src.width/src.height
    if W > aw: W = aw; H = W*src.height/src.width
    tp = src.resize((g.px(W), g.px(H)), Image.LANCZOS)
    for tag, lb in lifts:
        im = g.lift(tp, lb)
        col = v13.edge_color(im)
        pg = Image.new("RGB", (g.px(pw), g.px(ph)), col)
        pg.paste(im, ((pg.width - im.width)//2, (pg.height - im.height)//2))
        stem = f"{name}_无边距安全_{tag}_黑位{lb}_底色同调"
        if label:   # 普通纸测试稿:编号标签印在下方底色带里,离纸边 1 cm,避开无边距裁切
            txt = label.format(tag=tag, lb=lb)
            d = ImageDraw.Draw(pg); f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", g.px(0.32))
            tw = d.textlength(txt, font=f); y = pg.height - g.px(1.0) - g.px(0.32)
            ink = tuple(min(255, c + 60) for c in col)
            d.text(((pg.width - tw)/2, y), txt, font=f, fill=ink)
            stem += "_" + txt.split()[0]
        g.save(pg, out or OUT, stem)
        print(f"{name} {tag}: 作品 {W:.1f}×{H:.1f} cm,底色 RGB{col}")

OUT = v13.OUT
SRC = g.LIB/"哈默修伊_Vilhelm.Hammershøi_1864-1916/油画/1903_背影女子的室内/原图.jpg"

TEST = g.BASE/"06_打印稿"/"_测试"

if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == "test":   # python … test T05 C  → 带标签测试稿进 _测试/
        tno, want = sys.argv[2], sys.argv[3:] or ["B", "C"]
        lifts = [x for x in g.LIFTS if x[0] in want]
        make("F2_哈默修伊_A4竖", SRC, False, lifts,
             label=tno + "  2026-11-10  F2 Hammershoi  {tag} black-lift {lb}  fill-matched  AirPrint plain High borderless", out=TEST)
    else:
        make("F2_哈默修伊_A4竖", SRC, False, g.LIFTS[1:])
