select distinct
    rede,
    case rede
        when 'pública' then 'Pública (estadual + municipal + federal)'
        else upper(left(rede, 1)) || substr(rede, 2)
    end as nome_rede,
    eh_agregado_publico
from {{ ref('stg_ideb_municipios') }}
