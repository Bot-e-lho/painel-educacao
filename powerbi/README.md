# Power BI

Mesmo painel do Streamlit, lendo os Parquet de `data/marts`.

## Medidas

```dax
IDEB médio = AVERAGE ( fct_ideb[ideb] )

Municípios com IDEB = DISTINCTCOUNT ( fct_ideb[co_municipio] )

% que atingiu a meta =
DIVIDE (
    CALCULATE ( COUNTROWS ( fct_ideb ), fct_ideb[atingiu_meta] = TRUE () ),
    CALCULATE ( COUNTROWS ( fct_ideb ), NOT ISBLANK ( fct_ideb[atingiu_meta] ) )
)

Variação média = AVERAGE ( fct_ideb[variacao_edicao_anterior] )

IDEB edição mais recente =
VAR UltimoAno = CALCULATE ( MAX ( fct_ideb[ano] ), NOT ISBLANK ( fct_ideb[ideb] ) )
RETURN CALCULATE ( [IDEB médio], fct_ideb[ano] = UltimoAno )
```

Obs: filtrar uma rede por vez, a pública já inclui estadual + municipal.
