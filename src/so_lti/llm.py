from mistralai import Mistral
from so_lti.mock import llm_out_example
TEMPERATURE = 0.0
MAX_TOKENS = 800  # enough for small JSON


def generate(llm_client: Mistral, model_id: str, prompt: str) -> str:
    return llm_out_example
    # res = llm_client.chat.complete(
    #     model=model_id,
    #     messages=[
    #         {"role": "user", "content": prompt},
    #     ],
    #     temperature=TEMPERATURE,
    #     max_tokens=MAX_TOKENS,
    #     stream=False,
    #     response_format={"type": "json_object"},
    # )
    # return res.choices[0].message.content
