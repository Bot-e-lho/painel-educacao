"""Painel do IDEB por município.

Rodar localmente:  streamlit run dashboard/app.py
Lê os arquivos Parquet de data/marts (gerados por python -m pipeline.run all).
"""

from __future__ import annotations

import json
from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st

PASTA_MARTS = Path(__file__).resolve().parent.parent / "data" / "marts"

st.set_page_config(page_title="IDEB por município", page_icon="📊", layout="wide")


@st.cache_data
def carregar() -> tuple[pd.DataFrame, dict]:
    con = duckdb.connect()
    p = PASTA_MARTS.as_posix()
    dados = con.sql(f"""
        select f.*, m.no_municipio, m.sg_uf, m.nome_regiao, e.nome_etapa, e.ordem, r.nome_rede
        from '{p}/fct_ideb.parquet' f
        join '{p}/dim_municipio.parquet' m using (co_municipio)
        join '{p}/dim_etapa.parquet' e using (etapa)
        join '{p}/dim_rede.parquet' r using (rede)
    """).df()
    meta_arquivo = PASTA_MARTS / "metadata.json"
    metadados = json.loads(meta_arquivo.read_text(encoding="utf-8")) if meta_arquivo.exists() else {}
    return dados, metadados


if not (PASTA_MARTS / "fct_ideb.parquet").exists():
    st.error("Não encontrei os dados. Rode antes:  python -m pipeline.run all")
    st.stop()

dados, metadados = carregar()

st.title("IDEB por município")
st.caption(
    "Índice de Desenvolvimento da Educação Básica, de 0 a 10. "
    "Fonte: INEP. Dados tratados por um pipeline com dbt e DuckDB."
)
if metadados.get("origem") == "amostra":
    st.warning("Estes números são de uma amostra fictícia usada para testes, não do INEP.")

# ---------------- Filtros ----------------
with st.sidebar:
    st.header("Filtros")
    etapas = dados.drop_duplicates("etapa").sort_values("ordem")
    nome_etapa = st.selectbox("Etapa", etapas["nome_etapa"])
    etapa = etapas.loc[etapas["nome_etapa"] == nome_etapa, "etapa"].item()

    na_etapa = dados[dados["etapa"] == etapa]
    redes = sorted(na_etapa["rede"].unique())
    rede_padrao = redes.index("municipal") if "municipal" in redes else 0
    rede = st.selectbox("Rede", redes, index=rede_padrao, format_func=lambda r: r.capitalize())

    filtrado = na_etapa[na_etapa["rede"] == rede]
    ufs = sorted(filtrado["sg_uf"].unique())
    uf = st.selectbox("UF", ufs, index=ufs.index("RS") if "RS" in ufs else 0)

    municipios = sorted(filtrado.loc[filtrado["sg_uf"] == uf, "no_municipio"].unique())
    municipio = st.selectbox("Município", municipios)

serie = filtrado[(filtrado["sg_uf"] == uf) & (filtrado["no_municipio"] == municipio)].sort_values("ano")
com_ideb = serie.dropna(subset=["ideb"])

# ---------------- Indicadores ----------------
st.subheader(f"{municipio} ({uf}) · {nome_etapa.split(' (')[0]} · rede {rede}")

if com_ideb.empty:
    st.info("O INEP não divulgou IDEB para essa combinação de etapa e rede.")
