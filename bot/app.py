"""Chat UI for the policy RAG demo. From the repo root:

    scripts/start.sh
"""

import sys
from pathlib import Path

import chainlit as cl
from chainlit.chat_context import chat_context

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bot.client import (  # noqa: E402
    SUGGESTIONS,
    answer_question,
    assistant_text,
    policy_file,
    source_file,
)


@cl.set_starters
async def set_starters():
    # https://docs.chainlit.io/concepts/starters
    return [cl.Starter(label=question, message=question) for question in SUGGESTIONS]


@cl.action_callback("open_source")
async def open_source(action: cl.Action):
    # A side element opens the right-hand pane and shifts the thread left.
    # Chainlit opens that pane as soon as a side element exists, so the file
    # is attached only after the source control is clicked.
    # https://docs.chainlit.io/api-reference/elements/text
    cited = policy_file(str(action.payload.get("source") or ""))
    if cited is None:
        return
    element = cl.Text(name=cited.name, path=str(cited), display="side")
    for message in chat_context.get():
        if message.id == action.forId:
            message.elements = [element]
            await message.update()
            return


@cl.on_message
async def on_message(message: cl.Message):
    question = message.content.strip()
    if not question:
        return

    # https://docs.chainlit.io/api-reference/make-async
    result = await cl.make_async(answer_question)(question)
    actions = []
    cited = source_file(result)
    if cited is not None:
        # https://docs.chainlit.io/api-reference/action
        actions.append(
            cl.Action(
                name="open_source",
                label=cited.name,
                tooltip="Open the source",
                payload={"source": cited.name},
                icon="file-text",
            )
        )

    await cl.Message(content=assistant_text(result), actions=actions).send()
