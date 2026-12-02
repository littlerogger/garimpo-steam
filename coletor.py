"""Garimpo Steam: coleta os preços diários de jogos na Steam (Brasil),
guarda o histórico em CSV e atualiza o README com a tabela e o gráfico."""

import csv
import json
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).parent
ARQ_JOGOS = RAIZ / "jogos.json"
ARQ_HISTORICO = RAIZ / "data" / "precos.csv"
ARQ_GRAFICO = RAIZ / "assets" / "precos_hoje.png"
ARQ_README = RAIZ / "README.md"

API = "https://store.steampowered.com/api/appdetails?appids={ids}&cc=br&filters=price_overview"
CAMPOS = ["data", "appid", "jogo", "preco", "preco_original", "desconto"]
LOTE = 20  # quantos jogos por requisição


def hoje() -> str:
    return datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%Y-%m-%d")


def brl(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def buscar_precos(jogos: dict[str, str]) -> list[dict]:
    ids = list(jogos)
    linhas = []
    for i in range(0, len(ids), LOTE):
        lote = ids[i : i + LOTE]
        req = urllib.request.Request(
            API.format(ids=",".join(lote)),
            headers={"User-Agent": "garimpo-steam (github.com/littlerogger/garimpo-steam)"},
        )
        for tentativa in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    dados = json.load(resp)
                break
            except Exception as erro:  # rede instável: tenta de novo
                if tentativa == 2:
                    raise
                print(f"Falha ao buscar ({erro}), tentando de novo...")
                time.sleep(10)
        for appid in lote:
            item = dados.get(appid) or {}
            preco = (item.get("data") or {}).get("price_overview") if item.get("success") else None
            if not isinstance(preco, dict):
                print(f"Sem preço para {jogos[appid]} ({appid}), pulando.")
                continue
            linhas.append(
                {
                    "appid": appid,
                    "jogo": jogos[appid],
                    "preco": preco["final"] / 100,
                    "preco_original": preco["initial"] / 100,
                    "desconto": preco["discount_percent"],
                }
            )
    return linhas


def ler_historico() -> list[dict]:
    if not ARQ_HISTORICO.exists():
        return []
    with ARQ_HISTORICO.open(newline="", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    for l in linhas:
        l["preco"] = float(l["preco"])
        l["preco_original"] = float(l["preco_original"])
        l["desconto"] = int(l["desconto"])
    return linhas


def salvar_historico(linhas: list[dict]) -> None:
    ARQ_HISTORICO.parent.mkdir(exist_ok=True)
    with ARQ_HISTORICO.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        for l in sorted(linhas, key=lambda x: (x["data"], x["jogo"])):
            w.writerow({**l, "preco": f"{l['preco']:.2f}", "preco_original": f"{l['preco_original']:.2f}"})


def gerar_grafico(atuais: list[dict]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    itens = sorted(atuais, key=lambda x: x["preco"])
    nomes = [i["jogo"] for i in itens]
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(itens) + 1.2), dpi=120)
    ax.barh(nomes, [i["preco_original"] for i in itens], color="#c7d5e0", label="Preço cheio")
    ax.barh(nomes, [i["preco"] for i in itens], color="#1b6fa8", label="Preço hoje")
    for y, i in enumerate(itens):
        texto = brl(i["preco"]) + (f"  (-{i['desconto']}%)" if i["desconto"] else "")
        ax.text(i["preco_original"] + 3, y, texto, va="center", fontsize=8.5, color="#333")
    ax.set_xlim(0, max(i["preco_original"] for i in itens) * 1.35)
    ax.set_xlabel("R$")
    ax.set_title(f"Preços na Steam Brasil em {datetime.strptime(hoje(), '%Y-%m-%d'):%d/%m/%Y}", loc="left", fontsize=11)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    fig.tight_layout()
    ARQ_GRAFICO.parent.mkdir(exist_ok=True)
    fig.savefig(ARQ_GRAFICO)
    plt.close(fig)


def gerar_readme(historico: list[dict], atuais: list[dict]) -> None:
    data_hoje = hoje()
    dias = sorted({l["data"] for l in historico})
    linhas_tabela = []
    em_promocao = 0
    for a in sorted(atuais, key=lambda x: (-x["desconto"], x["preco"])):
        do_jogo = [l for l in historico if l["appid"] == a["appid"]]
        menor = min(l["preco"] for l in do_jogo)
        quando = min(l["data"] for l in do_jogo if l["preco"] == menor)
        selo = ""
        if a["desconto"] > 0:
            em_promocao += 1
            selo = "🔥 menor preço registrado" if a["preco"] <= menor else "🏷️ em promoção"
        link = f"https://store.steampowered.com/app/{a['appid']}"
        desconto = f"-{a['desconto']}%" if a["desconto"] else "—"
        data_menor = datetime.strptime(quando, "%Y-%m-%d").strftime("%d/%m/%Y")
        linhas_tabela.append(
            f"| [{a['jogo']}]({link}) | **{brl(a['preco'])}** | {brl(a['preco_original'])} | {desconto} "
            f"| {brl(menor)} ({data_menor}) | {selo} |"
        )

    inicio = datetime.strptime(dias[0], "%Y-%m-%d").strftime("%d/%m/%Y")
    atualizado = datetime.strptime(data_hoje, "%Y-%m-%d").strftime("%d/%m/%Y")
    readme = f"""# 🎮 Garimpo Steam

Monitor diário de preços de jogos na **Steam Brasil**. Todo dia um robô no GitHub Actions consulta a loja,
guarda o preço no histórico e avisa aqui quando um jogo chega ao **menor preço já registrado**.

**Última atualização:** {atualizado} · **Dias monitorados:** {len(dias)} (desde {inicio}) · **Em promoção hoje:** {em_promocao} de {len(atuais)}

![Preços de hoje](assets/precos_hoje.png)

## Preços de hoje

| Jogo | Hoje | Preço cheio | Desconto | Menor preço registrado | |
|---|---:|---:|---:|---:|---|
{chr(10).join(linhas_tabela)}

> O "menor preço registrado" conta a partir do início do monitoramento ({inicio}), não desde o lançamento do jogo.

## Como funciona

1. O workflow [`.github/workflows/coletar.yml`](.github/workflows/coletar.yml) roda todo dia às 9h (horário de Brasília).
2. O script [`coletor.py`](coletor.py) consulta a API pública da loja Steam com preços em reais.
3. Os preços vão para [`data/precos.csv`](data/precos.csv), que vira o histórico completo.
4. O README e o gráfico são gerados de novo e o resultado é salvo num commit.

## Quer monitorar outro jogo?

Adicione o ID do jogo e o nome em [`jogos.json`](jogos.json). O ID é o número que aparece na URL da loja:
`store.steampowered.com/app/`**`1091500`**`/Cyberpunk_2077`.

Para rodar localmente:

```bash
pip install matplotlib
python coletor.py
```
"""
    ARQ_README.write_text(readme, encoding="utf-8")


def main() -> int:
    jogos = json.loads(ARQ_JOGOS.read_text(encoding="utf-8"))
    data_hoje = hoje()
    novos = buscar_precos(jogos)
    if not novos:
        print("Nenhum preço retornado pela Steam, nada a fazer.")
        return 1
    for l in novos:
        l["data"] = data_hoje

    # Se rodar duas vezes no mesmo dia, a coleta mais recente substitui a anterior.
    historico = [l for l in ler_historico() if l["data"] != data_hoje] + novos
    salvar_historico(historico)
    gerar_grafico(novos)
    gerar_readme(historico, novos)
    print(f"{len(novos)} preços salvos para {data_hoje}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