else:
    ultimo = com_ideb.iloc[-1]
    ultima_meta = serie.dropna(subset=["meta"]).tail(1)
    c1, c2, c3, c4 = st.columns(4)
    variacao = ultimo["variacao_edicao_anterior"]
    c1.metric(
        f"IDEB {int(ultimo['ano'])}",
        f"{ultimo['ideb']:.1f}",
        None if pd.isna(variacao) else f"{variacao:+.1f} desde a edição anterior",
    )
    nota = ultimo["nota_media_padronizada"]
    rendimento = ultimo["indicador_rendimento"]
    c2.metric("Nota média padronizada", "–" if pd.isna(nota) else f"{nota:.2f}")
    c3.metric("Rendimento (aprovação)", "–" if pd.isna(rendimento) else f"{rendimento:.0%}")
    if ultima_meta.empty:
        c4.metric("Última meta", "–")
    else:
        m = ultima_meta.iloc[0]
        if pd.isna(m["atingiu_meta"]):
            situacao = ""
        else:
            situacao = " (atingida)" if m["atingiu_meta"] else " (não atingida)"
        c4.metric(f"Meta {int(m['ano'])}{situacao}", f"{m['meta']:.1f}")

    # ---------------- Evolução ----------------
    st.markdown("#### Evolução")
    media_uf = (
        filtrado[filtrado["sg_uf"] == uf].groupby("ano", as_index=False)["ideb"].mean()
        .assign(serie=f"Média dos municípios de {uf}")
    )
    media_br = (
        filtrado.groupby("ano", as_index=False)["ideb"].mean()
        .assign(serie="Média dos municípios do Brasil")
    )
    proprio = com_ideb[["ano", "ideb"]].assign(serie=municipio)
    meta = (
        serie.dropna(subset=["meta"])[["ano", "meta"]]
        .rename(columns={"meta": "ideb"})
        .assign(serie="Meta do município")
    )
    grafico = pd.concat([proprio, media_uf, media_br, meta], ignore_index=True)

    ordem = [municipio, f"Média dos municípios de {uf}", "Média dos municípios do Brasil", "Meta do município"]
    linhas = (
        alt.Chart(grafico)
        .mark_line(point=True)
        .encode(
            x=alt.X("ano:O", title=None),
            y=alt.Y("ideb:Q", title="IDEB", scale=alt.Scale(zero=False)),
            color=alt.Color(
                "serie:N", title=None, sort=ordem,
                scale=alt.Scale(domain=ordem, range=["#5a46d6", "#0b7a73", "#9aa3b5", "#b86e00"]),
                legend=alt.Legend(orient="bottom", columns=2, labelLimit=320),
            ),
            strokeDash=alt.condition(alt.datum.serie == "Meta do município", alt.value([5, 4]), alt.value([0])),
            tooltip=["serie", "ano", alt.Tooltip("ideb:Q", format=".1f")],
        )
        .properties(height=340)
    )
    st.altair_chart(linhas, use_container_width=True)
    st.caption("As médias são simples entre municípios e não substituem o IDEB oficial da UF ou do Brasil.")

# ---------------- Ranking ----------------
st.markdown(f"#### Ranking dos municípios de {uf}")
ano_recente = int(filtrado.dropna(subset=["ideb"])["ano"].max())
ranking = (
    filtrado[(filtrado["sg_uf"] == uf) & (filtrado["ano"] == ano_recente)]
    .dropna(subset=["ideb"])
    .sort_values("ideb", ascending=False)
    .assign(posicao=lambda d: range(1, len(d) + 1))
    [["posicao", "no_municipio", "ideb", "variacao_edicao_anterior", "nota_media_padronizada", "indicador_rendimento"]]
    .rename(columns={
        "posicao": "Posição", "no_municipio": "Município", "ideb": f"IDEB {ano_recente}",
        "variacao_edicao_anterior": "Variação", "nota_media_padronizada": "Nota padronizada",
        "indicador_rendimento": "Rendimento",
    })
)
st.dataframe(
    ranking,
    hide_index=True,
    use_container_width=True,
    column_config={
        f"IDEB {ano_recente}": st.column_config.NumberColumn(format="%.1f"),
        "Variação": st.column_config.NumberColumn(format="%+.1f"),
        "Nota padronizada": st.column_config.NumberColumn(format="%.2f"),
        "Rendimento": st.column_config.NumberColumn(format="%.2f"),
    },
)

if metadados.get("gerado_em"):
    st.caption(f"Dados atualizados em {metadados['gerado_em']}.")
