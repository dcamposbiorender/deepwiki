"""Anthropic ModelClient integration for direct API access."""

from typing import Dict, Any
import logging
import aiohttp
import os

from adalflow.core.model_client import ModelClient
from adalflow.core.types import (
    CompletionUsage,
    ModelType,
    GeneratorOutput,
)

log = logging.getLogger(__name__)

# Get API key from environment
ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY')


class AnthropicClient(ModelClient):
    """A component wrapper for the Anthropic API client.

    Anthropic provides Claude models through their Messages API.
    This client uses the API directly without the official SDK to maintain
    consistency with other DeepWiki clients.

    Visit https://docs.anthropic.com/en/api for more details.

    Example:
        ```python
        from api.anthropic_client import AnthropicClient

        client = AnthropicClient()
        generator = adal.Generator(
            model_client=client,
            model_kwargs={"model": "claude-opus-4-5-20251101"}
        )
        ```
    """

    def __init__(self, *args, **kwargs) -> None:
        """Initialize the Anthropic client."""
        super().__init__(*args, **kwargs)
        self.sync_client = self.init_sync_client()
        self.async_client = None

    def init_sync_client(self):
        """Initialize the synchronous Anthropic client."""
        api_key = ANTHROPIC_API_KEY
        if not api_key:
            log.warning("ANTHROPIC_API_KEY not configured")

        return {
            "api_key": api_key,
            "base_url": "https://api.anthropic.com/v1"
        }

    def init_async_client(self):
        """Initialize the asynchronous Anthropic client."""
        api_key = ANTHROPIC_API_KEY
        if not api_key:
            log.warning("ANTHROPIC_API_KEY not configured")

        return {
            "api_key": api_key,
            "base_url": "https://api.anthropic.com/v1"
        }

    def convert_inputs_to_api_kwargs(
        self, input: Any, model_kwargs: Dict = None, model_type: ModelType = None
    ) -> Dict:
        """Convert AdalFlow inputs to Anthropic API format."""
        model_kwargs = model_kwargs or {}

        if model_type == ModelType.LLM:
            messages = []

            # Convert input to messages format
            if isinstance(input, str):
                messages = [{"role": "user", "content": input}]
            elif isinstance(input, list) and all(isinstance(msg, dict) for msg in input):
                messages = input
            else:
                raise ValueError(f"Unsupported input format for Anthropic: {type(input)}")

            log.info(f"Messages for Anthropic: {messages}")

            # Anthropic API format - note: temperature and top_p cannot both be set
            model = model_kwargs.pop("model", "claude-opus-4-5-20251101")
            max_tokens = model_kwargs.pop("max_tokens", 8192)
            temperature = model_kwargs.pop("temperature", None)
            # Remove top_p if temperature is set (Anthropic doesn't allow both)
            model_kwargs.pop("top_p", None)

            api_kwargs = {
                "model": model,
                "messages": messages,
                "max_tokens": max_tokens,
            }

            # Only add temperature if specified
            if temperature is not None:
                api_kwargs["temperature"] = temperature

            return api_kwargs

        elif model_type == ModelType.EMBEDDING:
            raise NotImplementedError("Anthropic client does not support embeddings")

        else:
            raise ValueError(f"Unsupported model type: {model_type}")

    async def acall(self, api_kwargs: Dict = None, model_type: ModelType = None) -> Any:
        """Make an asynchronous call to the Anthropic API."""
        if not self.async_client:
            self.async_client = self.init_async_client()

        # Check if API key is set
        if not self.async_client.get("api_key"):
            error_msg = "ANTHROPIC_API_KEY not configured. Please set this environment variable to use Anthropic."
            log.error(error_msg)

            async def error_generator():
                yield error_msg
            return error_generator()

        api_kwargs = api_kwargs or {}

        if model_type == ModelType.LLM:
            # Prepare headers for Anthropic
            headers = {
                "x-api-key": self.async_client['api_key'],
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            }

            # Use non-streaming mode
            api_kwargs["stream"] = False

            try:
                log.info(f"Making async Anthropic API call to {self.async_client['base_url']}/messages")
                log.info(f"Request body model: {api_kwargs.get('model')}")

                async with aiohttp.ClientSession() as session:
                    try:
                        async with session.post(
                            f"{self.async_client['base_url']}/messages",
                            headers=headers,
                            json=api_kwargs,
                            timeout=120  # Longer timeout for Opus
                        ) as response:
                            if response.status != 200:
                                error_text = await response.text()
                                log.error(f"Anthropic API error ({response.status}): {error_text}")

                                async def error_response_generator():
                                    yield f"Anthropic API error ({response.status}): {error_text}"
                                return error_response_generator()

                            data = await response.json()
                            log.info(f"Received response from Anthropic")

                            async def content_generator():
                                if "content" in data and len(data["content"]) > 0:
                                    # Anthropic returns content as a list of content blocks
                                    for block in data["content"]:
                                        if block.get("type") == "text":
                                            content = block.get("text", "")
                                            log.info("Successfully retrieved response from Anthropic")
                                            yield content
                                else:
                                    log.error(f"Unexpected response format: {data}")
                                    yield "Error: Unexpected response format from Anthropic API"

                            return content_generator()

                    except aiohttp.ClientError as e:
                        log.error(f"Connection error with Anthropic API: {str(e)}")

                        async def connection_error_generator():
                            yield f"Connection error with Anthropic API: {str(e)}"
                        return connection_error_generator()

            except Exception as e:
                log.error(f"Unexpected error calling Anthropic API: {str(e)}")

                async def unexpected_error_generator():
                    yield f"Unexpected error calling Anthropic API: {str(e)}"
                return unexpected_error_generator()

        else:
            error_msg = f"Unsupported model type: {model_type}"
            log.error(error_msg)

            async def model_type_error_generator():
                yield error_msg
            return model_type_error_generator()

    def _process_completion_response(self, data: Dict) -> GeneratorOutput:
        """Process a non-streaming completion response from Anthropic."""
        try:
            if not data.get("content"):
                raise ValueError(f"No content in Anthropic response: {data}")

            # Extract text from content blocks
            content = ""
            for block in data["content"]:
                if block.get("type") == "text":
                    content += block.get("text", "")

            # Extract usage information
            usage = None
            if "usage" in data:
                usage = CompletionUsage(
                    prompt_tokens=data["usage"].get("input_tokens", 0),
                    completion_tokens=data["usage"].get("output_tokens", 0),
                    total_tokens=data["usage"].get("input_tokens", 0) + data["usage"].get("output_tokens", 0)
                )

            return GeneratorOutput(
                data=content,
                usage=usage,
                raw_response=data
            )

        except Exception as e:
            log.error(f"Error processing Anthropic completion response: {str(e)}")
            raise
