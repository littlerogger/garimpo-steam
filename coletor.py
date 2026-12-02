"""Garimpo Steam: todo dia busca os jogos mais vendidos da Steam Brasil,
coleta os preços, guarda o histórico em CSV e atualiza o README com a tabela e o gráfico.

Todo jogo que já apareceu entre os mais vendidos entra em jogos.json e continua
sendo acompanhado, para que o histórico de preço não tenha buracos."""

import csv
import json
import re
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).parent
ARQ_JOGOS = RAIZ / "jogos.json"
ARQ_HISTORICO = RAIZ / "data" / "precos.csv"
ARQ_RANKING = RAIZ / "data" / "mais_vendidos.csv"
ARQ_GRAFICO = RAIZ / "assets" / "precos_hoje.png"
ARQ_README = RAIZ / "README.md"

API = "https://store.steampowered.com/api/appdetails?appids={ids}&cc=br&filters=price_overview"
API_MAIS_VENDIDOS = (
    "https://store.steampowered.com/search/results/"
    "?filter=topsellers&cc=br&category1=998&json=1&count={n}"
)
CAMPOS = ["data", "appid", "jogo", "preco", "preco_original", "desconto"]
CAMPOS_RANKING = ["data", "posicao", "appid", "jogo"]
LOTE = 20  # quantos jogos por requisição
TOP_N = 20  # quantos jogos pagos entram no ranking do dia
AGENTE = {"User-Agent": "garimpo-steam (github.com/littlerogger/garimpo-steam)"}


def baixar_json(url: str):
    req = urllib.request.Request(url, headers=AGENTE)
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except Exception as erro:  # rede instável: tenta de novo
            if tentativa == 2:
                raise
            print(f"Falha ao buscar ({erro}), tentando de novo...")
            time.sleep(10)


def buscar_mais_vendidos(n: int = 50) -> list[tuple[str, str]]:
    """Lista (appid, nome) dos jogos mais vendidos hoje, em ordem, sem repetição."""
    dados = baixar_json(API_MAIS_VENDIDOS.format(n=n))
    vistos, lista = set(), []
    for item in dados.get("items", []):
        achou = re.search(r"/apps/(\d+)/", item.get("logo", ""))
        if not achou or achou.group(1) in vistos:
            continue
        vistos.add(achou.group(1))
        lista.append((achou.group(1), item["name"].replace("™", "").replace("®", "").strip()))
    return lista


def hoje() -> str:
    return datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%Y-%m-%d")


def brl(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def buscar_precos(jogos: dict[str, str]) -> list[dict]:
    ids = list(jogos)
    linhas = []
    for i in range(0, len(ids), LOTE):
        lote = ids[i : i + LOTE]
        dados = baixar_json(API.format(ids=",".join(lote))) or {}
        for appid in lote:
            item = dados.get(appid) or {}
            preco = (item.get("data") or {}).get("price_overview") if item.get("success") else None
            if not isinstance(preco, dict):
                # jogos gratuitos (ou fora de venda) não têm preço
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


def salvar_ranking(data: str, ranking: list[dict]) -> None:
    linhas = []
    if ARQ_RANKING.exists():
        with ARQ_RANKING.open(newline="", encoding="utf-8") as f:
            linhas = [l for l in csv.DictReader(f) if l["data"] != data]
    linhas += [
        {"data": data, "posicao": pos, "appid": r["appid"], "jogo": r["jogo"]}
        for pos, r in enumerate(ranking, start=1)
    ]
    with ARQ_RANKING.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_RANKING)
        w.writeheader()
        w.writerows(sorted(linhas, key=lambda x: (x["data"], int(x["posicao"]))))


