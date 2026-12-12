"""IsSafe(original, patched, allowed_changes) -> (bool, reasons)

A patch is accepted ONLY if it is a pure string-literal substitution that a detected contract
change explains. Concretely, the two ASTs must have:
  1. identical structure (same node types, same order)  -> no added/removed asserts, calls, imports
  2. identical non-string constants                      -> status-code expectations cannot be weakened
  3. every differing string constant s_old -> s_new satisfies  s_old.replace(old, new) == s_new
     for at least one detected drift change (old, new)
Anything else is blocked and reported with a reason.
"""
import ast


def _nodes(tree):
    return list(ast.walk(tree))


def is_safe(original: str, patched: str, changes: list) -> tuple:
    reasons = []
    try:
        t_new = ast.parse(patched)
    except SyntaxError as e:
        return False, [f"patched code does not parse: {e}"]
    t_old = ast.parse(original)
    a, b = _nodes(t_old), _nodes(t_new)
    if len(a) != len(b):
        return False, [f"structure changed: {len(a)} -> {len(b)} AST nodes "
                       "(statements/assertions/imports added or removed)"]
    allowed = [(c.old, c.new) for c in changes]
    for x, y in zip(a, b):
        if type(x) is not type(y):
            reasons.append(f"node type changed: {type(x).__name__} -> {type(y).__name__}")
            continue
        if isinstance(x, ast.Constant):
            if x.value == y.value: continue
            if isinstance(x.value, str) and isinstance(y.value, str):
                if not any(x.value.replace(o, n) == y.value for o, n in allowed):
                    reasons.append(f"unexplained string change: {x.value!r} -> {y.value!r}")
            else:
                reasons.append(f"non-string constant changed: {x.value!r} -> {y.value!r} "
                               "(possible weakening of an expectation)")
        elif isinstance(x, (ast.Name, ast.Attribute)):
            nx = getattr(x, "id", getattr(x, "attr", None)); ny = getattr(y, "id", getattr(y, "attr", None))
            if nx != ny: reasons.append(f"identifier changed: {nx} -> {ny}")
        elif isinstance(x, ast.Compare) and [type(o) for o in x.ops] != [type(o) for o in y.ops]:
            reasons.append("comparison operator changed")
    return (not reasons), reasons
