{#
  Por padrão o dbt junta o schema do profile com o do modelo (ex.: main_marts).
  Aqui usamos o nome do schema do modelo puro (staging, marts), mais fácil de consultar.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}{%- else -%}{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
