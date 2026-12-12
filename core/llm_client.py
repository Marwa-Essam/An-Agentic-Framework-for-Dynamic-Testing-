"""One interface for all LLM calls.

  StubLLM  - deterministic, offline, NO model involved. Only for testing the plumbing/demo.
             Anything produced in stub mode must NEVER be reported as an LLM result.
  GroqLLM  - real model through Groq's OpenAI-compatible endpoint.

Run  `python -m core.llm_client`  to list the model names your key can actually use.
"""
import os, re


class StubLLM:
    mode = "stub"

    def complete(self, system: str, user: str) -> str:
        eps = re.findall(r"^ENDPOINT: (\w+) (\S+)", user, flags=re.M)
        auth = re.search(r"AUTH_PREFIX: (\w+)", user)
        out = ["import httpx", "", "TIMEOUT = 2.0", ""]
        for method, path in eps:
            slug = re.sub(r"\W+", "_", f"{method}_{path}").strip("_").lower()
            url = re.sub(r"\{[^}]+\}", "order-001", path)
            if method == "DELETE":
                parent = path.rsplit("/", 1)[0]
                out += [f"def test_{slug}_happy(base_url, auth_headers):",
                        f"    c = httpx.post(base_url + '{parent}', headers=auth_headers, timeout=TIMEOUT,",
                        "                   json={'trainNumber': 'G1234', 'from': 'Shanghai', 'to': 'Beijing'})",
                        "    assert c.status_code == 200, f'{c.status_code} {c.text}'",
                        "    oid = c.json()['data']['id']",
                        f"    r = httpx.delete(base_url + '{parent}/' + oid, headers=auth_headers, timeout=TIMEOUT)",
                        "    assert r.status_code == 200, f'{r.status_code} {r.text}'", ""]
            elif method == "POST":
                out += [f"def test_{slug}_happy(base_url, auth_headers):",
                        f"    r = httpx.post(base_url + '{path}', headers=auth_headers, timeout=TIMEOUT,",
                        "                   json={'trainNumber': 'G1234', 'from': 'Shanghai', 'to': 'Beijing'})",
                        "    assert r.status_code == 200, f'{r.status_code} {r.text}'", "",
                        f"def test_{slug}_missing_fields(base_url, auth_headers):",
                        f"    r = httpx.post(base_url + '{path}', headers=auth_headers, timeout=TIMEOUT, json={{}})",
                        "    assert r.status_code == 400, f'{r.status_code} {r.text}'", ""]
            else:
                out += [f"def test_{slug}_happy(base_url, auth_headers):",
                        f"    r = httpx.{method.lower()}(base_url + '{url}', headers=auth_headers, timeout=TIMEOUT)",
                        "    assert r.status_code == 200, f'{r.status_code} {r.text}'", ""]
            out += [f"def test_{slug}_no_auth(base_url):",
                    f"    r = httpx.request('{method}', base_url + '{url}', timeout=TIMEOUT)",
                    "    assert r.status_code == 401, f'{r.status_code} {r.text}'", ""]
        return "\n".join(out)


class GroqLLM:
    mode = "groq"

    def __init__(self, model: str | None = None):
        from openai import OpenAI
        from dotenv import load_dotenv
        load_dotenv()
        self.model = model or os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
        self.client = OpenAI(api_key=os.environ["GROQ_API_KEY"],
                             base_url="https://api.groq.com/openai/v1")
        self.tokens = 0                         # running total -> real cost numbers

    def complete(self, system: str, user: str) -> str:
        r = self.client.chat.completions.create(
            model=self.model, temperature=0.2, max_tokens=1200,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        self.tokens += r.usage.total_tokens
        return r.choices[0].message.content


def make_llm(mode: str):
    return GroqLLM() if mode == "groq" else StubLLM()


if __name__ == "__main__":                       # python -m core.llm_client
    from openai import OpenAI
    from dotenv import load_dotenv
    load_dotenv()
    c = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")
    print("\n".join(sorted(m.id for m in c.models.list().data)))
