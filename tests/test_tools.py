from ar_analyst.tools import consultar_total_em_aberto


def test_cliente_inexistente_retorna_nao_encontrado():
    """Buscar um cliente que não existe deve retornar encontrado=False."""
    resultado = consultar_total_em_aberto("Empresa Que Não Existe XYZ123")
    assert resultado["encontrado"] is False