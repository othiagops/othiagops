#!/usr/bin/env python3
"""Gera as imagens do README do perfil (banner, botões, ferramentas e capas).

Uso: python3 tools/gerar.py CAMINHO_DO_REPO_DO_SITE
(o repo othiagops.github.io clonado ao lado; fontes e fotos vêm de lá)

Todo texto vira contorno (path) para aparecer igual em qualquer tela,
sem depender de fonte instalada. Precisa de: fonttools brotli uharfbuzz pillow.
"""
import json, os, sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from PIL import Image

SITE = sys.argv[1] if len(sys.argv) > 1 else "../othiagops.github.io"
AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, "..", "assets")
os.makedirs(os.path.join(OUT, "projetos"), exist_ok=True)

AZUL, AZUL_CLARO = "#0051ba", "#2f7bff"
SIMBOLO = ("M587.661 290.986C398.721 290.988 210.293 290.977 21.864 291.047C15.469 291.049 10.08 289.676 6.472 283.987C0 273.78 6.367 260.74 18.407 259.626C20.266 259.453 22.152 259.547 24.026 259.547C120.114 259.547 216.203 259.549 312.292 259.553C319.379 259.553 319.416 259.556 319.419 252.555C319.435 220.696 319.361 188.836 319.498 156.978C319.52 152.052 317.979 149.394 313.076 147.567C221.037 113.284 129.067 78.813 37.084 44.379C31.186 42.171 25.283 39.974 19.398 37.729C10.109 34.186 5.945 26.418 3.931 17.539C2.359 10.612 8.228 2.928 15.429 0.959C18.934 0 22.503 0.053 26.082 0.053C242.962 0.048 459.843 0.046 676.724 0.004C684.797 0.003 692.209 1.124 695.984 9.483C700.732 19.995 696.477 29.691 685.105 34.035C638.351 51.895 591.567 69.673 544.79 87.471C495.469 106.236 446.144 124.989 396.825 143.758C396.528 143.871 396.286 144.129 395.721 144.53C397.103 146.251 399.193 146.552 400.961 147.217C446.535 164.347 492.125 181.438 537.721 198.513C586.666 216.842 635.61 235.173 684.582 253.43C690.072 255.476 694.535 258.503 697.34 263.772C704.065 276.405 695.515 290.938 681.196 290.966C650.188 291.027 619.18 290.985 587.661 290.986ZM350.843 198.044C350.847 215.928 350.852 233.812 350.855 251.696C350.857 259.535 350.856 259.549 358.498 259.55C439.401 259.555 520.304 259.555 601.207 259.557C603.873 259.557 606.539 259.557 609.205 259.557C609.267 259.244 609.33 258.932 609.392 258.619C523.516 226.474 437.64 194.328 350.844 161.838C350.844 174.294 350.844 185.658 350.843 198.044ZM357.867 124.598C437.128 94.363 516.389 64.127 596.038 33.744C594.017 31.654 592.212 32.241 590.607 32.24C512.589 32.191 434.57 32.212 356.552 32.075C352.044 32.067 350.738 33.431 350.766 37.902C350.944 65.838 350.845 93.775 350.875 121.712C350.877 123.166 350.369 124.803 351.798 126.07C353.726 126.405 355.378 125.401 357.867 124.598ZM184.589 66.354C229.008 82.985 273.427 99.616 317.79 116.226C319.751 113.673 319.41 111.232 319.412 108.891C319.43 86.068 319.425 63.245 319.421 40.422C319.42 32.209 319.401 32.176 311.184 32.175C241.353 32.171 171.521 32.176 101.689 32.178C99.776 32.178 97.863 32.178 95.95 32.178C95.936 32.509 95.923 32.841 95.909 33.172C125.219 44.146 154.528 55.12 184.589 66.354Z")
# o mesmo traço da entrada do site: o símbolo é desenhado por uma linha
TRACO = ('<path class="ziz" d="M17 275.3L686 275.3L351 145L686 18L18 16L319 133" fill="none" stroke="#fff" '
         'stroke-width="44" stroke-linecap="round" stroke-linejoin="round"/>'
         '<path class="haste" d="M335.1 8L335.1 283" fill="none" stroke="#fff" stroke-width="36"/>')


