-- ideb, nota e meta: 0 a 10 | rendimento: 0 a 1
select *
from {{ ref('fct_ideb') }}
where ideb not between 0 and 10
   or nota_media_padronizada not between 0 and 10
   or meta not between 0 and 10
   or indicador_rendimento not between 0 and 1
