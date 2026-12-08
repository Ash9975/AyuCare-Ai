"""LLM Service with configurable providers."""
import os
import json
import asyncio
from typing import Optional, List, Dict, Any, AsyncGenerator
from dataclasses import dataclass
from enum import Enum
import httpx
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic


class LLMProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OPENROUTER = "openrouter"
    LOCAL = "local"


@dataclass
class LLMConfig:
    """LLM configuration."""
    provider: LLMProvider
    model: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4000
    timeout: int = 60


class LLMMessage:
    """Standardized message format."""
    def __init__(self, role: str, content: str, name: str = None, tool_calls: List = None, tool_call_id: str = None):
        self.role = role
        self.content = content
        self.name = name
        self.tool_calls = tool_calls
        self.tool_call_id = tool_call_id

    def to_dict(self) -> dict:
        d = {"role": self.role, "content": self.content}
        if self.name:
            d["name"] = self.name
        if self.tool_calls:
            d["tool_calls"] = self.tool_calls
        if self.tool_call_id:
            d["tool_call_id"] = self.tool_call_id
        return d


class LLMResponse:
    """Standardized response format."""
    def __init__(self, content: str, tool_calls: List = None, finish_reason: str = None, usage: dict = None, model: str = None):
        self.content = content
        self.tool_calls = tool_calls
        self.finish_reason = finish_reason
        self.usage = usage
        self.model = model


