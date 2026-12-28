import pytest

from ar_analyst.sql_tool import executar_sql


def test_query_valida_passa():
    resultado = executar_sql("SELECT * FROM clientes LIMIT 5")
    assert resultado["sucesso"] is True


def test_delete_e_bloqueado():
    resultado = executar_sql("DELETE FROM faturas")
    assert resultado["sucesso"] is False
    assert "SELECT" in resultado["erro"]


def test_sem_limit_e_bloqueado():
    resultado = executar_sql("SELECT * FROM clientes")
    assert resultado["sucesso"] is False
    assert "LIMIT" in resultado["erro"]


def test_tabela_nao_permitida_e_bloqueada():
    resultado = executar_sql("SELECT * FROM sqlite_master LIMIT 5")
    assert resultado["sucesso"] is False


def test_update_e_bloqueado():
    resultado = executar_sql("UPDATE faturas SET status = 'paga' WHERE 1=1")
    assert resultado["sucesso"] is False