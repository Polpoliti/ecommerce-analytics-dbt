{#- Use the layer name as the schema (staging, core, ...) instead of prefixing it
    with the target schema, so tables read as core.fct_orders in DuckDB. -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name else target.schema }}
{%- endmacro %}