def gerar_grafico(ranking: list[dict]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    itens = list(reversed(ranking))  # o 1º lugar fica no topo do gráfico
    nomes = [f"{len(ranking) - y}º  {i['jogo']}" for y, i in enumerate(itens)]
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(itens) + 1.2), dpi=120)
    ax.barh(nomes, [i["preco_original"] for i in itens], color="#c7d5e0", label="Preço cheio")
    ax.barh(nomes, [i["preco"] for i in itens], color="#1b6fa8", label="Preço hoje")
    for y, i in enumerate(itens):
        texto = brl(i["preco"]) + (f"  (-{i['desconto']}%)" if i["desconto"] else "")
        ax.text(i["preco_original"] + 3, y, texto, va="center", fontsize=8.5, color="#333")
    ax.set_xlim(0, max(i["preco_original"] for i in itens) * 1.35)
    ax.set_xlabel("R$")
    data_fmt = datetime.strptime(hoje(), "%Y-%m-%d").strftime("%d/%m/%Y")
    ax.set_title(f"Mais vendidos na Steam Brasil em {data_fmt}", loc="left", fontsize=11)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    fig.tight_layout()
    ARQ_GRAFICO.parent.mkdir(exist_ok=True)
    fig.savefig(ARQ_GRAFICO)
    plt.close(fig)


def posicoes_de_ontem(data_hoje: str) -> dict[str, int]:
    """Posição de cada jogo no último ranking anterior a hoje."""
    if not ARQ_RANKING.exists():
        return {}
    with ARQ_RANKING.open(newline="", encoding="utf-8") as f:
        linhas = [l for l in csv.DictReader(f) if l["data"] < data_hoje]
    if not linhas:
        return {}
    ultima = max(l["data"] for l in linhas)
    return {l["appid"]: int(l["posicao"]) for l in linhas if l["data"] == ultima}


def info_menor_preco(historico: list[dict], jogo: dict) -> tuple[float, str, str]:
    do_jogo = [l for l in historico if l["appid"] == jogo["appid"]]
    menor = min(l["preco"] for l in do_jogo)
    quando = min(l["data"] for l in do_jogo if l["preco"] == menor)
    selo = ""
    if jogo["desconto"] > 0:
        selo = "🔥 menor preço registrado" if jogo["preco"] <= menor else "🏷️ em promoção"
    return menor, datetime.strptime(quando, "%Y-%m-%d").strftime("%d/%m/%Y"), selo