class Fonte:
    def __init__(self, arq, wght=None):
        self.tt = TTFont(arq)
        self.upm = self.tt["head"].unitsPerEm
        loc = {"wght": wght} if wght else None
        self.gs = self.tt.getGlyphSet(location=loc) if loc else self.tt.getGlyphSet()
        self.ordem = self.tt.getGlyphOrder()
        self.tt.flavor = None
        import io
        b = io.BytesIO(); self.tt.save(b)
        self.hbf = hb.Font(hb.Face(hb.Blob(b.getvalue())))
        if wght:
            self.hbf.set_variations({"wght": wght})

    def medir(self, texto, tam, espaco=0):
        buf = hb.Buffer(); buf.add_str(texto); buf.guess_segment_properties()
        hb.shape(self.hbf, buf, {"kern": True, "liga": True})
        e = tam / self.upm
        return buf, e, sum(p.x_advance for p in buf.glyph_positions) * e + espaco * tam * (len(buf.glyph_infos) - 1)

    def path(self, texto, x, y, tam, espaco=0):
        """Devolve (d, largura) do texto com a linha de base em y."""
        buf, e, larg = self.medir(texto, tam, espaco)
        partes, cx = [], x
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            nome = self.ordem[info.codepoint]
            pen = SVGPathPen(self.gs, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
            tp = TransformPen(pen, (e, 0, 0, -e, cx + pos.x_offset * e, y - pos.y_offset * e))
            self.gs[nome].draw(tp)
            d = pen.getCommands()
            if d:
                partes.append(d)
            cx += pos.x_advance * e + espaco * tam
        return " ".join(partes), larg


F = os.path.join(SITE, "fonts")
KANIT_B = Fonte(os.path.join(F, "Kanit-Bold.woff2"))
KANIT_M = Fonte(os.path.join(F, "Kanit-Medium.woff2"))
INTER = Fonte(os.path.join(F, "Inter-Variable.woff2"), wght=450)
INTER_M = Fonte(os.path.join(F, "Inter-Variable.woff2"), wght=560)


def r(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def salvar(nome, svg):
    with open(os.path.join(OUT, nome), "w", encoding="utf-8") as f:
        f.write(svg)


# ---------- Banner (claro e escuro) ----------
# logo oficial (símbolo + "othiagops") e, embaixo, as áreas de atuação
import re as _re
_LOGO = open(os.path.join(SITE, "img", "othiagops-completa-azul-branco.svg"), encoding="utf-8").read()
PALAVRA = _re.findall(r'<path fill="#ffffff" d="([^"]+)"', _LOGO)[0]
LOGO_W, LOGO_H = 735.09, 89.87
# pedido dele: símbolo menor que no logo oficial, da cor do texto, com a base na linha de base da palavra
BASE = 72.0                  # linha de base de "othiagops" no logo (de 0 ao pé das letras)
SIMB_H = 56.0                # altura do símbolo
SIMB_ESC = SIMB_H / 291.05
SIMB_W = 704.07 * SIMB_ESC
GAP = 26.0
DESLOCA = SIMB_W + GAP - 239.23  # a palavra começa em x=239.23 no logo


def banner(tema):
    W, H = 1280, 360
    escuro = tema == "escuro"
    fundo = "#000" if escuro else "#fff"
    borda = "#191919" if escuro else "#e7e9ec"
    texto = "#fff" if escuro else "#000"
    suave = "#b3b3b3" if escuro else "#565b63"
    destaque = AZUL_CLARO if escuro else AZUL

    k = 0.98                       # escala do logo
    lw, lh = (LOGO_W + DESLOCA) * k, LOGO_H * k
    tam = 38                       # termos
    gap = 52
    x0 = (W - lw) / 2
    topo = (H - (lh + gap + tam * 0.72)) / 2
    base_termos = topo + lh + gap + tam * 0.72

    partes = ["Branding", "Eventos", "IA", "Design"]
    cx, linha, pontos = x0 + 4, [], []
    for i, p in enumerate(partes):
        d, w = KANIT_M.path(p, cx, base_termos, tam)
        linha.append(d); cx += w
        if i < len(partes) - 1:
            cx += 17
            pontos.append(f'<circle cx="{r(cx + 4.5)}" cy="{r(base_termos - tam * 0.36)}" r="4.5" fill="{destaque}"/>')
            cx += 9 + 17

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">othiagops. Branding, eventos, IA e design.</title>
<style>
.ziz{{stroke-dasharray:2600 2600;animation:traca 1.5s cubic-bezier(.65,0,.35,1) .2s both}}
.haste{{stroke-dasharray:300 300;animation:traca2 .5s cubic-bezier(.65,0,.35,1) 1.55s both}}
@keyframes traca{{from{{stroke-dashoffset:2600}}to{{stroke-dashoffset:0}}}}
@keyframes traca2{{from{{stroke-dashoffset:300}}to{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion:reduce){{.ziz,.haste{{animation:none}}}}
</style>
<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="28"/></clipPath>
<mask id="m" maskUnits="userSpaceOnUse" x="-40" y="-40" width="790" height="380">{TRACO}</mask></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{fundo}"/>
<g transform="translate({r(x0)} {r(topo)}) scale({k})">
<g transform="translate(0 {r(BASE - SIMB_H)}) scale({SIMB_ESC:.5f})"><path mask="url(#m)" fill="{texto}" d="{SIMBOLO}"/></g>
<path fill="{texto}" transform="translate({r(DESLOCA)} 0)" d="{PALAVRA}"/>
</g>
<path fill="{suave}" d="{' '.join(linha)}"/>
{''.join(pontos)}
</g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="27.5" fill="none" stroke="{borda}"/>
</svg>
'''


salvar("banner-escuro.svg", banner("escuro"))
salvar("banner-claro.svg", banner("claro"))

# ---------- Botões de contato (azul, funcionam no tema claro e no escuro) ----------
ICO = json.load(open(os.path.join(AQUI, "icones.json")))


def botao(arq, rotulo, icone, cor=AZUL, cor_txt="#fff", borda=None):
    tam, h, pad, gap, isz = 17, 44, 20, 10, 20
    _, _, w_txt = KANIT_M.medir(rotulo, tam)
    W = pad + isz + gap + w_txt + pad
    d, _ = KANIT_M.path(rotulo, pad + isz + gap, 28.5, tam)
    ie = isz / 24
    b = f' stroke="{borda}"' if borda else ""
    M = 6  # margem transparente: espaço entre botões quando quebram linha no celular
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{r(W+2*M)}" height="{h+2*M}" viewBox="{-M} {-M} {r(W+2*M)} {h+2*M}" role="img" aria-label="{rotulo}">
<rect x=".5" y=".5" width="{r(W-1)}" height="{h-1}" rx="{(h-1)/2}" fill="{cor}"{b}/>
<g transform="translate({pad} {(h-isz)/2}) scale({ie})"><path fill="{cor_txt}" d="{ICO[icone]}"/></g>
<path fill="{cor_txt}" d="{d}"/>
</svg>
'''
    salvar(arq, svg)


botao("btn-portfolio.svg", "Portfólio", "arrow-right-up-line")
botao("btn-curriculo.svg", "Currículo", "file-download-line")
botao("btn-linkedin.svg", "LinkedIn", "linkedin-box-line")
botao("btn-instagram.svg", "Instagram", "instagram-line")

# ---------- Ferramentas (pílula preta com ponto azul) ----------
def pilula(arq, rotulo):
    tam, h, pad = 16, 40, 18
    _, _, w_txt = INTER_M.medir(rotulo, tam)
    W = pad + 8 + 10 + w_txt + pad
    d, _ = INTER_M.path(rotulo, pad + 18, 25.6, tam)
    M = 5
    salvar(arq, f'''<svg xmlns="http://www.w3.org/2000/svg" width="{r(W+2*M)}" height="{h+2*M}" viewBox="{-M} {-M} {r(W+2*M)} {h+2*M}" role="img" aria-label="{rotulo}">
<rect x=".5" y=".5" width="{r(W-1)}" height="{h-1}" rx="{(h-1)/2}" fill="#111" stroke="#2a2a2a"/>
<circle cx="{pad+4}" cy="20" r="4" fill="{AZUL_CLARO}"/>
<path fill="#fff" d="{d}"/>
</svg>
''')


for nome in ["Figma", "Canva", "Adobe Suite", "Claude"]:
    pilula(f"ferramenta-{nome.lower().replace(' ', '-')}.svg", nome)

# ---------- Capas dos projetos (16:10, mesmas fotos do site) ----------
CAPAS = {
    "eurecar": ("eurecar-tcc-24", .5),
    "nova8e10": ("nova8e10-video", .5),
    "motions-nova8": ("motions-nova8-capa", None),  # None = inteira, sem cortar
    "mind-the-sec-2026": ("mts26-estande", .5),
    "cypher-wrld": ("cypher-painel", .5),
    "evento-de-canais-2026": ("canais26-trofeus", .5),
}
for slug, (arq, fy) in CAPAS.items():
    im = Image.open(os.path.join(SITE, "img", "p", arq + ".jpg")).convert("RGB")
    w, h = im.size
    alvo = 16 / 10
    if fy is None:  # cabe inteira, com a cor do fundo da própria arte em cima e embaixo
        nh = round(w / alvo); tela = Image.new("RGB", (w, nh), im.getpixel((4, 4)))
        tela.paste(im, (0, (nh - h) // 2)); im = tela
    elif w / h > alvo:
        nw = round(h * alvo); x = (w - nw) // 2; im = im.crop((x, 0, x + nw, h))
    else:
        nh = round(w / alvo); y = round((h - nh) * fy); im = im.crop((0, y, w, y + nh))
    im = im.resize((960, 600), Image.LANCZOS)
    im.save(os.path.join(OUT, "projetos", slug + ".jpg"), quality=82, optimize=True, progressive=True)

print("ok")