class LLMService:
    """Unified LLM service with multiple provider support."""

    def __init__(self, config: LLMConfig = None):
        self.config = config or self._load_default_config()
        self._client = None
        self._init_client()

    def _load_default_config(self) -> LLMConfig:
        """Load configuration from environment."""
        provider_str = os.getenv("LLM_PROVIDER", "openai").lower()
        provider = LLMProvider(provider_str) if provider_str in [p.value for p in LLMProvider] else LLMProvider.OPENAI

        if provider == LLMProvider.OPENAI:
            model = os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview")
            api_key = os.getenv("OPENAI_API_KEY")
            base_url = os.getenv("OPENAI_BASE_URL")
        elif provider == LLMProvider.ANTHROPIC:
            model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
            api_key = os.getenv("ANTHROPIC_API_KEY")
            base_url = None
        elif provider == LLMProvider.OPENROUTER:
            model = os.getenv("OPENROUTER_MODEL", "openai/gpt-4-turbo-preview")
            api_key = os.getenv("OPENROUTER_API_KEY")
            base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
        else:
            model = os.getenv("LOCAL_MODEL", "llama3")
            api_key = None
            base_url = os.getenv("LOCAL_BASE_URL", "http://localhost:11434/v1")

        return LLMConfig(
            provider=provider,
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4000")),
            timeout=int(os.getenv("LLM_TIMEOUT", "60")),
        )

    def _init_client(self):
        """Initialize the appropriate client."""
        if self.config.provider == LLMProvider.OPENAI:
            self._client = AsyncOpenAI(
                api_key=self.config.api_key,
                base_url=self.config.base_url,
                timeout=self.config.timeout,
            )
        elif self.config.provider == LLMProvider.ANTHROPIC:
            self._client = AsyncAnthropic(
                api_key=self.config.api_key,
                timeout=self.config.timeout,
            )
        elif self.config.provider == LLMProvider.OPENROUTER:
            self._client = AsyncOpenAI(
                api_key=self.config.api_key or "",
                base_url=self.config.base_url,
                timeout=self.config.timeout,
            )
        else:  # Local (OpenAI-compatible)
            self._client = AsyncOpenAI(
                api_key=self.config.api_key or "dummy",
                base_url=self.config.base_url,
                timeout=self.config.timeout,
            )

    async def chat(
        self,
        messages: List[LLMMessage],
        temperature: float = None,
        max_tokens: int = None,
        tools: List[dict] = None,
        tool_choice: str = "auto",
        stream: bool = False,
    ) -> LLMResponse:
        """Chat completion."""
        temp = temperature if temperature is not None else self.config.temperature
        max_tok = max_tokens if max_tokens is not None else self.config.max_tokens

        msg_dicts = [m.to_dict() for m in messages]

        if self.config.provider == LLMProvider.ANTHROPIC:
            return await self._chat_anthropic(msg_dicts, temp, max_tok, tools, tool_choice, stream)
        else:
            return await self._chat_openai(msg_dicts, temp, max_tok, tools, tool_choice, stream)

    async def _chat_openai(
        self,
        messages: List[dict],
        temperature: float,
        max_tokens: int,
        tools: List[dict],
        tool_choice: str,
        stream: bool,
    ) -> LLMResponse:
        """OpenAI-compatible chat completion."""
        kwargs = {
            "model": self.config.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = tool_choice

        if stream:
            # For streaming, return async generator
            stream_response = await self._client.chat.completions.create(**kwargs)
            return stream_response

        response = await self._client.chat.completions.create(**kwargs)
        choice = response.choices[0]

        return LLMResponse(
            content=choice.message.content or "",
            tool_calls=choice.message.tool_calls,
            finish_reason=choice.finish_reason,
            usage=response.usage.model_dump() if response.usage else None,
            model=response.model,
        )

    async def _chat_anthropic(
        self,
        messages: List[dict],
        temperature: float,
        max_tokens: int,
        tools: List[dict],
        tool_choice: str,
        stream: bool,
    ) -> LLMResponse:
        """Anthropic chat completion."""
        # Convert messages format
        system_message = None
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_message = msg["content"]
            else:
                anthropic_messages.append({"role": msg["role"], "content": msg["content"]})

        kwargs = {
            "model": self.config.model,
            "messages": anthropic_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }
        if system_message:
            kwargs["system"] = system_message

        if tools:
            # Convert OpenAI tools to Anthropic format
            kwargs["tools"] = self._convert_tools_anthropic(tools)

        if stream:
            stream_response = await self._client.messages.create(**kwargs)
            return stream_response

        response = await self._client.messages.create(**kwargs)

        # Convert response
        content = ""
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "type": "function",
                    "function": {
                        "name": block.name,
                        "arguments": json.dumps(block.input),
                    },
                })

        return LLMResponse(
            content=content,
            tool_calls=tool_calls if tool_calls else None,
            finish_reason=response.stop_reason,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            } if response.usage else None,
            model=response.model,
        )

    def _convert_tools_anthropic(self, tools: List[dict]) -> List[dict]:
        """Convert OpenAI tool format to Anthropic."""
        anthropic_tools = []
        for tool in tools:
            if tool.get("type") == "function":
                func = tool["function"]
                anthropic_tools.append({
                    "name": func["name"],
                    "description": func.get("description", ""),
                    "input_schema": func.get("parameters", {"type": "object", "properties": {}}),
                })
        return anthropic_tools

    async def chat_stream(
        self,
        messages: List[LLMMessage],
        temperature: float = None,
        max_tokens: int = None,
        tools: List[dict] = None,
        tool_choice: str = "auto",
    ) -> AsyncGenerator[str, None]:
        """Streaming chat completion."""
        temp = temperature if temperature is not None else self.config.temperature
        max_tok = max_tokens if max_tokens is not None else self.config.max_tokens

        msg_dicts = [m.to_dict() for m in messages]

        if self.config.provider == LLMProvider.ANTHROPIC:
            async for chunk in self._stream_anthropic(msg_dicts, temp, max_tok, tools, tool_choice):
                yield chunk
        else:
            async for chunk in self._stream_openai(msg_dicts, temp, max_tok, tools, tool_choice):
                yield chunk

    async def _stream_openai(
        self,
        messages: List[dict],
        temperature: float,
        max_tokens: int,
        tools: List[dict],
        tool_choice: str,
    ) -> AsyncGenerator[str, None]:
        """OpenAI streaming."""
        kwargs = {
            "model": self.config.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = tool_choice

        stream = await self._client.chat.completions.create(**kwargs)
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def _stream_anthropic(
        self,
        messages: List[dict],
        temperature: float,
        max_tokens: int,
        tools: List[dict],
        tool_choice: str,
    ) -> AsyncGenerator[str, None]:
        """Anthropic streaming."""
        system_message = None
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_message = msg["content"]
            else:
                anthropic_messages.append({"role": msg["role"], "content": msg["content"]})

        kwargs = {
            "model": self.config.model,
            "messages": anthropic_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        if system_message:
            kwargs["system"] = system_message

        if tools:
            kwargs["tools"] = self._convert_tools_anthropic(tools)

        stream = await self._client.messages.create(**kwargs)
        async for chunk in stream:
            if chunk.type == "content_block_delta" and chunk.delta.type == "text_delta":
                yield chunk.delta.text

    def estimate_tokens(self, text: str) -> int:
        """Rough token estimation (4 chars per token)."""
        return len(text) // 4

    def get_config(self) -> LLMConfig:
        """Get current configuration."""
        return self.config


# Global service instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create global LLM service."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


def set_llm_service(service: LLMService):
    """Set global LLM service (for testing)."""
    global _llm_service
    _llm_service = service