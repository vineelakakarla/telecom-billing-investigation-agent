from litellm import Router
from .llm_config import MODEL_LIST, FALLBACKS

router = Router(
    model_list=MODEL_LIST,
    fallbacks=FALLBACKS,
    num_retries=1
)