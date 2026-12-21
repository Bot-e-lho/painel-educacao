"""Carga: lê as planilhas do lake e grava a tabela bruta no DuckDB (schema raw).

As planilhas do INEP têm algumas linhas de título antes do cabeçalho e notas
de rodapé no final. Em vez de pular um número fixo de linhas (que muda entre
edições), o leitor procura a linha que contém a coluna CO_MUNICIPIO.
Todas as colunas entram como texto: a conversão de tipos acontece no dbt.
"""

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
    bruto = pd.read_excel(io.BytesIO(conteudo), header=None, dtype=str)

    linha_cabecalho = None
    for i, linha in bruto.iterrows():
        valores = {str(v).strip().upper() for v in linha.dropna()}
        if COLUNA_CHAVE in valores:
            linha_cabecalho = i
            break
    if linha_cabecalho is None:
        raise ValueError(f"Não encontrei a coluna {COLUNA_CHAVE} na planilha.")

    colunas = [str(c).strip().upper() for c in bruto.iloc[linha_cabecalho]]
    df = bruto.iloc[linha_cabecalho + 1 :].copy()
    df.columns = colunas
    df = df.loc[:, [c for c in df.columns if c and c != "NAN"]]

    # Mantém só linhas de município (código IBGE de 7 dígitos); descarta notas de rodapé.
    codigo = df[COLUNA_CHAVE].astype("string").str.strip()
    df = df[codigo.str.fullmatch(r"\d{7}", na=False)].copy()
    df[COLUNA_CHAVE] = df[COLUNA_CHAVE].str.strip()
    return df.reset_index(drop=True)


def carregar(fontes: list[Fonte], lake: Lake) -> int:
    partes = []
    for fonte in fontes:
        chaves = [k for k in lake.listar(f"bronze/{fonte.nome}/") if k.endswith((".xlsx", ".xls"))]
        if not chaves:
            raise FileNotFoundError(f"Nada encontrado no lake para {fonte.nome}. Rode a ingestão antes.")
        df = ler_planilha_inep(lake.ler(chaves[-1]))
        df.insert(0, "ETAPA", fonte.etapa)
        log.info("%s: %d linhas, %d colunas", fonte.nome, len(df), df.shape[1])
        partes.append(df)

    # As etapas têm colunas diferentes (ex.: séries de aprovação); concat alinha pelo nome.
    tabela = pd.concat(partes, ignore_index=True).astype("string")

    CAMINHO_DUCKDB.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(CAMINHO_DUCKDB)) as con:
        con.execute("create schema if not exists raw")
        con.register("tabela_df", tabela)
        con.execute("create or replace table raw.ideb_municipios as select * from tabela_df")
        total = con.execute("select count(*) from raw.ideb_municipios").fetchone()[0]
    log.info("raw.ideb_municipios: %d linhas no DuckDB (%s)", total, CAMINHO_DUCKDB)
    return total
