"""Ingestão: baixa os arquivos do INEP e guarda do jeito que vieram (camada bronze)."""

from __future__ import annotations

import io
import logging
import time
import zipfile
from pathlib import Path

import requests

from .config import RAIZ, Fonte
from .storage import Lake

log = logging.getLogger(__name__)

TENTATIVAS = 3
TIMEOUT_SEGUNDOS = 120


def baixar(url: str) -> bytes:
    """Baixa um arquivo da internet ou lê um caminho local (usado pela amostra)."""
    if not url.startswith(("http://", "https://")):
        return (RAIZ / url).read_bytes()

    for tentativa in range(1, TENTATIVAS + 1):
        try:
            resposta = requests.get(url, timeout=TIMEOUT_SEGUNDOS)
            resposta.raise_for_status()
            return resposta.content
        except requests.RequestException as erro:
            if tentativa == TENTATIVAS:
                raise RuntimeError(
                    f"Não consegui baixar {url} depois de {TENTATIVAS} tentativas. "
                    "Confira se o link em config/fontes.yml ainda é o mesmo do site do INEP."
                ) from erro
            espera = 5 * tentativa
            log.warning("Falha ao baixar (%s). Nova tentativa em %ss.", erro, espera)
            time.sleep(espera)
    raise AssertionError("inalcançável")


def extrair_planilha(conteudo_zip: bytes) -> tuple[str, bytes]:
    """Devolve (nome, bytes) da planilha .xlsx de dentro do zip do INEP."""
    with zipfile.ZipFile(io.BytesIO(conteudo_zip)) as zf:
        planilhas = [n for n in zf.namelist() if n.lower().endswith((".xlsx", ".xls"))]
        if not planilhas:
            raise ValueError(f"Nenhuma planilha dentro do zip. Arquivos: {zf.namelist()}")
        nome = planilhas[0]
        return Path(nome).name, zf.read(nome)


def ingerir(fontes: list[Fonte], lake: Lake) -> list[str]:
    """Baixa cada fonte e salva o zip original e a planilha extraída no lake."""
    chaves = []
    for fonte in fontes:
        log.info("Baixando %s", fonte.nome)
        conteudo = baixar(fonte.url)
        lake.salvar(f"bronze/{fonte.nome}/original.zip", conteudo)

        nome_planilha, planilha = extrair_planilha(conteudo)
        chave = f"bronze/{fonte.nome}/{nome_planilha}"
        lake.salvar(chave, planilha)
        chaves.append(chave)
        log.info("  salvo em %s (%.1f MB)", chave, len(planilha) / 1e6)
    return chaves
