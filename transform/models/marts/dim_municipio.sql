-- Uma linha por município. O primeiro dígito do código IBGE indica a região.

with municipios as (

    select
        co_municipio,
        any_value(no_municipio) as no_municipio,
        any_value(sg_uf)        as sg_uf
    from {{ ref('stg_ideb_municipios') }}
    group by co_municipio

)

select
    m.co_municipio,
    m.no_municipio,
    m.sg_uf,
    r.nome_regiao
from municipios m
left join {{ ref('regioes') }} r
    on r.codigo_regiao = cast(left(m.co_municipio, 1) as integer)
