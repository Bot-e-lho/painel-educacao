-- Tabela fato. Granularidade: um município, uma rede, uma etapa, um ano de divulgação.

with base as (

    select * from {{ ref('stg_ideb_municipios') }}

),

com_anterior as (

    select
        *,
        lag(ideb) over (
            partition by co_municipio, rede, etapa
            order by ano
        ) as ideb_edicao_anterior
    from base

)

select
    md5(co_municipio || '|' || rede || '|' || etapa || '|' || ano) as id_ideb,
    co_municipio,
    rede,
    etapa,
    ano,
    ideb,
    nota_media_padronizada,
    indicador_rendimento,
    meta,
    case when ideb is not null and meta is not null then ideb >= meta end as atingiu_meta,
    round(ideb - ideb_edicao_anterior, 1) as variacao_edicao_anterior
from com_anterior
