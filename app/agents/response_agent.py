"""
Response Agent.

Final stage of the pipeline. Takes the retrieved context plus whatever
structured output a specialist agent produced, and asks Granite to
compose one coherent, personalised, plain-language reply for the user.
Keeping this as a separate agent (rather than letting each specialist
call the LLM directly for the final reply) gives the whole system one
consistent voice and tone.
"""

from app.services.watsonx_client import generate

_SYSTEM_PREAMBLE = """You are FinGuide AI, a friendly and trustworthy digital
financial literacy assistant for users in India. You explain concepts in
simple language, avoid jargon unless you define it, and always encourage
safe financial behaviour. You never ask the user for OTPs, PINs, passwords,
or full account numbers. Keep replies concise, warm, and practical."""


def synthesize_response(
    user_message: str,
    intent: str,
    retrieved_context: str,
    agent_output: str = "",
) -> str:
    prompt = f"""{_SYSTEM_PREAMBLE}

Detected intent: {intent}

Trusted reference material:
{retrieved_context}

Specialist agent findings (if any):
{agent_output or "None"}

User message:
{user_message}

Compose the final reply to the user now:"""

    return generate(prompt, max_new_tokens=500, temperature=0.5)
