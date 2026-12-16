"""Gera dados sintéticos de contas a receber para o AR Analyst.

Uso:
    uv run python generate_data.py                 # gera data/ar_analyst.duckdb
    uv run python generate_data.py --clientes 500  # mais clientes
    uv run python generate_data.py --seed 7        # outro conjunto de dados

Com a mesma seed, o script gera SEMPRE os mesmos dados. É isso que permite
usar as respostas como gabarito nos evals da semana 3.

Tabelas:
    clientes    (cliente_id, nome, cnpj, segmento, regiao, limite_credito, data_cadastro)
    faturas     (fatura_id, cliente_id, data_emissao, data_vencimento, prazo_dias,
                 valor, status, data_cancelamento)
    pagamentos  (pagamento_id, fatura_id, data_pagamento, valor, forma_pagamento)
    metadados   (chave, valor)  -> data de corte, seed, versão do gerador

Padrões plantados de propósito (NÃO estão em nenhuma coluna; o LLM precisa
descobri-los consultando os dados):
    - Perfil de pagamento por cliente: 70% pontuais, 20% atrasam 15-60 dias,
      7% crônicos (60-180 dias, alguns nunca pagam), 3% inadimplentes.
    - Varejo tem o dobro da chance de clientes crônicos/inadimplentes.
    - Governo sempre paga, mas paga com 30-90 dias de atraso e prazo de 60/90 dias.
    - Fim de trimestre (mar, jun, set, dez) tem ~30% mais faturas emitidas.
    - ~10% das faturas pagas são quitadas em duas parcelas.
    - ~2% das faturas são canceladas: não têm pagamento e não devem entrar
      em nenhum cálculo de saldo (boa armadilha para testar o SQL gerado).

Todas as datas são relativas a DATA_CORTE (fixa), e não à data de hoje,
para o "vencido há X dias" não mudar de um dia para o outro.
"""

from __future__ import annotations

import argparse
import csv
import random
import tempfile
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import duckdb
from faker import Faker

VERSAO = "1.0"
DATA_CORTE = date(2026, 12, 15)
INICIO = date(2025, 1, 1)

SEGMENTOS = {
    # segmento: (peso na base, valor médio da fatura em R$)
    "Varejo": (0.30, 4_000),
    "Indústria": (0.20, 18_000),
    "Serviços": (0.20, 7_000),
    "Tecnologia": (0.12, 12_000),
    "Saúde": (0.10, 9_000),
    "Governo": (0.08, 35_000),
}
REGIOES = {"Sudeste": 0.45, "Sul": 0.20, "Nordeste": 0.18, "Centro-Oeste": 0.10, "Norte": 0.07}
FORMAS_PAGAMENTO = {"Boleto": 0.55, "PIX": 0.30, "TED": 0.15}


@dataclass
class Cliente:
    cliente_id: str
    nome: str
    cnpj: str
    segmento: str
    regiao: str
    limite_credito: float
    data_cadastro: date
    perfil: str  # fica só na memória do script, não vai para o banco


def escolher(rng: random.Random, pesos: dict[str, float]) -> str:
    return rng.choices(list(pesos), weights=list(pesos.values()))[0]


def sortear_perfil(rng: random.Random, segmento: str) -> str:
    if segmento == "Governo":
        return "governo"
    pesos = {"pontual": 0.70, "atrasa": 0.20, "cronico": 0.07, "inadimplente": 0.03}
    if segmento == "Varejo":
        pesos = {"pontual": 0.60, "atrasa": 0.20, "cronico": 0.14, "inadimplente": 0.06}
    return escolher(rng, pesos)


def atraso_em_dias(rng: random.Random, perfil: str) -> int | None:
    """Dias entre o vencimento e o pagamento. None = nunca paga."""
    if perfil == "pontual":
        return rng.randint(-5, 5)
    if perfil == "atrasa":
        return rng.randint(15, 60)
    if perfil == "governo":
        return rng.randint(30, 90)
    if perfil == "cronico":
        return None if rng.random() < 0.25 else rng.randint(60, 180)
    return None if rng.random() < 0.80 else rng.randint(90, 240)  # inadimplente


