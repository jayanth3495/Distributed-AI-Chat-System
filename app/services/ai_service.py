import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, AsyncIterator, Iterable, List

import httpx

from app.core.config import get_settings
from app.utils.fault_tolerance import CircuitBreaker, RetryPolicy, circuit_breaker, retry_async
from app.core.logging import APILogger
from app.core.monitoring import (
    record_ai_request,
    record_ai_token_usage,
    record_ai_stream_error,
    record_ai_circuit_breaker_event,
)
import time


settings = get_settings()
ai_retry_policy = RetryPolicy(
    attempts=settings.ai_retry_attempts,
    initial_delay=settings.ai_retry_backoff_base,
    max_delay=settings.ai_retry_backoff_max,
    backoff_factor=2.0,
    jitter=0.2,
    retry_exceptions=(httpx.TransportError, httpx.HTTPError),
)


class AIServiceError(Exception):
    """Raised when an AI provider call fails or returns invalid data."""


class AIProviderType(str, Enum):
    OPENAI = "openai"
    OLLAMA = "ollama"


@dataclass
class AIResponse:
    provider: str
    model: str
    text: str
    metadata: dict[str, Any] | None = None


class BaseAIProvider(ABC):
    def __init__(self, settings: Any) -> None:
        self.settings = settings
        self.timeout = httpx.Timeout(60.0, connect=10.0)

    @abstractmethod
    async def complete(self, messages: list[dict[str, str]], **kwargs: Any) -> AIResponse:
        raise NotImplementedError

    @abstractmethod
    async def stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        raise NotImplementedError


class OpenAIProvider(BaseAIProvider):
    def __init__(self, settings: Any) -> None:
        super().__init__(settings)
        if not settings.openai_api_key:
            raise AIServiceError("OPENAI_API_KEY must be configured for OpenAI provider.")
        self.api_key = settings.openai_api_key
        self.api_base = settings.openai_api_base.rstrip("/")
        self.model = settings.openai_model
        self.temperature = settings.ai_temperature
        self.max_tokens = settings.ai_max_tokens

    @retry_async(policy=ai_retry_policy)
    async def complete(self, messages: list[dict[str, str]], **kwargs: Any) -> AIResponse:
        start_time = time.time()
        APILogger.log_ai("request_started", provider=self.model, model=self.model, details={"stream": False})
        payload = self._build_payload(messages, stream=False, **kwargs)
        url = f"{self.api_base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, headers=headers, json=payload)
                await self._raise_for_status(response)
                data = response.json()
            content = self._extract_openai_text(data)
            metadata = {"usage": data.get("usage", {})}
            duration = time.time() - start_time
            
            # Record metrics
            record_ai_request(AIProviderType.OPENAI.value, self.model, "complete", duration, status="success")
            
            # Record token usage if available
            usage = metadata.get("usage", {})
            if usage:
                record_ai_token_usage(AIProviderType.OPENAI.value, self.model, "prompt", usage.get("prompt_tokens", 0))
                record_ai_token_usage(AIProviderType.OPENAI.value, self.model, "completion", usage.get("completion_tokens", 0))
                record_ai_token_usage(AIProviderType.OPENAI.value, self.model, "total", usage.get("total_tokens", 0))
            
            APILogger.log_ai("request_succeeded", provider=AIProviderType.OPENAI.value, model=self.model, details={"usage": metadata.get("usage", {})})
            return AIResponse(provider=AIProviderType.OPENAI.value, model=self.model, text=content, metadata=metadata)
        except Exception as exc:
            duration = time.time() - start_time
            record_ai_request(AIProviderType.OPENAI.value, self.model, "complete", duration, status="error")
            raise

    async def stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        start_time = time.time()
        APILogger.log_ai("stream_started", provider=self.model, model=self.model)
        payload = self._build_payload(messages, stream=True, **kwargs)
        url = f"{self.api_base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream("POST", url, headers=headers, json=payload) as response:
                    await self._raise_for_status(response)
                    async for line in response.aiter_lines():
                        if not line or line.strip() == "[DONE]":
                            continue
                        if line.startswith("data:"):
                            raw = line[len("data:") :].strip()
                            if raw == "[DONE]":
                                break
                            try:
                                event = json.loads(raw)
                            except json.JSONDecodeError:
                                continue
                            for choice in event.get("choices", []):
                                delta = choice.get("delta", {}).get("content", "")
                                if delta:
                                    yield delta
            duration = time.time() - start_time
            record_ai_request(AIProviderType.OPENAI.value, self.model, "stream", duration, status="success")
            APILogger.log_ai("stream_completed", provider=AIProviderType.OPENAI.value, model=self.model)
        except Exception as exc:
            duration = time.time() - start_time
            record_ai_stream_error(AIProviderType.OPENAI.value, self.model)
            record_ai_request(AIProviderType.OPENAI.value, self.model, "stream", duration, status="error")
            raise

    def _build_payload(self, messages: list[dict[str, str]], stream: bool, **kwargs: Any) -> dict[str, Any]:
        return {
            "model": kwargs.get("model", self.model),
            "messages": messages,
            "temperature": kwargs.get("temperature", self.temperature),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "stream": stream,
            "n": 1,
        }

    @staticmethod
    def _extract_openai_text(data: dict[str, Any]) -> str:
        choices = data.get("choices", [])
        if not choices:
            raise AIServiceError("OpenAI returned an empty choices array.")

        text = ""
        for choice in choices:
            message = choice.get("message", {})
            text += message.get("content", "")
        return text.strip()

    @staticmethod
    async def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code >= 400:
            body = response.text
            raise AIServiceError(f"OpenAI request failed ({response.status_code}): {body}")


