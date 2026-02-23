from __future__ import annotations

import abc
from dataclasses import dataclass


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    raw: dict | None = None


class BaseLLMProvider(abc.ABC):
    @abc.abstractmethod
    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse: ...

    @abc.abstractmethod
    async def classify_intent(self, text: str, intents: list[str]) -> str: ...


class OllamaProvider(BaseLLMProvider):
    def __init__(self, model: str = "llama3.2", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import ollama
                self._client = ollama.AsyncClient(host=self.base_url)
            except ImportError:
                raise ImportError("Install ollama: pip install scriptedllm[ollama]")
        return self._client

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        client = self._get_client()
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = await client.chat(model=self.model, messages=messages)
        return LLMResponse(
            text=response["message"]["content"],
            provider="ollama",
            model=self.model,
            raw=response,
        )

    async def classify_intent(self, text: str, intents: list[str]) -> str:
        intents_str = ", ".join(intents)
        prompt = (
            f"Classify the following user message into exactly one of these intents: {intents_str}.\n"
            f"User message: \"{text}\"\n"
            f"Reply with ONLY the intent name, nothing else."
        )
        response = await self.generate(prompt)
        result = response.text.strip().lower()
        for intent in intents:
            if intent in result:
                return intent
        return "other"


class OpenAIProvider(BaseLLMProvider):
    def __init__(self, model: str = "gpt-4o-mini", api_key: str | None = None):
        self.model = model
        self._api_key = api_key
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(api_key=self._api_key)
            except ImportError:
                raise ImportError("Install openai: pip install scriptedllm[openai]")
        return self._client

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        client = self._get_client()
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = await client.chat.completions.create(model=self.model, messages=messages)
        text = response.choices[0].message.content or ""
        return LLMResponse(
            text=text,
            provider="openai",
            model=self.model,
            raw=response.model_dump(),
        )

    async def classify_intent(self, text: str, intents: list[str]) -> str:
        intents_str = ", ".join(intents)
        prompt = (
            f"Classify the following user message into exactly one of these intents: {intents_str}.\n"
            f"User message: \"{text}\"\n"
            f"Reply with ONLY the intent name, nothing else."
        )
        response = await self.generate(prompt)
        result = response.text.strip().lower()
        for intent in intents:
            if intent in result:
                return intent
        return "other"


class AnthropicProvider(BaseLLMProvider):
    def __init__(self, model: str = "claude-haiku-4-5-20251001", api_key: str | None = None):
        self.model = model
        self._api_key = api_key
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from anthropic import AsyncAnthropic
                self._client = AsyncAnthropic(api_key=self._api_key)
            except ImportError:
                raise ImportError("Install anthropic: pip install scriptedllm[anthropic]")
        return self._client

    async def generate(self, prompt: str, system: str | None = None) -> LLMResponse:
        client = self._get_client()
        kwargs = {"model": self.model, "max_tokens": 1024, "messages": [{"role": "user", "content": prompt}]}
        if system:
            kwargs["system"] = system

        response = await client.messages.create(**kwargs)
        text = response.content[0].text if response.content else ""
        return LLMResponse(
            text=text,
            provider="anthropic",
            model=self.model,
            raw={"id": response.id, "model": response.model},
        )

    async def classify_intent(self, text: str, intents: list[str]) -> str:
        intents_str = ", ".join(intents)
        prompt = (
            f"Classify the following user message into exactly one of these intents: {intents_str}.\n"
            f"User message: \"{text}\"\n"
            f"Reply with ONLY the intent name, nothing else."
        )
        response = await self.generate(prompt)
        result = response.text.strip().lower()
        for intent in intents:
            if intent in result:
                return intent
        return "other"


def create_provider(config: dict) -> BaseLLMProvider:
    provider = config.get("provider", "ollama")
    model = config.get("model", "")

    if provider == "ollama":
        return OllamaProvider(
            model=model or "llama3.2",
            base_url=config.get("base_url", "http://localhost:11434"),
        )
    elif provider == "openai":
        return OpenAIProvider(model=model or "gpt-4o-mini", api_key=config.get("api_key"))
    elif provider == "anthropic":
        return AnthropicProvider(model=model or "claude-haiku-4-5-20251001", api_key=config.get("api_key"))
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")