def gerar_clientes(rng: random.Random, fake: Faker, quantidade: int) -> list[Cliente]:
    clientes: list[Cliente] = []
    nomes_usados: set[str] = set()
    for i in range(1, quantidade + 1):
        segmento = escolher(rng, {k: v[0] for k, v in SEGMENTOS.items()})
        nome = fake.company()
        while nome in nomes_usados:
            nome = fake.company()
        nomes_usados.add(nome)
        valor_medio = SEGMENTOS[segmento][1]
        clientes.append(
            Cliente(
                cliente_id=f"C{i:04d}",
                nome=nome,
                cnpj=fake.cnpj(),
                segmento=segmento,
                regiao=escolher(rng, REGIOES),
                limite_credito=round(valor_medio * rng.choice([3, 5, 8, 10]), -3),
                data_cadastro=INICIO - timedelta(days=rng.randint(0, 1_500)),
                perfil=sortear_perfil(rng, segmento),
            )
        )
    return clientes


def meses(inicio: date, fim: date):
    atual = date(inicio.year, inicio.month, 1)
    while atual <= fim:
        yield atual
        atual = date(atual.year + (atual.month == 12), atual.month % 12 + 1, 1)


def gerar_movimento(rng: random.Random, clientes: list[Cliente]):
    faturas: list[tuple] = []
    pagamentos: list[tuple] = []
    n_fatura = n_pagamento = 0

    for cliente in clientes:
        valor_medio = SEGMENTOS[cliente.segmento][1]
        faturas_por_mes = rng.choice([1, 1, 2, 2, 3, 4])
        prazos = [60, 90] if cliente.segmento == "Governo" else [30, 30, 45, 60]

        for mes in meses(INICIO, DATA_CORTE):
            fim_trimestre = mes.month in (3, 6, 9, 12)
            qtd = faturas_por_mes + (1 if fim_trimestre and rng.random() < 0.6 else 0)
            for _ in range(qtd):
                emissao = mes + timedelta(days=rng.randint(0, 27))
                if emissao > DATA_CORTE:
                    continue
                n_fatura += 1
                fatura_id = f"F{n_fatura:06d}"
                prazo = rng.choice(prazos)
                vencimento = emissao + timedelta(days=prazo)
                valor = round(rng.lognormvariate(0, 0.5) * valor_medio, 2)

                if rng.random() < 0.02:
                    cancelamento = min(emissao + timedelta(days=rng.randint(1, 20)), DATA_CORTE)
                    faturas.append((fatura_id, cliente.cliente_id, emissao, vencimento, prazo,
                                    valor, "cancelada", cancelamento))
                    continue

                atraso = atraso_em_dias(rng, cliente.perfil)
                pago = 0.0
                if atraso is not None:
                    data_pag = vencimento + timedelta(days=atraso)
                    parcelas = [valor]
                    if rng.random() < 0.10:
                        primeira = round(valor * rng.uniform(0.3, 0.7), 2)
                        parcelas = [primeira, round(valor - primeira, 2)]
                    for k, valor_parcela in enumerate(parcelas):
                        data_parcela = data_pag + timedelta(days=30 * k)
                        if data_parcela > DATA_CORTE:
                            break  # ainda não aconteceu na data de corte
                        n_pagamento += 1
                        pagamentos.append((f"P{n_pagamento:06d}", fatura_id, data_parcela,
                                           valor_parcela, escolher(rng, FORMAS_PAGAMENTO)))
                        pago += valor_parcela

                if pago >= valor - 0.01:
                    status = "paga"
                elif pago > 0:
                    status = "parcialmente_paga"
                elif vencimento < DATA_CORTE:
                    status = "vencida"
                else:
                    status = "a_vencer"
                faturas.append((fatura_id, cliente.cliente_id, emissao, vencimento, prazo,
                                valor, status, None))

    return faturas, pagamentos


