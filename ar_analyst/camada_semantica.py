"""Descrição do schema do banco para o LLM gerar SQL com segurança e precisão."""

CAMADA_SEMANTICA = """
Banco de dados: ar_analyst.duckdb

Tabela clientes:
- cliente_id (texto): identificador único do cliente
- nome (texto): razão social
- cnpj (texto)
- segmento (texto): um de 'Varejo', 'Indústria', 'Serviços', 'Tecnologia', 'Saúde', 'Governo'
- regiao (texto): região geográfica do cliente
- limite_credito (decimal): limite de crédito aprovado
- data_cadastro (data)

Tabela faturas:
- fatura_id (texto): identificador único da fatura
- cliente_id (texto): referencia clientes.cliente_id
- data_emissao (data)
- data_vencimento (data)
- prazo_dias (inteiro): prazo de pagamento em dias
- valor (decimal): valor da fatura em reais
- status (texto): um de 'paga', 'vencida', 'a_vencer', 'parcialmente_paga', 'cancelada'
- data_cancelamento (data, pode ser nula)

Regras de negócio importantes:
- "Inadimplente" ou "em atraso" significa status = 'vencida'.
- Faturas com status 'cancelada' NUNCA devem ser somadas em totais de valor em aberto.
- "Total em aberto" significa SUM(valor) onde status IN ('vencida', 'a_vencer').
- Para juntar as duas tabelas, use: faturas.cliente_id = clientes.cliente_id
""".strip()