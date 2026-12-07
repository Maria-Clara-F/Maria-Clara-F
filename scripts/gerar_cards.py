"""Gera os cards de estatísticas do perfil (stats.svg e linguagens.svg).

Roda dentro da GitHub Action, usando o GITHUB_TOKEN da própria Action.
Só usa a biblioteca padrão do Python — nada para instalar.

Teste local sem internet:  python scripts/gerar_cards.py --demo
"""

import json
import os
import sys
import urllib.request
from html import escape

USUARIO = os.environ.get("GITHUB_USER", "Maria-Clara-F")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
PASTA_SAIDA = os.environ.get("OUTPUT_DIR", "assets")

# Paleta (rosa/roxo sobre fundo escuro — fica bem no tema claro e no escuro)
FUNDO = "#1e1b2e"
BORDA = "#3b3456"
TITULO = "#ff79c6"
TEXTO = "#e9e4ff"
SUAVE = "#a59bd1"
DESTAQUE = "#bd93f9"

CORES_LINGUAGENS = {
    "C": "#555555", "C++": "#f34b7d", "C#": "#178600", "Python": "#3572A5",
    "Java": "#b07219", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
    "HTML": "#e34c26", "CSS": "#663399", "ShaderLab": "#222c37",
    "HLSL": "#aace60", "Shell": "#89e051", "Jupyter Notebook": "#DA5B0B",
    "Makefile": "#427819", "TeX": "#3D6117", "GDScript": "#355570",
}


def api(caminho):
    req = urllib.request.Request(
        f"https://api.github.com/{caminho}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "gerar-cards-perfil",
            **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def coletar_dados():
    usuario = api(f"users/{USUARIO}")
    repos = api(f"users/{USUARIO}/repos?per_page=100&type=owner")
    proprios = [r for r in repos if not r["fork"] and r["name"].lower() != USUARIO.lower()]

    linguagens = {}
    for r in proprios:
        for nome, tamanho in api(f"repos/{USUARIO}/{r['name']}/languages").items():
            linguagens[nome] = linguagens.get(nome, 0) + tamanho

    try:
        commits = api(f"search/commits?q=author:{USUARIO}&per_page=1")["total_count"]
    except Exception:
        commits = None

    try:
        prs = api(f"search/issues?q=author:{USUARIO}+type:pr&per_page=1")["total_count"]
    except Exception:
        prs = None

    return {
        "repos": len(proprios),
        "estrelas": sum(r["stargazers_count"] for r in proprios),
        "seguidores": usuario.get("followers", 0),
        "commits": commits,
        "prs": prs,
        "linguagens": linguagens,
    }


def dados_demo():
    return {
        "repos": 4, "estrelas": 3, "seguidores": 7, "commits": 128, "prs": 5,
        "linguagens": {"C": 52000, "Python": 18000, "C#": 9000, "Makefile": 900},
    }


def moldura(largura, altura, titulo, conteudo):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}" role="img" aria-label="{escape(titulo)}">
  <style>
    .t {{ font: 600 18px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {TITULO}; }}
    .r {{ font: 400 14px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {TEXTO}; }}
    .v {{ font: 700 14px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {DESTAQUE}; }}
    .s {{ font: 400 12px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {SUAVE}; }}
    .l {{ opacity: 0; animation: aparecer .5s ease-out forwards; }}
    @keyframes aparecer {{ to {{ opacity: 1; }} }}
  </style>
  <rect x="0.5" y="0.5" width="{largura - 1}" height="{altura - 1}" rx="12" fill="{FUNDO}" stroke="{BORDA}"/>
  <text x="24" y="38" class="t">{escape(titulo)}</text>
{conteudo}
</svg>
"""


def card_stats(d):
    linhas = [
        ("📦", "Repositórios", d["repos"]),
        ("📝", "Commits", d["commits"]),
        ("🔀", "Pull requests", d["prs"]),
        ("⭐", "Estrelas", d["estrelas"]),
        ("👥", "Seguidores", d["seguidores"]),
    ]
    partes = []
    y = 72
    for i, (icone, rotulo, valor) in enumerate(linhas):
        texto_valor = "—" if valor is None else f"{valor:,}".replace(",", ".")
        partes.append(
            f'  <g class="l" style="animation-delay:{i * 120}ms">'
            f'<text x="24" y="{y}" class="r">{icone}  {rotulo}</text>'
            f'<text x="326" y="{y}" class="v" text-anchor="end">{texto_valor}</text></g>'
        )
        y += 26
    return moldura(350, 200, "📊 Minhas estatísticas", "\n".join(partes))


def card_linguagens(d, maximo=6):
    total = sum(d["linguagens"].values()) or 1
    top = sorted(d["linguagens"].items(), key=lambda x: -x[1])[:maximo]

    largura_barra = 302
    partes = [f'  <clipPath id="b"><rect x="24" y="56" width="{largura_barra}" height="10" rx="5"/></clipPath>',
              '  <g clip-path="url(#b)">']
    x = 24.0
    soma_top = sum(t for _, t in top) or 1
    for nome, tam in top:
        w = largura_barra * tam / soma_top
        partes.append(f'    <rect x="{x:.2f}" y="56" width="{w + 0.5:.2f}" height="10" fill="{CORES_LINGUAGENS.get(nome, DESTAQUE)}"/>')
        x += w
    partes.append("  </g>")

    if not top:
        partes.append(f'  <text x="24" y="100" class="s">Ainda sem código público 🌱</text>')

    for i, (nome, tam) in enumerate(top):
        col, lin = i % 2, i // 2
        cx, cy = 24 + col * 156, 96 + lin * 26
        cor = CORES_LINGUAGENS.get(nome, DESTAQUE)
        pct = 100 * tam / total
        partes.append(
            f'  <g class="l" style="animation-delay:{i * 120}ms">'
            f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{cor}"/>'
            f'<text x="{cx + 16}" y="{cy}" class="r">{escape(nome)}</text>'
            f'<text x="{cx + 146}" y="{cy}" class="s" text-anchor="end">{pct:.1f}%</text></g>'
        )
    return moldura(350, 200, "💻 Linguagens mais usadas", "\n".join(partes))


def main():
    d = dados_demo() if "--demo" in sys.argv else coletar_dados()
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    with open(os.path.join(PASTA_SAIDA, "stats.svg"), "w", encoding="utf-8") as f:
        f.write(card_stats(d))
    with open(os.path.join(PASTA_SAIDA, "linguagens.svg"), "w", encoding="utf-8") as f:
        f.write(card_linguagens(d))
    print("Cards gerados:", json.dumps({k: v for k, v in d.items() if k != "linguagens"}))


if __name__ == "__main__":
    main()