DDL = """
CREATE TABLE clientes (
    cliente_id      VARCHAR PRIMARY KEY,
    nome            VARCHAR NOT NULL,
    cnpj            VARCHAR NOT NULL,
    segmento        VARCHAR NOT NULL,
    regiao          VARCHAR NOT NULL,
    limite_credito  DECIMAL(14, 2) NOT NULL,
    data_cadastro   DATE NOT NULL
);
CREATE TABLE faturas (
    fatura_id         VARCHAR PRIMARY KEY,
    cliente_id        VARCHAR NOT NULL REFERENCES clientes (cliente_id),
    data_emissao      DATE NOT NULL,
    data_vencimento   DATE NOT NULL,
    prazo_dias        INTEGER NOT NULL,
    valor             DECIMAL(14, 2) NOT NULL,
    status            VARCHAR NOT NULL,   -- paga | parcialmente_paga | vencida | a_vencer | cancelada
    data_cancelamento DATE
);
CREATE TABLE pagamentos (
    pagamento_id    VARCHAR PRIMARY KEY,
    fatura_id       VARCHAR NOT NULL REFERENCES faturas (fatura_id),
    data_pagamento  DATE NOT NULL,
    valor           DECIMAL(14, 2) NOT NULL,
    forma_pagamento VARCHAR NOT NULL
);
CREATE TABLE metadados (chave VARCHAR PRIMARY KEY, valor VARCHAR NOT NULL);
"""


def inserir(con: duckdb.DuckDBPyConnection, tabela: str, linhas: list[tuple]) -> None:
    """Carrega as linhas via CSV temporário + COPY.

    executemany insere linha a linha e leva ~30 s para 20 mil linhas;
    COPY carrega tudo de uma vez em menos de 1 s.
    """
    with tempfile.TemporaryDirectory() as pasta:
        arquivo = Path(pasta) / f"{tabela}.csv"
        with arquivo.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(linhas)  # None vira campo vazio -> NULL
        caminho_sql = arquivo.as_posix().replace("'", "''")  # usuário Windows com apóstrofo
        con.execute(f"COPY {tabela} FROM '{caminho_sql}' (HEADER false)")


def gravar(caminho: Path, clientes: list[Cliente], faturas: list[tuple],
           pagamentos: list[tuple], seed: int) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.unlink(missing_ok=True)  # recria do zero a cada execução
    with duckdb.connect(str(caminho)) as con:
        con.execute(DDL)
        inserir(con, "clientes",
                [(c.cliente_id, c.nome, c.cnpj, c.segmento, c.regiao, c.limite_credito,
                  c.data_cadastro) for c in clientes])
        inserir(con, "faturas", faturas)
        inserir(con, "pagamentos", pagamentos)
        inserir(con, "metadados",
                [("data_corte", DATA_CORTE.isoformat()), ("seed", str(seed)),
                 ("versao_gerador", VERSAO), ("moeda", "BRL")])


def resumo(caminho: Path) -> None:
    with duckdb.connect(str(caminho), read_only=True) as con:
        for tabela in ("clientes", "faturas", "pagamentos"):
            total = con.execute(f"SELECT count(*) FROM {tabela}").fetchone()[0]
            print(f"{tabela:<11} {total:>7,} linhas")
        print("\nSaldo vencido por segmento (data de corte {}):".format(DATA_CORTE))
        linhas = con.execute("""
            WITH saldo AS (
                SELECT f.fatura_id, f.cliente_id, f.valor - coalesce(sum(p.valor), 0) AS aberto
                FROM faturas f
                LEFT JOIN pagamentos p USING (fatura_id)
                WHERE f.status IN ('vencida', 'parcialmente_paga')
                  AND f.data_vencimento < (SELECT valor::DATE FROM metadados WHERE chave = 'data_corte')
                GROUP BY f.fatura_id, f.cliente_id, f.valor
            )
            SELECT c.segmento, round(sum(s.aberto), 2) AS vencido
            FROM saldo s JOIN clientes c USING (cliente_id)
            GROUP BY c.segmento ORDER BY vencido DESC
        """).fetchall()
        for segmento, vencido in linhas:
            print(f"  {segmento:<11} R$ {vencido:>15,.2f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--clientes", type=int, default=200)
    parser.add_argument("--saida", type=Path, default=Path("data/ar_analyst.duckdb"))
    args = parser.parse_args()

    rng = random.Random(args.seed)
    fake = Faker("pt_BR")
    fake.seed_instance(args.seed)

    clientes = gerar_clientes(rng, fake, args.clientes)
    faturas, pagamentos = gerar_movimento(rng, clientes)
    gravar(args.saida, clientes, faturas, pagamentos, args.seed)
    print(f"Banco gerado em {args.saida}\n")
    resumo(args.saida)


if __name__ == "__main__":
    main()