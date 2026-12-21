"""Gera uma amostra FICTÍCIA no mesmo formato das planilhas de IDEB do INEP.

Os números são inventados. A amostra existe só para testar o pipeline sem
internet e para o CI do GitHub Actions. Não use para nenhuma análise.

Uso:  python scripts/gerar_amostra.py
"""

from __future__ import annotations

import io
import random
import zipfile
from pathlib import Path

from openpyxl import Workbook

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "amostra"
ANOS = list(range(2005, 2024, 2))
ANOS_META = list(range(2007, 2022, 2))

MUNICIPIOS = [
    ("RS", "4314407", "Pelotas"), ("RS", "4314902", "Porto Alegre"), ("RS", "4305108", "Caxias do Sul"),
    ("RS", "4316907", "Santa Maria"), ("RS", "4315602", "Rio Grande"), ("SC", "4205407", "Florianópolis"),
    ("SC", "4209102", "Joinville"), ("SC", "4202404", "Blumenau"), ("PR", "4106902", "Curitiba"),
    ("PR", "4113700", "Londrina"), ("PR", "4115200", "Maringá"), ("SP", "3550308", "São Paulo"),
    ("SP", "3509502", "Campinas"), ("SP", "3548708", "São Bernardo do Campo"), ("RJ", "3304557", "Rio de Janeiro"),
    ("RJ", "3303302", "Niterói"), ("MG", "3106200", "Belo Horizonte"), ("MG", "3170206", "Uberlândia"),
    ("BA", "2927408", "Salvador"), ("BA", "2910800", "Feira de Santana"), ("PE", "2611606", "Recife"),
    ("CE", "2304400", "Fortaleza"), ("CE", "2307650", "Maracanaú"), ("AM", "1302603", "Manaus"),
    ("PA", "1501402", "Belém"), ("GO", "5208707", "Goiânia"), ("DF", "5300108", "Brasília"),
    ("MT", "5103403", "Cuiabá"), ("MS", "5002704", "Campo Grande"), ("AP", "1600303", "Macapá"),
]

REDES_FUNDAMENTAL = ["Estadual", "Municipal", "Pública"]
ETAPAS = {
    "anos_iniciais": {"arquivo": "divulgacao_anos_iniciais_municipios", "base": 4.6, "redes": REDES_FUNDAMENTAL},
    "anos_finais": {"arquivo": "divulgacao_anos_finais_municipios", "base": 3.8, "redes": REDES_FUNDAMENTAL},
    "ensino_medio": {"arquivo": "divulgacao_ensino_medio_municipios", "base": 3.4, "redes": ["Estadual", "Pública"]},
}


def br(numero: float, casas: int = 1) -> str:
    """Formata com vírgula decimal, como em parte das planilhas do INEP."""
    return f"{numero:.{casas}f}".replace(".", ",")


def gerar_planilha(etapa: str, cfg: dict, rng: random.Random) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Municípios"

    # Linhas de título antes do cabeçalho, como nos arquivos reais.
    ws.append(["Ministério da Educação"])
    ws.append(["Instituto Nacional de Estudos e Pesquisas Educacionais Anísio Teixeira"])
    ws.append([f"Índice de Desenvolvimento da Educação Básica - IDEB - {etapa} (AMOSTRA FICTÍCIA)"])
    for _ in range(6):
        ws.append([])

    cabecalho = ["SG_UF", "CO_MUNICIPIO", "NO_MUNICIPIO", "REDE"]
    for ano in ANOS:
        cabecalho += [f"VL_APROVACAO_{ano}_SI", f"VL_INDICADOR_REND_{ano}", f"VL_NOTA_MATEMATICA_{ano}",
                      f"VL_NOTA_PORTUGUES_{ano}", f"VL_NOTA_MEDIA_{ano}", f"VL_OBSERVADO_{ano}"]
    cabecalho += [f"VL_PROJECAO_{ano}" for ano in ANOS_META]
    ws.append(cabecalho)

    for uf, codigo, nome in MUNICIPIOS:
        for rede in cfg["redes"]:
            if rede == "Municipal" and etapa != "anos_iniciais" and rng.random() < 0.3:
                continue  # nem todo município tem rede municipal nessa etapa
            nivel = cfg["base"] + rng.uniform(-0.8, 0.8)
            linha = [uf, codigo, nome, rede]
            for i, _ano in enumerate(ANOS):
                if rng.random() < 0.05:  # dados ausentes aparecem como "-" ou "ND"
                    linha += ["-", "-", "-", "-", "-", rng.choice(["-", "ND"])]
                    continue
                aprov = min(99.9, 78 + i * 1.6 + rng.uniform(-3, 3))
                rend = aprov / 100
                mat = 195 + i * 4 + rng.uniform(-10, 10)
                port = 185 + i * 4 + rng.uniform(-10, 10)
                media = nivel + i * 0.12 + rng.uniform(-0.3, 0.3)
                ideb = round(media * rend, 1)
                linha += [br(aprov), br(rend, 2), br(mat, 2), br(port, 2), br(media, 2), br(ideb)]
            linha += [br(cfg["base"] + 0.3 + k * 0.25) for k, _ in enumerate(ANOS_META)]
            ws.append(linha)

    ws.append([])
    ws.append(["Fonte: AMOSTRA FICTÍCIA gerada por scripts/gerar_amostra.py"])
    ws.append(["Notas: (-) sem média no Saeb; (ND) não divulgado."])

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def main() -> None:
    rng = random.Random(42)
    SAIDA.mkdir(exist_ok=True)
    for etapa, cfg in ETAPAS.items():
        planilha = gerar_planilha(etapa, cfg, rng)
        destino = SAIDA / f"{cfg['arquivo']}.zip"
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"{cfg['arquivo']}_amostra.xlsx", planilha)
        print(f"Gerado {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
