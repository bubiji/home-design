# -*- coding: utf-8 -*-
"""带衬底/拍摄背景的纸本作品(版画、素描)的「无边距安全」稿(2026-12-04,伦勃朗《书房中的学者》首次使用)。
v15 会把馆方扫描件四周的衬底(白/灰背景)当成作品铺上去,页面底色也取成衬底色 → 四边一圈白框。
本脚本照《三棵树》(v12)的做法:先找到作品纸张的边、去掉纸外的背景,再用作品自己的纸色铺满页面。
  ① 纸一毫米都不裁(铁律 0b):每边按「纸最靠外的位置」裁;纸边略歪留下的楔形背景,逐行/逐列改成纸色,不裁纸。
  ② 页面底色 = 纸张边缘一圈(纸边往里 PAPER_IN 像素内)的中位色,不是衬底色。
  ③ 其余同 v15:横竖自动、四边各留 SAFE 出血余量、先抬黑位再取色、测试稿带标签、从原图一次生成、存一次。
用法:
  python3.14 gen_print_v16_sheet.py <原图> <短名> [--lift 0] [--test T19] [--tag "..."] [--bg-tol 8]
背景判定:四边最外 40 px 的中位亮度为背景亮度,比它暗 bg-tol 以上算进入纸张。背景必须比纸亮(白衬底);深色背景的扫描件不适用,先人工确认。"""
import argparse, datetime
import numpy as np
from PIL import Image
import gen_print_v6_frame as g
import gen_print_v13_safe_all as v13
import gen_print_v15_any as v15
Image.MAX_IMAGE_PIXELS = None
TIER = {0: "A", 8: "B", 16: "C"}
PAPER_IN = (4, 16)          # 取纸色的带:纸边往里 4–16 px


def sheet(src, tol):
    """返回 (裁好、背景已换成纸色的图, 纸色, 裁切框, 改色像素数)。"""
    a = np.asarray(src).astype(np.int16); lum = a.mean(2); H, W = lum.shape
    bgv = np.median(np.concatenate([lum[:40].ravel(), lum[-40:].ravel(), lum[:, :40].ravel(), lum[:, -40:].ravel()]))
    paper = lum < bgv - tol
    def scan(m):                                   # 每列从上往下第一个纸像素
        hit = m.argmax(0); hit[~m.any(0)] = m.shape[0]; return hit
    top, bot = scan(paper), scan(paper[::-1]); left, right = scan(paper.T), scan(paper.T[::-1])
    c = slice(int(W*.05), int(W*.95)); r = slice(int(H*.05), int(H*.95))
    y1, y2 = int(top[c].min()), H - int(bot[c].min())
    x1, x2 = int(left[r].min()), W - int(right[r].min())
    # 纸色:纸边往里 PAPER_IN 的带里、亮于中位的像素(避开版痕墨线)
    band = np.zeros_like(paper)
    for x in range(W):
        if top[x] < H: band[top[x]+PAPER_IN[0]: top[x]+PAPER_IN[1], x] = True
        if bot[x] < H: band[H-bot[x]-PAPER_IN[1]: H-bot[x]-PAPER_IN[0], x] = True
    for y in range(H):
        if left[y] < W: band[y, left[y]+PAPER_IN[0]: left[y]+PAPER_IN[1]] = True
        if right[y] < W: band[y, W-right[y]-PAPER_IN[1]: W-right[y]-PAPER_IN[0]] = True
    pv = a[band & paper]; pv = pv[pv.mean(1) >= np.median(pv.mean(1))]
    col = tuple(int(v) for v in np.median(pv, 0))
    # 纸外的背景(从四边扫到第一个纸像素之前)改成纸色
    bgmask = np.zeros_like(paper)
    for x in range(W):
        bgmask[:top[x], x] = True; bgmask[H-bot[x]:, x] = True
    for y in range(H):
        bgmask[y, :left[y]] = True; bgmask[y, W-right[y]:] = True
    out = a.copy(); out[bgmask] = col
    box = (x1, y1, x2, y2)
    n = int(bgmask[y1:y2, x1:x2].sum())
    return Image.fromarray(out.astype(np.uint8)[y1:y2, x1:x2]), col, box, n


TREES_TONE = (85.7, 1.3, 10.9)   # 三棵树定稿用的 Met 藏本纸面 L*a*b*(v12 的 T_L/T_A/T_B)


def paper_tone(im, col, target):
    """同 v12 的 Met 调子:只把纸面移到目标 L*a*b*,墨线不动(按亮度加权)。返回新图和新纸色。"""
    T_L, T_A, T_B = target
    L, a, b = g.to_lab(Image.new("RGB", (1, 1), col)); pL, pa, pb = float(L[0, 0]), float(a[0, 0]), float(b[0, 0])
    L, a, b = g.to_lab(im)
    w = np.clip((L - 35)/40, 0, 1) * np.clip((pL + 8 - L)/8, 0, 1)
    out = g.lab_to_img(np.clip(L*T_L/pL, 0, 100), a + w*(T_A - pa), b + w*(T_B - pb))
    c = g.lab_to_img(np.array([[T_L]]), np.array([[T_A]]), np.array([[T_B]]))
    return out, tuple(int(v) for v in np.asarray(c)[0, 0])


