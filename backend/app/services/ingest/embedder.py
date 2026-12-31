# 向量化（provider 抽象 + 重试）
# 向量化（抽象 + 批量 + 重试 + 记账）

import os
from typing import Protocol

import tenacity
import tiktoken
from dotenv import load_dotenv

# from openai import OpenAI
from langchain.embeddings import init_embeddings

load_dotenv(override=True)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

class FakeEmbedder:
    model = "fake"

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * 1536 for _ in texts]

class EmbeddingProvider(Protocol):
    model: str
    def embed(self, texts: list[str]) -> list[list[float]]: ...

class OpenAIEmbedder:
    model = "openai:qwen3.7-text-embedding-flash"

    def __init__(self) -> None:
        self._client = init_embeddings(
            model=self.model,
            api_key=OPENAI_API_KEY,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

    @tenacity.retry(stop=tenacity.stop_after_attempt(4),
                    wait=tenacity.wait_exponential(multiplier=1, min=1, max=8),
                    retry=tenacity.retry_if_exception_type(Exception))
    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self._client.embed_documents(texts)
        return [d.embedding for d in resp.data]

def embed_batch(texts: list[str], batch_size: int = 64, provider: EmbeddingProvider | None = None) -> list[list[float]]:
    provider = provider or OpenAIEmbedder()
    out: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        out.extend(provider.embed(texts[i:i + batch_size]))
    return out

_ENC = tiktoken.get_encoding("cl100k_base")

def count_tokens(text: str) -> int:
    return len(_ENC.encode(text))
