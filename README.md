# 🎮 Garimpo Steam

Monitor diário de preços de jogos na **Steam Brasil**. Todo dia um robô no GitHub Actions consulta a loja,
guarda o preço no histórico e avisa aqui quando um jogo chega ao **menor preço já registrado**.

**Última atualização:** 02/12/2026 · **Dias monitorados:** 1 (desde 02/12/2026) · **Em promoção hoje:** 5 de 15

![Preços de hoje](assets/precos_hoje.png)

## Preços de hoje

| Jogo | Hoje | Preço cheio | Desconto | Menor preço registrado | |
|---|---:|---:|---:|---:|---|
| [Hogwarts Legacy](https://store.steampowered.com/app/990080) | **R$ 24,99** | R$ 249,99 | -90% | R$ 24,99 (02/12/2026) | 🔥 menor preço registrado |
| [Red Dead Redemption 2](https://store.steampowered.com/app/1174180) | **R$ 74,97** | R$ 299,90 | -75% | R$ 74,97 (02/12/2026) | 🔥 menor preço registrado |
| [Cyberpunk 2077](https://store.steampowered.com/app/1091500) | **R$ 59,97** | R$ 199,90 | -70% | R$ 59,97 (02/12/2026) | 🔥 menor preço registrado |
| [The Witcher 3: Wild Hunt](https://store.steampowered.com/app/292030) | **R$ 63,99** | R$ 159,99 | -60% | R$ 63,99 (02/12/2026) | 🔥 menor preço registrado |
| [Forza Horizon 5](https://store.steampowered.com/app/1551360) | **R$ 99,60** | R$ 249,00 | -60% | R$ 99,60 (02/12/2026) | 🔥 menor preço registrado |
| [Stardew Valley](https://store.steampowered.com/app/413150) | **R$ 24,99** | R$ 24,99 | — | R$ 24,99 (02/12/2026) |  |
| [Terraria](https://store.steampowered.com/app/105600) | **R$ 32,99** | R$ 32,99 | — | R$ 32,99 (02/12/2026) |  |
| [Hollow Knight](https://store.steampowered.com/app/367520) | **R$ 46,99** | R$ 46,99 | — | R$ 46,99 (02/12/2026) |  |
| [Hollow Knight: Silksong](https://store.steampowered.com/app/1030300) | **R$ 59,99** | R$ 59,99 | — | R$ 59,99 (02/12/2026) |  |
| [Hades II](https://store.steampowered.com/app/1145350) | **R$ 88,99** | R$ 88,99 | — | R$ 88,99 (02/12/2026) |  |
| [Resident Evil 4](https://store.steampowered.com/app/2050650) | **R$ 169,00** | R$ 169,00 | — | R$ 169,00 (02/12/2026) |  |
| [Baldur's Gate 3](https://store.steampowered.com/app/1086940) | **R$ 199,99** | R$ 199,99 | — | R$ 199,99 (02/12/2026) |  |
| [Black Myth: Wukong](https://store.steampowered.com/app/2358720) | **R$ 229,99** | R$ 229,99 | — | R$ 229,99 (02/12/2026) |  |
| [Sekiro: Shadows Die Twice](https://store.steampowered.com/app/814380) | **R$ 274,00** | R$ 274,00 | — | R$ 274,00 (02/12/2026) |  |
| [Elden Ring](https://store.steampowered.com/app/1245620) | **R$ 274,50** | R$ 274,50 | — | R$ 274,50 (02/12/2026) |  |

> O "menor preço registrado" conta a partir do início do monitoramento (02/12/2026), não desde o lançamento do jogo.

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
