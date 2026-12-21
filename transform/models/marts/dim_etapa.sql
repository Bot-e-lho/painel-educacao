select etapa, nome_etapa, ordem
from {{ ref('etapas') }}
