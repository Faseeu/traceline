import os

from groq import Groq


def groq_complete(system: str, user: str) -> str:
    """The only place that talks to Groq."""
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    reply = client.chat.completions.create(
        model=os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b"),
        temperature=0,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return reply.choices[0].message.content or ""
