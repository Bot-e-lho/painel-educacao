-- a planilha vem com uma coluna por ano/métrica (VL_OBSERVADO_2005, ...)
-- aqui vira uma linha por município x rede x etapa x ano

with origem as (

    select * from {{ source('raw', 'ideb_municipios') }}

),

-- colunas -> linhas
empilhado as (

    unpivot origem
    on columns('^VL_(OBSERVADO|NOTA_MEDIA|INDICADOR_REND|PROJECAO)_[0-9]{4}$')
    into name coluna value valor_texto

),

-- vírgula decimal e "-"/"ND" -> try_cast resolve (vira null)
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
    -- pública = estadual + municipal, não somar junto
    rede = 'pública' as eh_agregado_publico
from pivotado
where coalesce(ideb, nota_media_padronizada, indicador_rendimento, meta) is not null
