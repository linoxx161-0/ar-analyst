"""Testes determinísticos da ferramenta aging_por_cliente (sem LLM)."""

from ar_analyst.agente import _brl, aging_por_cliente


def _numero(texto_brl: str) -> float:
    return float(texto_brl.replace("R$ ", "").replace(".", "").replace(",", "."))


def test_formato_brl():
    assert _brl(684388.11) == "R$ 684.388,11"
    assert _brl(0) == "R$ 0,00"


def test_top3_e_os_esperados():
    nomes = [c["nome"] for c in aging_por_cliente(3)["clientes"]]
    assert nomes == ["Novais", "Nascimento", "Rocha"]


def test_faixas_somam_o_total():
    for c in aging_por_cliente(3)["clientes"]:
        soma = _numero(c["ate_30_dias"]) + _numero(c["de_31_a_90_dias"]) + _numero(c["mais_de_90_dias"])
        assert abs(soma - _numero(c["total_vencido"])) < 0.01


def test_valores_conferidos_da_novais():
    novais = aging_por_cliente(3)["clientes"][0]
    assert novais["total_vencido"] == "R$ 684.388,11"
    assert novais["mais_de_90_dias"] == "R$ 533.833,01"
