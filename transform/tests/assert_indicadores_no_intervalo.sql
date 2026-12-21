-- Teste de qualidade: falha se algum indicador estiver fora da escala oficial.
-- IDEB, nota média e meta vão de 0 a 10; o indicador de rendimento vai de 0 a 1.
select *
from {{ ref('fct_ideb') }}
where ideb not between 0 and 10
   or nota_media_padronizada not between 0 and 10
   or meta not between 0 and 10
   or indicador_rendimento not between 0 and 1
