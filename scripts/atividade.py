"""Desenha o gráfico de atividade do perfil em SVG, só com a biblioteca padrão.

Uso: GITHUB_TOKEN=... python scripts/atividade.py <usuario> <saida.svg>
"""
import json
import os
import sys
import urllib.request
from datetime import date

MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
CONSULTA = """query($u:String!){user(login:$u){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def buscar(usuario):
    corpo = json.dumps({"query": CONSULTA, "variables": {"u": usuario}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", corpo, {
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "perfil-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        resposta = json.load(r)
    if resposta.get("errors"):
        raise SystemExit(resposta["errors"])
    return resposta["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def desenhar(cal):
    semanas = [s["contributionDays"] for s in cal["weeks"]]
    valores = [sum(d["contributionCount"] for d in s) for s in semanas]
    dias = [d for s in semanas for d in s]
    ativos = sum(d["contributionCount"] > 0 for d in dias)
    por_mes = {}
    for d in dias:
        por_mes[d["date"][:7]] = por_mes.get(d["date"][:7], 0) + d["contributionCount"]
    melhor = max(por_mes, key=por_mes.get)

    x0, x1, y0, y1 = 70, 1150, 290, 130
    topo = max(valores + [1])
    px = [x0 + i * (x1 - x0) / (len(valores) - 1) for i in range(len(valores))]
    py = [y0 - v / topo * (y0 - y1) for v in valores]
    linha = f"M{px[0]:.1f} {py[0]:.1f}"
    for i in range(1, len(px)):                    # curva suave sem passar dos pontos
        m = (px[i - 1] + px[i]) / 2
        linha += f"C{m:.1f} {py[i-1]:.1f} {m:.1f} {py[i]:.1f} {px[i]:.1f} {py[i]:.1f}"

    grade = "".join(
        f'<path d="M{x0} {y:.0f}H{x1}" stroke="#263241"/><text x="{x0-14}" y="{y+5:.0f}" text-anchor="end">{v}</text>'
        for v, y in ((0, y0), (round(topo / 2), y0 - round(topo / 2) / topo * (y0 - y1)), (topo, y1)))
    rotulos, ultimo, ultimo_x = "", None, -99
    for s, x in zip(semanas, px):
        mes = date.fromisoformat(s[0]["date"]).month
        if mes != ultimo and x - ultimo_x > 50:
            rotulos += f'<text x="{x:.0f}" y="318" text-anchor="middle">{MESES[mes-1]}</text>'
            ultimo_x = x
        ultimo = mes
    pontos = "".join(f'<circle class="p" style="animation-delay:{.5+i*.04:.2f}s" cx="{x:.1f}" cy="{y:.1f}" r="4"/>'
                     for i, (x, y, v) in enumerate(zip(px, py, valores)) if v)
    n_mes = f"{MESES[int(melhor[5:])-1]}/{melhor[:4]}"
    cartoes = "".join(
        f'<text x="{x}" y="62" font-size="34" font-weight="700" fill="{c}">{v}</text><text x="{x}" y="88" font-size="16">{t}</text>'
        for x, v, t, c in ((70, cal["totalContributions"], "contribuições em 12 meses", "#b6a0f7"),
                           (400, ativos, "dias com atividade", "#9bd7d1"),
                           (690, n_mes, f"mês mais ativo, com {por_mes[melhor]}", "#f0f0e9")))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 340" role="img" aria-label="{cal['totalContributions']} contribuições no GitHub em 12 meses, por semana">
<style>text{{font-family:'Segoe UI',-apple-system,Helvetica,Arial,sans-serif}}
.l{{stroke-dasharray:100;animation:l 3s ease-out both}}@keyframes l{{from{{stroke-dashoffset:100}}to{{stroke-dashoffset:0}}}}
.a{{animation:a 1.5s 1.8s both}}@keyframes a{{from{{opacity:0}}to{{opacity:1}}}}
.p{{animation:a .4s both}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="#b6a0f7" stop-opacity=".45"/><stop offset="1" stop-color="#b6a0f7" stop-opacity="0"/></linearGradient></defs>
<rect x="1" y="1" width="1198" height="338" rx="14" fill="#0f1620" stroke="#303b48" stroke-width="2"/>
<g font-size="14" fill="#a7b1bd">{cartoes}{grade}{rotulos}</g>
<path class="a" d="{linha}L{x1} {y0}L{x0} {y0}Z" fill="url(#g)"/>
<path class="l" pathLength="100" d="{linha}" fill="none" stroke="#b6a0f7" stroke-width="3.5" stroke-linejoin="round"/>
<g fill="#9bd7d1">{pontos}</g>
</svg>"""


if __name__ == "__main__":
    usuario, saida = sys.argv[1:3]
    with open(saida, "w", encoding="utf-8") as f:
        f.write(desenhar(buscar(usuario)))