class OllamaProvider(BaseAIProvider):
    def __init__(self, settings: Any) -> None:
        super().__init__(settings)
        self.base_url = settings.ollama_url.rstrip("/")
        self.model = settings.ollama_model
        self.temperature = settings.ollama_temperature
        self.max_tokens = settings.ollama_max_tokens

    @retry_async(policy=ai_retry_policy)
    async def complete(self, messages: list[dict[str, str]], **kwargs: Any) -> AIResponse:
        start_time = time.time()
        payload = self._build_payload(messages, stream=False, **kwargs)
        url = f"{self.base_url}/v1/generate"

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                await self._raise_for_status(response)
                data = response.json()
            content = self._extract_ollama_text(data)
            duration = time.time() - start_time
            
            # Record metrics
            record_ai_request(AIProviderType.OLLAMA.value, self.model, "complete", duration, status="success")
            
            APILogger.log_ai("request_succeeded", provider=AIProviderType.OLLAMA.value, model=self.model)
            return AIResponse(provider=AIProviderType.OLLAMA.value, model=self.model, text=content, metadata={"complete_response": data})
        except Exception as exc:
            duration = time.time() - start_time
            record_ai_request(AIProviderType.OLLAMA.value, self.model, "complete", duration, status="error")
            raise

    async def stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        start_time = time.time()
        APILogger.log_ai("stream_started", provider=self.model, model=self.model)
        payload = self._build_payload(messages, stream=True, **kwargs)
        url = f"{self.base_url}/v1/generate"

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream("POST", url, json=payload) as response:
                    await self._raise_for_status(response)
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        try:
                            event = json.loads(line)
                        except json.JSONDecodeError:
                            continue

                        if event.get("error"):
                            APILogger.log_ai("stream_error", provider=AIProviderType.OLLAMA.value, model=self.model, details={"error": event.get("error")})
                            raise AIServiceError(f"Ollama stream error: {event.get('error')}")

                        if event.get("type") == "response.delta":
                            delta = event.get("delta", {}).get("content", "")
                            if delta:
                                yield delta
                        elif event.get("response"):
                            yield event.get("response", "")
                        elif event.get("type") == "response.complete":
                            break
            duration = time.time() - start_time
            record_ai_request(AIProviderType.OLLAMA.value, self.model, "stream", duration, status="success")
        except Exception as exc:
            duration = time.time() - start_time
            record_ai_stream_error(AIProviderType.OLLAMA.value, self.model)
            record_ai_request(AIProviderType.OLLAMA.value, self.model, "stream", duration, status="error")
            raise

    def _build_payload(self, messages: list[dict[str, str]], stream: bool, **kwargs: Any) -> dict[str, Any]:
        return {
            "model": kwargs.get("model", self.model),
            "prompt": self._build_prompt(messages),
            "temperature": kwargs.get("temperature", self.temperature),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "stream": stream,
        }

    @staticmethod
    def _build_prompt(messages: list[dict[str, str]]) -> str:
        segments: list[str] = []
        for message in messages:
            role = message.get("role", "user")
            content = message.get("content", "")
            normalized_role = role.lower()
            if normalized_role == "system":
                segments.append(f"System: {content}")
            elif normalized_role == "assistant":
                segments.append(f"Assistant: {content}")
            else:
                segments.append(f"User: {content}")

        segments.append("Assistant:")
        return "\n".join(segments)

    @staticmethod
    def _extract_ollama_text(data: dict[str, Any]) -> str:
        if "content" in data:
            if isinstance(data["content"], list):
                text = ""
                for item in data["content"]:
                    if isinstance(item, dict) and item.get("type") == "output_text":
                        text += item.get("text", "")
                if text:
                    return text.strip()
        if response := data.get("response"):
            return str(response).strip()
        raise AIServiceError("Ollama returned an invalid completion response.")

    @staticmethod
    async def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code >= 400:
            body = response.text
            raise AIServiceError(f"Ollama request failed ({response.status_code}): {body}")


