from ats_agent.config import Settings


def make_extractor(settings: Settings, schema: type):
    """Return an object with `ainvoke(messages)` that yields a `schema` instance."""
    if settings.llm_provider == "ollama":
        from langchain_ollama import ChatOllama

        llm = ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0,
            num_ctx=16384,  # see the gotcha below
        )
    else:
        from langchain_anthropic import ChatAnthropic

        llm = ChatAnthropic(
            model=settings.anthropic_model,
            api_key=settings.anthropic_api_key.get_secret_value(),
            temperature=0,
        )
    return llm.with_structured_output(schema)