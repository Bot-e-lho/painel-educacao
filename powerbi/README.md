# Painel no Power BI

O arquivo `painel_ideb.pbix` desta pasta lê os mesmos arquivos Parquet de `data/marts`
que o painel em Streamlit. O passo a passo para montá-lo está no `GUIA.md`, etapa 9.

## Medidas DAX usadas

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

Cuidado: a rede "pública" já é a soma de estadual e municipal. Nos visuais, filtre
uma rede por vez para não contar o mesmo aluno duas vezes.
