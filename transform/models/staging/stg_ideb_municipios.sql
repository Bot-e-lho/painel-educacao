-- Transforma a série histórica, que vem em colunas (uma por ano e métrica),
-- em linhas: município x rede x etapa x ano, com uma coluna por métrica.

with origem as (

    select * from {{ source('raw', 'ideb_municipios') }}

),

-- 1. Colunas -> linhas. Pega só as métricas usadas no painel.
empilhado as (

    unpivot origem
    on columns('^VL_(OBSERVADO|NOTA_MEDIA|INDICADOR_REND|PROJECAO)_[0-9]{4}$')
    into name coluna value valor_texto

),

-- 2. Separa métrica e ano e converte o texto para número.
--    O INEP usa vírgula decimal em parte dos arquivos e "-"/"ND" para ausente.
tipado as (

    select
        trim(CO_MUNICIPIO)                                   as co_municipio,
        trim(NO_MUNICIPIO)                                   as no_municipio,
        upper(trim(SG_UF))                                   as sg_uf,
        lower(trim(REDE))                                    as rede,
        ETAPA                                                as etapa,
        regexp_extract(coluna, '^VL_(.*)_([0-9]{4})$', 1)    as metrica,
        cast(regexp_extract(coluna, '([0-9]{4})$', 1) as integer) as ano,
        try_cast(replace(trim(valor_texto), ',', '.') as double) as valor
    from empilhado

),

-- 3. Uma coluna por métrica.
pivotado as (

    select
        co_municipio,
        any_value(no_municipio) as no_municipio,
        any_value(sg_uf)        as sg_uf,
        rede,
        etapa,
        ano,
        max(case when metrica = 'OBSERVADO'      then valor end) as ideb,
        max(case when metrica = 'NOTA_MEDIA'     then valor end) as nota_media_padronizada,
        max(case when metrica = 'INDICADOR_REND' then valor end) as indicador_rendimento,
        max(case when metrica = 'PROJECAO'       then valor end) as meta
    from tipado
    group by co_municipio, rede, etapa, ano

)

select
    *,
    -- A rede "pública" já é a soma de estadual + municipal (+ federal); fica marcada para não somar em dobro.
    rede = 'pública' as eh_agregado_publico
from pivotado
-- Remove anos sem nenhum indicador (ex.: metas de anos sem divulgação).
where coalesce(ideb, nota_media_padronizada, indicador_rendimento, meta) is not null