def gerar_readme(historico: list[dict], ranking: list[dict], outros: list[dict], ontem: dict[str, int]) -> None:
    data_hoje = hoje()
    dias = sorted({l["data"] for l in historico})

    linhas_top = []
    for pos, j in enumerate(ranking, start=1):
        menor, data_menor, selo = info_menor_preco(historico, j)
        antes = ontem.get(j["appid"])
        if not ontem:
            mov = ""
        elif antes is None:
            mov = "🆕"
        elif antes > pos:
            mov = f"▲{antes - pos}"
        elif antes < pos:
            mov = f"▼{pos - antes}"
        else:
            mov = "="
        desconto = f"-{j['desconto']}%" if j["desconto"] else "—"
        link = f"https://store.steampowered.com/app/{j['appid']}"
        linhas_top.append(
            f"| {pos} | {mov} | [{j['jogo']}]({link}) | **{brl(j['preco'])}** | {brl(j['preco_original'])} "
            f"| {desconto} | {brl(menor)} ({data_menor}) | {selo} |"
        )

    linhas_outros = []
    for j in sorted(outros, key=lambda x: (-x["desconto"], x["jogo"])):
        menor, data_menor, selo = info_menor_preco(historico, j)
        desconto = f"-{j['desconto']}%" if j["desconto"] else "—"
        link = f"https://store.steampowered.com/app/{j['appid']}"
        linhas_outros.append(
            f"| [{j['jogo']}]({link}) | **{brl(j['preco'])}** | {brl(j['preco_original'])} "
            f"| {desconto} | {brl(menor)} ({data_menor}) | {selo} |"
        )

    em_promocao = sum(1 for j in ranking if j["desconto"] > 0)
    inicio = datetime.strptime(dias[0], "%Y-%m-%d").strftime("%d/%m/%Y")
    atualizado = datetime.strptime(data_hoje, "%Y-%m-%d").strftime("%d/%m/%Y")
    secao_outros = ""
    if linhas_outros:
        secao_outros = f"""
<details>
<summary><b>Outros {len(outros)} jogos acompanhados</b> (fora do top {len(ranking)} hoje)</summary>

| Jogo | Hoje | Preço cheio | Desconto | Menor preço registrado | |
|---|---:|---:|---:|---:|---|
{chr(10).join(linhas_outros)}

</details>
"""

    readme = f"""# 🎮 Garimpo Steam

Monitor diário dos **jogos mais vendidos na Steam Brasil**. Todo dia um robô no GitHub Actions pega o ranking
da loja, registra o preço de cada jogo e avisa aqui quando algum chega ao **menor preço já registrado**.

**Última atualização:** {atualizado} · **Dias monitorados:** {len(dias)} (desde {inicio}) · **Em promoção no top {len(ranking)}:** {em_promocao}

![Mais vendidos de hoje](assets/precos_hoje.png)

## Top {len(ranking)} mais vendidos hoje

| # | | Jogo | Hoje | Preço cheio | Desconto | Menor preço registrado | |
|---:|:--:|---|---:|---:|---:|---:|---|
{chr(10).join(linhas_top)}

> Só entram jogos pagos (os gratuitos não têm preço para garimpar). A coluna ▲▼ compara com o ranking anterior
> e 🆕 marca quem acabou de entrar. O "menor preço registrado" conta a partir do dia em que o jogo passou a ser
> acompanhado, não desde o lançamento.
{secao_outros}
## Como funciona

1. O workflow [`.github/workflows/coletar.yml`](.github/workflows/coletar.yml) roda todo dia às 9h17 (horário de Brasília).
2. O script [`coletor.py`](coletor.py) busca os jogos mais vendidos da Steam Brasil e os preços em reais.
3. Todo jogo que entra no ranking vai para [`jogos.json`](jogos.json) e continua sendo acompanhado mesmo depois de sair,
   para o histórico não ter buracos.
4. Os preços vão para [`data/precos.csv`](data/precos.csv) e o ranking de cada dia para
   [`data/mais_vendidos.csv`](data/mais_vendidos.csv).
5. O README e o gráfico são gerados de novo e o resultado é salvo num commit.

Para acompanhar um jogo específico, mesmo fora do ranking, adicione o ID e o nome em [`jogos.json`](jogos.json).
O ID é o número na URL da loja: `store.steampowered.com/app/`**`1091500`**`/Cyberpunk_2077`.

Para rodar localmente:

```bash
pip install matplotlib
python coletor.py
```
"""
    ARQ_README.write_text(readme, encoding="utf-8")


def main() -> int:
    data_hoje = hoje()
    jogos = json.loads(ARQ_JOGOS.read_text(encoding="utf-8"))

    mais_vendidos = buscar_mais_vendidos()
    if not mais_vendidos:
        print("A Steam não retornou o ranking de mais vendidos.")
        return 1
    for appid, nome in mais_vendidos:
        jogos.setdefault(appid, nome)

    precos = {p["appid"]: p for p in buscar_precos(jogos)}
    if not precos:
        print("Nenhum preço retornado pela Steam, nada a fazer.")
        return 1

    # Ranking do dia: os N primeiros jogos pagos, na ordem da loja.
    ranking = [precos[a] for a, _ in mais_vendidos if a in precos][:TOP_N]
    ids_ranking = {j["appid"] for j in ranking}

    # Só guarda em jogos.json quem é pago: gratuitos não teriam preço para acompanhar.
    jogos = {a: n for a, n in jogos.items() if a in precos}
    ARQ_JOGOS.write_text(json.dumps(jogos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    novos = list(precos.values())
    for l in novos:
        l["data"] = data_hoje
    # Se rodar duas vezes no mesmo dia, a coleta mais recente substitui a anterior.
    historico = [l for l in ler_historico() if l["data"] != data_hoje] + novos
    salvar_historico(historico)

    ontem = posicoes_de_ontem(data_hoje)
    salvar_ranking(data_hoje, ranking)
    outros = [p for a, p in precos.items() if a not in ids_ranking]
    gerar_grafico(ranking)
    gerar_readme(historico, ranking, outros, ontem)
    print(f"Ranking com {len(ranking)} jogos; {len(novos)} preços salvos para {data_hoje}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
