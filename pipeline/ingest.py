from __future__ import annotations

import io
import logging
import time
import zipfile
from pathlib import Path

import requests
import truststore

from .config import RAIZ, Fonte
from .storage import Lake

# o servidor do INEP n?o manda a cadeia completa do certificado e o certifi n?o valida;
# assim o python usa os certificados do sistema operacional
truststore.inject_into_ssl()

log = logging.getLogger(__name__)

TENTATIVAS = 3
TIMEOUT = 120


def baixar(url: str) -> bytes:
    # a amostra usa caminho local em vez de url
    if not url.startswith(("http://", "https://")):
        return (RAIZ / url).read_bytes()

    for tentativa in range(1, TENTATIVAS + 1):
        try:
            resp = requests.get(url, timeout=TIMEOUT)
            resp.raise_for_status()
            return resp.content
        except requests.RequestException as erro:
            if tentativa == TENTATIVAS:
                raise RuntimeError(
                    f"Falha ao baixar {url}. Confere se o link em config/fontes.yml ainda é o do INEP."
                ) from erro
            log.warning("erro no download (%s), tentando de novo em %ss", erro, 5 * tentativa)
            time.sleep(5 * tentativa)
    raise AssertionError("não deveria chegar aqui")


def extrair_planilha(conteudo_zip: bytes) -> tuple[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(conteudo_zip)) as zf:
        planilhas = [n for n in zf.namelist() if n.lower().endswith((".xlsx", ".xls"))]
        if not planilhas:
            raise ValueError(f"Nenhuma planilha no zip: {zf.namelist()}")
        return Path(planilhas[0]).name, zf.read(planilhas[0])


def ingerir(fontes: list[Fonte], lake: Lake) -> list[str]:
    chaves = []
    for fonte in fontes:
        log.info("baixando %s", fonte.nome)
        conteudo = baixar(fonte.url)

        # guarda o zip original também, pra poder reprocessar sem baixar de novo
        lake.salvar(f"bronze/{fonte.nome}/original.zip", conteudo)

        nome, planilha = extrair_planilha(conteudo)
        # nome fixo, sen?o a planilha da amostra e a do INEP ficam na mesma pasta
        # e o load acabava lendo a errada
        chave = f"bronze/{fonte.nome}/planilha.xlsx"
        lake.salvar(chave, planilha)
        chaves.append(chave)
        log.info("  -> %s (%s, %.1f MB)", chave, nome, len(planilha) / 1e6)
    return chaves
