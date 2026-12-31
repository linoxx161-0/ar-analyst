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
- Para juntar as duas tabelas, use: faturas.cliente_id = clientes.cliente_id.
- Ao agrupar por cliente, use GROUP BY c.cliente_id, c.nome (as duas colunas).
- A data de referência (hoje) do dataset é 2026-12-15.
- Aging de uma fatura vencida = dias de atraso = DATE '2026-12-15' - data_vencimento.
  Faixas: 'ate 30 dias', '31 a 90 dias', 'mais de 90 dias'.
- Quando a pergunta envolver o que fazer com clientes inadimplentes, quebre o valor
  vencido de cada cliente por faixa de aging, porque a política trata cada faixa de um jeito.
  Exemplo de query de aging por cliente:
SELECT c.nome,
  CASE WHEN DATE '2026-12-15' - f.data_vencimento <= 30 THEN 'ate 30 dias'
       WHEN DATE '2026-12-15' - f.data_vencimento <= 90 THEN '31 a 90 dias'
       ELSE 'mais de 90 dias' END AS faixa,
  SUM(f.valor) AS valor
FROM faturas f JOIN clientes c ON c.cliente_id = f.cliente_id
WHERE f.status = 'vencida'
GROUP BY c.cliente_id, c.nome, faixa
LIMIT 50
""".strip()