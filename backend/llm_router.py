from .llm_config import MODEL_LIST, FALLBACKS
from litellm import Router

router = Router(
    model_list=MODEL_LIST,
    fallbacks=FALLBACKS,
    num_retries=1
)