"""Model factory: builds the chat model named in the configuration."""

from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel

from incident_desk.config import MODEL_NAME


def get_model() -> BaseChatModel:
    return init_chat_model(MODEL_NAME)
