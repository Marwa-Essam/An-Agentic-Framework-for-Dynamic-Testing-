"""OpenAPI -> list[Endpoint] (+ auth prefix). One chunk per endpoint.
Dependencies are derived from standard OpenAPI `links` (response value -> parameter of another operation)."""
from pathlib import Path
import yaml
from core.schemas import Endpoint

METHODS = {"get", "post", "put", "delete", "patch"}


def load_spec(path: Path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def extract_endpoints(spec: dict) -> list:
    out, by_opid = [], {}
    for p, item in spec.get("paths", {}).items():
        shared = item.get("parameters", [])
        for m, op in item.items():
            if m.lower() not in METHODS:
                continue
            body_fields = []
            schema = (op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {}))
            req = set(schema.get("required", []))
            for n, d in schema.get("properties", {}).items():
                body_fields.append({"name": n, "type": d.get("type", "string"),
                                    "required": n in req, "example": d.get("example", "")})
            params = [{"name": q["name"], "type": q.get("schema", {}).get("type", "string"),
                       "example": q.get("example", "")}
                      for q in shared + op.get("parameters", []) if q.get("in") == "path"]
            e = Endpoint(m.upper(), p, op.get("summary", ""), "requestBody" in op,
                         op.get("operationId", ""), params, body_fields,
                         sorted(op.get("responses", {}).keys()))
            out.append(e)
            if e.operation_id:
                by_opid[e.operation_id] = e
    for p, item in spec.get("paths", {}).items():              # resolve links -> DEPENDS_ON
        for m, op in item.items():
            if m.lower() not in METHODS:
                continue
            src = f"{m.upper()} {p}"
            for code, resp in op.get("responses", {}).items():
                for link in (resp or {}).get("links", {}).values():
                    tgt = by_opid.get(link.get("operationId"))
                    if tgt:
                        for pname, expr in link.get("parameters", {}).items():
                            where = expr.split("#")[-1].replace("/", ".").lstrip(".")
                            tgt.depends_on = (f"path parameter '{pname}' must be a real id obtained from "
                                              f"{src} (response {where})")
    return out


def auth_prefix(spec: dict) -> str:
    return spec.get("x-auth-prefix", "Bearer")
