from __future__ import annotations

import io
import logging

import duckdb
import pandas as pd

from .config import CAMINHO_DUCKDB, Fonte
from .storage import Lake

log = logging.getLogger(__name__)

COLUNA_CHAVE = "CO_MUNICIPIO"


def ler_planilha_inep(conteudo: bytes) -> pd.DataFrame:
    # tudo como texto, a conversão de tipos fica no dbt
    bruto = pd.read_excel(io.BytesIO(conteudo), header=None, dtype=str)

    # o número de linhas de título antes do cabeçalho muda entre edições,
    # então procuro a linha que tem CO_MUNICIPIO em vez de usar skiprows
    linha_cabecalho = None
    for i, linha in bruto.iterrows():
        if COLUNA_CHAVE in {str(v).strip().upper() for v in linha.dropna()}:
            linha_cabecalho = i
            break
    if linha_cabecalho is None:
        raise ValueError(f"Não achei a coluna {COLUNA_CHAVE} na planilha.")

    df = bruto.iloc[linha_cabecalho + 1 :].copy()
    df.columns = [str(c).strip().upper() for c in bruto.iloc[linha_cabecalho]]
    df = df.loc[:, [c for c in df.columns if c and c != "NAN"]]

    # só linhas com código IBGE (7 dígitos) -> tira as notas de rodapé
    codigo = df[COLUNA_CHAVE].astype("string").str.strip()
    df = df[codigo.str.fullmatch(r"\d{7}", na=False)].copy()
    df[COLUNA_CHAVE] = df[COLUNA_CHAVE].str.strip()
    return df.reset_index(drop=True)


def carregar(fontes: list[Fonte], lake: Lake) -> int:
    partes = []
    for fonte in fontes:
        arquivos = [k for k in lake.listar(f"bronze/{fonte.nome}/") if k.endswith((".xlsx", ".xls"))]
        if not arquivos:
            raise FileNotFoundError(f"Nada no lake pra {fonte.nome}, roda o ingest antes.")

        df = ler_planilha_inep(lake.ler(arquivos[-1]))
        df.insert(0, "ETAPA", fonte.etapa)
        log.info("%s: %d linhas, %d colunas", fonte.nome, len(df), df.shape[1])
        partes.append(df)

    # as etapas não têm exatamente as mesmas colunas, o concat alinha pelo nome
    tabela = pd.concat(partes, ignore_index=True).astype("string")

    CAMINHO_DUCKDB.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(CAMINHO_DUCKDB)) as con:
        con.execute("create schema if not exists raw")
        con.register("tabela_df", tabela)
        con.execute("create or replace table raw.ideb_municipios as select * from tabela_df")
        total = con.execute("select count(*) from raw.ideb_municipios").fetchone()[0]

    log.info("raw.ideb_municipios: %d linhas", total)
    return total
