# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
# Kept exactly as given in the brief. Only call_llm() is implemented (Gemini, LARGE model).
import glob, time, json

from common.config import model_name, temperature
from common.llm.gemini import GeminiClient

def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*")):
        text += open(path, encoding="utf-8").read() + "\n"
    return text

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""

_client = None

def call_llm(system, user):
    """Plug in your provider here (Claude, OpenAI, Gemini, Groq...).
    Must return: (answer_text, input_tokens, output_tokens).
    Most provider responses include token usage; use those numbers."""
    global _client
    if _client is None:
        _client = GeminiClient()
    r = _client.generate(model=model_name("large"), system=system, user=user,
                         temperature=temperature())
    # output_tokens includes Gemini "thinking" tokens, because they are billed as output.
    call_llm.served_model = r.served_model  # read by scripts/run_baseline.py (redirect check)
    return r.text, r.input_tokens, r.output_tokens

def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {"question": question, "answer": text,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "latency_s": round(time.time() - start, 2)}

if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = [answer(q) for q in questions]
    json.dump(results, open("results_baseline.json", "w"), indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
