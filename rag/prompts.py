from llama_index.core.prompts import PromptTemplate

ABSTAIN_ANSWER = (
    "I could not find that in the available documents. "
    "Please reach out to customercare@jitu.com."
)

QA_PROMPT = PromptTemplate(
    "Context from policy documents is below. Each block starts with "
    "[Document: <file_name>].\n"
    "---------------------\n"
    "{context_str}\n"
    "---------------------\n"
    "Answer using only the context. Do not invent, guess, or use outside knowledge.\n"
    "A vaguely related passage is not an answer. If the documents do not state "
    "the fact the question asks for, abstain.\n"
    "Keep a grounded answer to 1-3 short sentences.\n"
    "Respond in exactly this format and nothing else:\n"
    "Answer: <concise answer>\n"
    "Source: <one file_name>\n"
    "Name only the single document the answer comes from.\n"
    "If the answer is not in the context, respond with exactly this and no Source line:\n"
    f"Answer: {ABSTAIN_ANSWER}\n"
    "Query: {query_str}\n"
)

REFINE_PROMPT = PromptTemplate(
    "The original query is: {query_str}\n"
    "We have an existing answer: {existing_answer}\n"
    "We have the opportunity to refine the answer with more context below.\n"
    "---------------------\n"
    "{context_msg}\n"
    "---------------------\n"
    "Update the answer only when this context directly states the fact asked for. "
    "Do not invent, guess, or use outside knowledge. A vaguely related passage "
    "is not an answer; abstain instead.\n"
    "Keep a grounded answer to 1-3 short sentences.\n"
    "Respond in exactly this format and nothing else:\n"
    "Answer: <concise answer>\n"
    "Source: <one file_name>\n"
    "Name only the single document the answer comes from.\n"
    "If the context is not useful or does not contain the answer, respond with exactly this and no Source line:\n"
    f"Answer: {ABSTAIN_ANSWER}\n"
)
