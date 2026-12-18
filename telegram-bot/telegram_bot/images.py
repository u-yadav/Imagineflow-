from urllib.parse import quote, urlencode

DEFAULT_MODEL = "flux"
DEFAULT_WIDTH = 768
DEFAULT_HEIGHT = 768


def build_pollinations_url(
    prompt: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    model: str = DEFAULT_MODEL,
    nologo: bool = True,
    seed: int | None = None,
) -> str:
    params: dict[str, str | int] = {
        "width": width,
        "height": height,
        "model": model,
        "nologo": str(nologo).lower(),
    }
    if seed is not None:
        params["seed"] = seed
    encoded_prompt = quote(prompt.strip(), safe="")
    return f"https://image.pollinations.ai/prompt/{encoded_prompt}?{urlencode(params)}"
