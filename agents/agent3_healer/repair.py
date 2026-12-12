"""Produce a candidate patch for one source file.

RuleBasedRepairer : deterministic string-literal substitution driven by the detected drift.
LLMRepairer       : same job through an LLM (NOT exercised in the sandbox; try it with --llm groq).
Both go through the SAME safety gate, so the LLM cannot change anything the rules would not allow."""
import ast, re


class RuleBasedRepairer:
    name = "rules"

    def repair(self, source: str, changes: list) -> str:
        class T(ast.NodeTransformer):
            def visit_Constant(self, node):
                if isinstance(node.value, str):
                    v = node.value
                    for c in changes: v = v.replace(c.old, c.new)
                    if v != node.value: return ast.copy_location(ast.Constant(v), node)
                return node
        return ast.unparse(ast.fix_missing_locations(T().visit(ast.parse(source)))) + "\n"


class LLMRepairer:
    name = "llm"

    def __init__(self, llm): self.llm = llm

    def repair(self, source: str, changes: list) -> str:
        desc = "\n".join(f"- replace {c.old!r} with {c.new!r} ({c.kind})" for c in changes)
        sys_p = ("You repair pytest files after an API contract change. Change ONLY string literals "
                 "as listed. Do not add/remove tests, asserts or imports. Return only Python code.")
        out = self.llm.complete(sys_p, f"CHANGES:\n{desc}\n\nFILE:\n{source}")
        return re.sub(r"^```(?:python)?\s*|\s*```$", "", out.strip(), flags=re.M).strip() + "\n"
