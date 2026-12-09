"""Gerador de card único da Lucidez (1080x1350).

Uso:
  python3 ferramentas/card.py --manchete "Texto com *grifo*" --editoria "Eleições 2026 · TSE" \
      --fonte "g1 · Folha" --data "09.dez.2026" --saida img/cards/2026-12-09-slug.jpg \
      [--foto img/foto.jpg] [--foto2 img/outra.jpg] [--tom denuncia|seria|positiva] [--credito "Foto: Fulano/Agência Brasil"]

Sem --foto, o topo vira um painel escuro com a marca.
"""
import argparse
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

TINTA = (14, 26, 43)
PAPEL, LUZ = (244, 241, 234), (242, 179, 61)
GRAFITE, LINHA = (91, 101, 115), (217, 211, 199)
MX = 96
W, H, FOTO_H = 1080, 1350, 800
LORA = '/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf'
INTER = '/usr/share/fonts/opentype/inter/Inter-Regular.otf'
INTER_B = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
INTER_SB = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'


def lora(size, weight=b'Bold'):
    f = ImageFont.truetype(LORA, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def inter(size, bold=False, semi=False):
    return ImageFont.truetype(INTER_B if bold else (INTER_SB if semi else INTER), size)


def blank(w, h):
    return Image.new('RGBA', (max(1, int(w)), max(1, int(h))), (0, 0, 0, 0))


def wrap(text, font, maxw, draw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if draw.textlength(test, font=font) <= maxw:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_block(text, font, color, maxw, lh=1.22):
    d = ImageDraw.Draw(blank(1, 1))
    lines = wrap(text, font, maxw, d)
    asc, desc = font.getmetrics()
    step = int((asc + desc) * lh)
    img = blank(maxw, step * len(lines) + desc)
    dr = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        dr.text((0, i * step), ln, font=font, fill=color)
    return img


def tag(text, font, fg, bg, padx=22, pady=12, tracking=3):
    d = ImageDraw.Draw(blank(1, 1))
    tw = sum(d.textlength(c, font=font) + tracking for c in text) - tracking
    asc, desc = font.getmetrics()
    img = blank(tw + 2 * padx, asc + 2 * pady + 4)
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, img.width, img.height], fill=bg)
    x = padx
    for c in text:
        dr.text((x, pady - 2), c, font=font, fill=fg)
        x += dr.textlength(c, font=font) + tracking
    return img


def logo(size, color, dot=True):
    f = lora(size)
    d = ImageDraw.Draw(blank(1, 1))
    word = 'lucıdez'
    tw = d.textlength(word, font=f)
    asc, desc = f.getmetrics()
    pad = int(size * 0.5)
    img = blank(tw + 2 * pad, asc + desc + pad)
    dr = ImageDraw.Draw(img)
    dr.text((pad, pad), word, font=f, fill=color)
    x0 = pad + d.textlength('luc', font=f)
    wi = d.textlength('ı', font=f)
    cx = x0 + wi / 2
    cy = pad + f.getbbox('ı')[1] - size * 0.2
    r = size * 0.11
    if dot:
        glow = blank(img.width, img.height)
        ImageDraw.Draw(glow).ellipse([cx - r * 2.2, cy - r * 2.2, cx + r * 2.2, cy + r * 2.2], fill=LUZ + (110,))
        glow = glow.filter(ImageFilter.GaussianBlur(r * 1.2))
        img = Image.alpha_composite(glow, img)
        ImageDraw.Draw(img).ellipse([cx - r, cy - r, cx + r, cy + r], fill=LUZ)
    return img


