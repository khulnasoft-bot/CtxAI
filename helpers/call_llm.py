from typing import Callable, TypedDict
import asyncio
import time
from helpers.logging_config import logger

from langchain.prompts import (
    ChatPromptTemplate,
    FewShotChatMessagePromptTemplate,
)

from langchain.schema import AIMessage
from langchain_core.messages import HumanMessage, SystemMessage

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.language_models.llms import BaseLLM


class Example(TypedDict):
    input: str
    output: str

async def _call_llm_with_retry(
    system: str,
    model: BaseChatModel | BaseLLM,
    message: str,
    examples: list[Example] = [],
    callback: Callable[[str], None] | None = None,
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0
):
    """Call LLM with exponential backoff retry."""
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            start_time = time.time()
            response = await _call_llm_once(system, model, message, examples, callback)
            duration_ms = (time.time() - start_time) * 1000

            logger.info(f"LLM call successful on attempt {attempt + 1}",
                       duration_ms=duration_ms, model=str(model))
            return response

        except Exception as e:
            last_exception = e
            duration_ms = (time.time() - start_time) * 1000 if 'start_time' in locals() else 0

            logger.warning(f"LLM call failed on attempt {attempt + 1}: {str(e)}",
                          duration_ms=duration_ms, model=str(model), exc_info=e)

            if attempt < max_retries:
                delay = min(base_delay * (2 ** attempt), max_delay)
                logger.info(f"Retrying LLM call in {delay}s")
                await asyncio.sleep(delay)
            else:
                logger.error(f"LLM call failed after {max_retries + 1} attempts")
                break

    raise last_exception

async def _call_llm_once(
    system: str,
    model: BaseChatModel | BaseLLM,
    message: str,
    examples: list[Example] = [],
    callback: Callable[[str], None] | None = None
):
    """Single LLM call attempt."""
    example_prompt = ChatPromptTemplate.from_messages(
        [
            HumanMessage(content="{input}"),
            AIMessage(content="{output}"),
        ]
    )

    few_shot_prompt = FewShotChatMessagePromptTemplate(
        example_prompt=example_prompt,
        examples=examples,  # type: ignore
        input_variables=[],
    )

    few_shot_prompt.format()

    final_prompt = ChatPromptTemplate.from_messages(
        [
            SystemMessage(content=system),
            few_shot_prompt,
            HumanMessage(content=message),
        ]
    )

    chain = final_prompt | model

    response = ""
    async for chunk in chain.astream({}):
        # await self.handle_intervention()  # wait for intervention and handle it, if paused

        if isinstance(chunk, str):
            content = chunk
        elif hasattr(chunk, "content"):
            content = str(chunk.content)
        else:
            content = str(chunk)

        if callback:
            callback(content)

        response += content

    return response

