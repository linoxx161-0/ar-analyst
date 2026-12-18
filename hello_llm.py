
import asyncio      
import sys          


from ar_analyst.config import load_settings  
from ar_analyst.llm import LLMClient         



async def main() -> None:

    settings = load_settings() # config.py
    

    llm = LLMClient(settings) # llm.py
    

    pergunta = sys.argv[1] if len(sys.argv) > 1 else "Em uma frase: o que é um LLM?"

    resposta = await llm.ask(pergunta)


    print(f"Modelo:   {settings.model}")
  
    print(f"Pergunta: {pergunta}\n")
    

    print(resposta.text)
    

    print(f"\nTokens -> entrada: {resposta.input_tokens} | saída: {resposta.output_tokens}")
    print(f"Total: {resposta.total_tokens}") 
    

if __name__ == "__main__":

    asyncio.run(main())