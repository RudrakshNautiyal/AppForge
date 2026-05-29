
import google.generativeai as genai
import asyncio
import os

genai.configure(api_key="AIzaSyCP2YctCwrYGAvy3PYC_8Yht7FEd8Aqj2k")
MODEL = "gemini-2.0-flash"


async def call_llm(
    system: str,
    user: str,
    temperature: float = 0.1,
    max_tokens: int = 2000,
) -> str:
    full_prompt = f"{system}\n\n{user}"

    for attempt in range(3):
        try:
            loop = asyncio.get_event_loop()
            model = genai.GenerativeModel(
                MODEL,
                generation_config=genai.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                )
            )
            response = await loop.run_in_executor(
                None,
                lambda: model.generate_content(full_prompt)
            )
            return response.text

        except Exception as e:
            if attempt < 2:
                await asyncio.sleep(2 ** attempt)
            else:
                raise RuntimeError(f"Gemini API error after 3 attempts: {e}") from e