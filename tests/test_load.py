"""Testes do leitor das planilhas do INEP."""

import io

import pytest
from openpyxl import Workbook

from pipeline.load import ler_planilha_inep


def planilha(linhas: list[list]) -> bytes:
    wb = Workbook()
    ws = wb.active
    for linha in linhas:
        ws.append(linha)
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def test_encontra_cabecalho_depois_das_linhas_de_titulo():
    conteudo = planilha([
        ["Ministério da Educação"],
        [],
        ["Índice de Desenvolvimento da Educação Básica"],
        ["SG_UF", "CO_MUNICIPIO", "NO_MUNICIPIO", "REDE", "VL_OBSERVADO_2023"],
        ["RS", "4314407", "Pelotas", "Municipal", "5,6"],
    ])
    df = ler_planilha_inep(conteudo)
    assert list(df.columns) == ["SG_UF", "CO_MUNICIPIO", "NO_MUNICIPIO", "REDE", "VL_OBSERVADO_2023"]
    assert df.loc[0, "VL_OBSERVADO_2023"] == "5,6"


def test_descarta_notas_de_rodape_e_linhas_vazias():
    conteudo = planilha([
        ["SG_UF", "CO_MUNICIPIO", "NO_MUNICIPIO", "REDE"],
        ["RS", "4314407", "Pelotas", "Municipal"],
        [],
        ["Fonte: MEC/Inep"],
        ["Notas: (-) sem média no Saeb"],
    ])
    df = ler_planilha_inep(conteudo)
    assert len(df) == 1


def test_codigo_numerico_do_excel_vira_texto():
    conteudo = planilha([
        ["SG_UF", "CO_MUNICIPIO", "NO_MUNICIPIO", "REDE"],
        ["RS", 4314407, "Pelotas", "Municipal"],
    ])
    df = ler_planilha_inep(conteudo)
    assert df.loc[0, "CO_MUNICIPIO"] == "4314407"


def test_falha_com_mensagem_clara_sem_coluna_de_municipio():
    conteudo = planilha([["outra", "coisa"], ["1", "2"]])
    with pytest.raises(ValueError, match="CO_MUNICIPIO"):
        ler_planilha_inep(conteudo)