def headline(text, font, color, maxw, lh=1.16):
    d = ImageDraw.Draw(blank(1, 1))
    tokens, on = [], False
    for part in text.split('*'):
        for w in part.split():
            tokens.append((w, on))
        on = not on
    space = d.textlength(' ', font=font)
    lines, cur, curw = [], [], 0
    for w, g in tokens:
        ww = d.textlength(w, font=font)
        if cur and curw + space + ww > maxw:
            lines.append(cur)
            cur, curw = [], 0
        cur.append((w, g, ww))
        curw += (space if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    asc, desc = font.getmetrics()
    step = int((asc + desc) * lh)
    img = blank(maxw, step * len(lines) + desc)
    dr = ImageDraw.Draw(img)
    rects = []
    for i, ln in enumerate(lines):
        x, y = 0, i * step
        run = None
        for w, g, ww in ln:
            if g:
                if run is None:
                    run = [x - 10, y + asc * 0.18, x + ww + 10, y + asc + desc * 0.55]
                else:
                    run[2] = x + ww + 10
            elif run is not None:
                rects.append(run)
                run = None
            x += ww + space
        if run is not None:
            rects.append(run)
        x = 0
        for w, g, ww in ln:
            dr.text((x, y), w, font=font, fill=color)
            x += ww + space
    return img, rects


def tratar(img, tom):
    from PIL import ImageEnhance
    if tom == 'denuncia':
        img = ImageEnhance.Color(img).enhance(0.55)
        img = ImageEnhance.Contrast(img).enhance(1.25)
        img = ImageEnhance.Brightness(img).enhance(0.82)
    elif tom == 'seria':
        img = ImageEnhance.Color(img).enhance(0.85)
        img = ImageEnhance.Contrast(img).enhance(1.08)
    elif tom == 'positiva':
        img = ImageEnhance.Color(img).enhance(1.15)
        img = ImageEnhance.Brightness(img).enhance(1.03)
    return img


def montar_foto(foto, foto2=None, tom='seria'):
    if foto2:
        a = ImageOps.fit(Image.open(foto).convert('RGB'), (W // 2 - 3, FOTO_H), Image.LANCZOS, centering=(0.5, 0.35))
        b = ImageOps.fit(Image.open(foto2).convert('RGB'), (W // 2 - 3, FOTO_H), Image.LANCZOS, centering=(0.5, 0.35))
        ph = Image.new('RGB', (W, FOTO_H), PAPEL)
        ph.paste(a, (0, 0))
        ph.paste(b, (W // 2 + 3, 0))
    else:
        ph = ImageOps.fit(Image.open(foto).convert('RGB'), (W, FOTO_H), Image.LANCZOS, centering=(0.5, 0.35))
    return tratar(ph, tom)


def card(manchete, editoria, fonte, data, saida, foto=None, credito=None, foto2=None, tom='seria'):
    im = Image.new('RGBA', (W, H), PAPEL + (255,))
    d = ImageDraw.Draw(im)
    if foto:
        im.paste(montar_foto(foto, foto2, tom), (0, 0))
        shade = blank(W, 170)
        ds = ImageDraw.Draw(shade)
        for yy in range(170):
            ds.line([(0, yy), (W, yy)], fill=(14, 26, 43, int(140 * (1 - yy / 170) ** 1.6)))
        im.alpha_composite(shade, (0, 0))
    else:
        d.rectangle([0, 0, W, FOTO_H], fill=TINTA)
        lg = logo(230, (40, 58, 84), dot=True)
        im.alpha_composite(lg, ((W - lg.width) // 2, (FOTO_H - lg.height) // 2 - 10))
    small = logo(54, PAPEL)
    im.alpha_composite(small, (MX - 27, 60 - 27))
    hf = inter(26, semi=True)
    hw = d.textlength('@agencialucidez', font=hf)
    d.text((W - MX - hw, 62), '@agencialucidez', font=hf, fill=PAPEL if foto else (150, 160, 175))
    tg = tag(editoria.upper(), inter(26, bold=True), TINTA, LUZ)
    y = FOTO_H + 48
    im.alpha_composite(tg, (MX, y))
    y += tg.height + 30
    maxw = W - 2 * MX
    size = 66
    while True:
        img, rects = headline(manchete, lora(size), TINTA, maxw)
        if img.height <= 290 or size <= 50:
            break
        size -= 2
    hl = blank(W, H)
    dh = ImageDraw.Draw(hl)
    for (x0, y0, x1, y1) in rects:
        dh.rectangle([MX + x0, y + y0, MX + x1, y + y1], fill=LUZ)
    im.alpha_composite(hl)
    im.alpha_composite(img, (MX, y))
    y += img.height + 26
    d.rectangle([MX, y, W - MX, y + 2], fill=LINHA)
    y += 22
    f = text_block(f"Fonte: {fonte}  ·  {data}", inter(28, semi=True), GRAFITE, maxw)
    im.alpha_composite(f, (MX, y))
    y += f.height + 2
    if credito:
        c = text_block(credito, inter(22), GRAFITE, maxw)
        im.alpha_composite(c, (MX, y))
        y += c.height
    if y > H - 20:
        print('AVISO: card apertado, encurte a manchete')
    im.convert('RGB').save(saida, quality=92)
    print('ok', saida, 'fonte', size)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for k in ('manchete', 'editoria', 'fonte', 'data', 'saida'):
        p.add_argument('--' + k, required=True)
    p.add_argument('--foto')
    p.add_argument('--credito')
    p.add_argument('--foto2', help='segunda foto: o topo vira foto dividida ao meio')
    p.add_argument('--tom', default='seria', choices=['denuncia', 'seria', 'positiva'],
                   help='edição da foto: denuncia (escura, contraste alto), seria (sóbria), positiva (mais cor)')
    a = p.parse_args()
    card(a.manchete, a.editoria, a.fonte, a.data, a.saida, a.foto, a.credito, a.foto2, a.tom)