def make(src_path, name, lifts, test=None, tag="", route="AirPrint plain High borderless", tol=8, tone=None, cover=0.0, up=0.0):
    src0 = g.to_srgb(Image.open(src_path))
    src, col0, box, n = sheet(src0, tol)
    print(f"纸张框 {box}(原图 {src0.width}×{src0.height}),框内改成纸色的背景像素 {n},纸色 RGB{col0}")
    if tone:
        src, col0 = paper_tone(src, col0, tone); name += "_三棵树调子"
        print(f"纸面调子移到 L*a*b* {tone},新纸色 RGB{col0}")
    land = src.width > src.height
    pw, ph = ((g.A4[1], g.A4[0]) if land else g.A4)
    aw, ah = pw - 2*v13.SAFE, ph - 2*v13.SAFE
    H = ah; W = H*src.width/src.height
    if W > aw: W = aw; H = W*src.height/src.width
    if cover:   # 用户同意时才用:按 cover 比例吃掉长边方向的色带,代价是两侧(或上下)对称裁掉画面
        if land: W2 = W + cover*(aw - W); H2 = W2*src.height/src.width; keep = round(src.height*ah/H2) if H2 > ah else src.height
        else:    H2 = H + cover*(ah - H); W2 = H2*src.width/src.height; keep = round(src.width*aw/W2) if W2 > aw else src.width
        cut = (src.width if not land else src.height) - keep
        src = src.crop((cut//2, 0, cut//2 + keep, src.height)) if not land else src.crop((0, cut//2, src.width, cut//2 + keep))
        W, H = (min(W2, aw), H2) if not land else (W2, min(H2, ah))
        print(f"cover {cover}:每侧裁掉原图 {cut//2} px(打印后每侧约 {cut/2/(keep if not land else keep)*(W if not land else H):.2f} cm)")
        name += f"_裁侧{round(cover*100)}"
    tp = src.resize((g.px(W), g.px(H)), Image.LANCZOS)
    out = g.BASE/"06_打印稿"/("_测试" if test else "定稿_无边距安全"); res = []
    for lb in lifts:
        im = g.lift(tp, lb)
        col = tuple(int(v) for v in np.asarray(g.lift(Image.new("RGB", (1, 1), col0), lb))[0, 0])   # 纸色同样抬黑位
        tier = TIER.get(lb, f"L{lb}")
        pg = Image.new("RGB", (g.px(pw), g.px(ph)), col)
        pg.paste(im, ((pg.width - im.width)//2, (pg.height - im.height)//2 - g.px(up)))   # up>0:画面上移(补偿打印机上下不对称)
        stem = f"{name}_A4{'横' if land else '竖'}_无边距安全_纸色_{tier}_黑位{lb}" + (f"_上移{up*10:g}mm" if up else "")
        where = ""
        if test:
            txt = f"{test}  {datetime.date.today().isoformat()}  {tag}  {tier} black-lift {lb}  sheet-fill  {route}".replace("    ", "  ")
            where = v15.stamp(pg, txt, col, (ph - H)/2, (pw - W)/2); stem += f"_{test}"
        g.save(pg, out, stem); res.append(out/f"{stem}.jpg")
        print(f"{stem}: 作品 {W:.1f}×{H:.1f} cm({src.width/(W/2.54):.0f} ppi),色带 左右 {(pw-W)/2:.2f} / 上下 {(ph-H)/2:.2f} cm,底色 RGB{col}" + (f",标签在 {where}" if where else ""))
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("name")
    ap.add_argument("--lift", default="0"); ap.add_argument("--test"); ap.add_argument("--tag", default="")
    ap.add_argument("--route", default="AirPrint plain High borderless"); ap.add_argument("--bg-tol", type=int, default=8)
    ap.add_argument("--up", type=float, default=0.0, help="画面上移 cm(实印上边留白偏多时用;伦勃朗 T21 实印后用户定 0.2)")
    ap.add_argument("--cover", type=float, default=0.0, help="0=不裁(默认,铁律 0b);1=裁两侧铺满长边;0.5=一半。违反 0b,必须用户点头")
    ap.add_argument("--tone", default="", help="trees = 纸面调子对齐三棵树定稿(Met 纸色);或 L,a,b。只挪纸面:原图中暗部 a*<0 时会偏橄榄绿并整体变暗(伦勃朗 T21 实印偏绿,见 art-print「调色:别人的纸色不能照搬」),先量再用")
    a = ap.parse_args()
    tone = TREES_TONE if a.tone == "trees" else (tuple(float(x) for x in a.tone.split(",")) if a.tone else None)
    make(a.src, a.name, [int(x) for x in a.lift.split(",")], a.test, a.tag, a.route, a.bg_tol, tone, a.cover, a.up)
