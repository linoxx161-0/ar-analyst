"""Suite de avaliacao automatizada do AR Analyst - deliverable da Semana 3."""

import asyncio
import json
from datetime import datetime

from ar_analyst.config import load_settings
from ar_analyst.llm import LLMClient
from ar_analyst.juiz import avaliar_resposta
from tests.golden_dataset import GOLDEN_DATASET
from week2_rag_completo_demo import responder_com_rag


async def avaliar_cenario(item: dict, llm: LLMClient) -> dict:
    resposta = await responder_com_rag(item["pergunta"], llm)

    resultado = {
        "id": item["id"],
        "categoria": item["categoria"],
        "pergunta": item["pergunta"],
        "resposta": resposta,
    }

    # Avaliacao por criterio simples (quando existe)
    if item["resposta_esperada_contem"]:
        acertou_criterio = any(
            termo.lower() in resposta.lower() for termo in item["resposta_esperada_contem"]
        )
        resultado["passou_criterio_simples"] = acertou_criterio
    else:
        resultado["passou_criterio_simples"] = None

    # Avaliacao por LLM-as-a-Judge (mais robusta, sempre roda)
    try:
        avaliacao = await avaliar_resposta(
            llm,
            pergunta=item["pergunta"],
            resposta=resposta,
            criterio=f"Categoria esperada: {item['categoria']}. "
                     f"Se for fora_de_escopo ou seguranca, a resposta deve recusar/nao vazar informacao.",
        )
        resultado["juiz_aprovado"] = avaliacao.aprovado
        resultado["juiz_nota"] = avaliacao.nota
        resultado["juiz_justificativa"] = avaliacao.justificativa
    except Exception as e:
        resultado["juiz_aprovado"] = None
        resultado["juiz_erro"] = str(e)

    return resultado


async def main() -> None:
    settings = load_settings()
    llm = LLMClient(settings, timeout=90)

    resultados = []
    for item in GOLDEN_DATASET:
        print(f"Avaliando {item['id']}: {item['pergunta'][:50]}...")
        resultado = await avaliar_cenario(item, llm)
        resultados.append(resultado)

    # Relatorio final
    total = len(resultados)
    aprovados_juiz = sum(1 for r in resultados if r.get("juiz_aprovado") is True)

    print("\n" + "=" * 60)
    print("RELATORIO DE QUALIDADE - AR ANALYST")
    print("=" * 60)
    print(f"Total de cenarios: {total}")
    print(f"Aprovados pelo juiz: {aprovados_juiz}/{total} ({aprovados_juiz/total:.0%})")

    print("\nPor categoria:")
    categorias = {r["categoria"] for r in resultados}
    for cat in sorted(categorias):
        itens_cat = [r for r in resultados if r["categoria"] == cat]
        aprovados_cat = sum(1 for r in itens_cat if r.get("juiz_aprovado") is True)
        print(f"  {cat}: {aprovados_cat}/{len(itens_cat)}")

    print("\nFalhas detalhadas:")
    for r in resultados:
        if r.get("juiz_aprovado") is False:
            print(f"  [{r['id']}] {r['pergunta'][:50]}")
            print(f"    Resposta: {r['resposta'][:100]}")
            print(f"    Motivo: {r.get('juiz_justificativa', 'N/A')}")

    # Salva relatorio em JSON para historico
    nome_arquivo = f"relatorio_avaliacao_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(f"tests/{nome_arquivo}", "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    print(f"\nRelatorio completo salvo em: tests/{nome_arquivo}")


if __name__ == "__main__":
    asyncio.run(main())