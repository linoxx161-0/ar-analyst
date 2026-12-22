from ar_analyst.llm import Answer


def test_answer_total_tokens():
    """total_tokens deve ser a soma de entrada + saída."""
    resposta = Answer(text="oi", input_tokens=10, output_tokens=5)
    assert resposta.total_tokens == 15


def test_answer_total_tokens_zero():
    """Com zero tokens, o total também deve ser zero."""
    resposta = Answer(text="", input_tokens=0, output_tokens=0)
    assert resposta.total_tokens == 0