class AIService:
    def __init__(self, settings: Any | None = None) -> None:
        self.settings = settings or get_settings()
        self.provider = self._create_provider()
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=self.settings.circuit_breaker_failure_threshold,
            recovery_timeout=self.settings.circuit_breaker_recovery_timeout_seconds,
            minimum_requests=self.settings.circuit_breaker_min_calls,
        )

    def _create_provider(self) -> BaseAIProvider:
        provider_name = self.settings.ai_provider.strip().lower()
        if provider_name == AIProviderType.OPENAI.value:
            return OpenAIProvider(self.settings)
        if provider_name == AIProviderType.OLLAMA.value:
            return OllamaProvider(self.settings)
        raise AIServiceError(
            f"Unsupported AI provider '{self.settings.ai_provider}'. "
            f"Supported providers: {[p.value for p in AIProviderType]}"
        )

    @staticmethod
    def _normalize_messages(messages: Iterable[dict[str, str]]) -> list[dict[str, str]]:
        normalized: list[dict[str, str]] = []
        for message in messages:
            normalized.append(
                {
                    "role": message.get("role", "user"),
                    "content": str(message.get("content", "")),
                }
            )
        return normalized

    def build_messages(
        self,
        user_input: str,
        history: Iterable[dict[str, str]] | None = None,
        additional_context: str | None = None,
    ) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        if self.settings.ai_system_prompt:
            messages.append({"role": "system", "content": self.settings.ai_system_prompt})
        if additional_context:
            messages.append({"role": "system", "content": additional_context})
        if history:
            messages.extend(self._normalize_messages(history))
        messages.append({"role": "user", "content": user_input})
        return messages

    async def _wrap_stream(self, stream_iterator: AsyncIterator[str]) -> AsyncIterator[str]:
        try:
            async for chunk in stream_iterator:
                yield chunk
        except Exception as exc:
            self.circuit_breaker.record_failure()
            APILogger.log_ai("stream_failed", details={"error": str(exc)})
            raise AIServiceError(f"AI stream failed: {exc}") from exc
        else:
            self.circuit_breaker.record_success()


    async def create_response(
        self,
        user_input: str,
        history: Iterable[dict[str, str]] | None = None,
        additional_context: str | None = None,
        stream: bool = False,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> AIResponse | AsyncIterator[str]:
        messages = self.build_messages(user_input, history=history, additional_context=additional_context)
        if stream:
            if not self.circuit_breaker.allow_request():
                raise AIServiceError("AI provider temporarily unavailable; circuit breaker is open")
            return self._wrap_stream(
                self.provider.stream(
                    messages,
                    max_tokens=max_tokens or self.settings.ai_max_tokens,
                    temperature=temperature or self.settings.ai_temperature,
                )
            )
        return await self.circuit_breaker.call(
            self.provider.complete,
            messages,
            max_tokens=max_tokens or self.settings.ai_max_tokens,
            temperature=temperature or self.settings.ai_temperature,
        )
