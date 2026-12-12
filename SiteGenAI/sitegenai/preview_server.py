"""Serveur local autonome (stdlib Python) pour prévisualiser tout site généré sans dépendances externes."""

from __future__ import annotations

import ast
import datetime
import html as _html
import importlib.util
import json
import mimetypes
import operator
import re
import sys
import threading
import types
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from .templates.dashboard_html import DASHBOARD_HTML_TEMPLATE
from .templates.flask_app import FLASK_APP_TEMPLATE
from .templates.site_html import SITE_HTML_TEMPLATE

_TOKEN_RE = re.compile(r"(\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\})", re.DOTALL)


class _AttrDict(dict):
    """Dictionnaire compatible accès attribut (Jinja) et méthodes dict."""

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        return self.get(name)


def _wrap_ctx(val: Any) -> Any:
    if isinstance(val, _AttrDict):
        return val
    if isinstance(val, dict):
        return _AttrDict({k: _wrap_ctx(v) for k, v in val.items()})
    if isinstance(val, list):
        return [_wrap_ctx(v) for v in val]
    if isinstance(val, tuple):
        return tuple(_wrap_ctx(v) for v in val)
    return val


def _filter_default(val: Any, default_val: Any = "") -> Any:
    if val is None or val == "":
        return default_val
    return val


def _filter_int(val: Any, default: int = 0) -> int:
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return default


def _filter_replace(val: Any, old: str, new: str) -> str:
    return str(val or "").replace(str(old), str(new))


def _filter_tojson(val: Any) -> str:
    def _unwrap(x: Any) -> Any:
        if isinstance(x, dict):
            return {k: _unwrap(v) for k, v in x.items()}
        if isinstance(x, list):
            return [_unwrap(v) for v in x]
        return x

    return json.dumps(_unwrap(val), ensure_ascii=False).replace("</", "<\\/")


def _split_top_level_pipes(expr: str) -> list[str]:
    parts: list[str] = []
    cur: list[str] = []
    depth = 0
    quote: str | None = None
    escaped = False
    for ch in expr:
        if escaped:
            cur.append(ch)
            escaped = False
            continue
        if quote:
            cur.append(ch)
            if ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            cur.append(ch)
        elif ch in "([{":
            depth += 1
            cur.append(ch)
        elif ch in ")]}":
            depth = max(0, depth - 1)
            cur.append(ch)
        elif ch == "|" and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur).strip())
    return parts


def _preprocess_py_expr(expr: str) -> str:
    out = expr
    out = re.sub(r"\bis\s+not\s+none\b", "is not None", out)
    out = re.sub(r"\bis\s+none\b", "is None", out)
    out = re.sub(r"\b([A-Za-z_][A-Za-z0-9_\.]*)\s+is\s+mapping\b", r"_is_mapping(\1)", out)
    out = re.sub(
        r"([A-Za-z_][A-Za-z0-9_\.]*)\s*\|\s*default\(([^()]+)\)",
        r"_f_default(\1, \2)",
        out,
    )
    return out


_SAFE_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}
_SAFE_UNARYOPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
    ast.Not: operator.not_,
    ast.Invert: operator.invert,
}
_SAFE_FUNCS: dict[str, Any] = {
    "len": len,
    "str": str,
    "int": int,
    "float": float,
    "bool": bool,
    "min": min,
    "max": max,
    "_f_default": _filter_default,
    "_is_mapping": lambda v: isinstance(v, dict),
}
_SAFE_LITERALS: dict[str, Any] = {"True": True, "False": False, "None": None}


def _safe_eval_node(node: ast.AST, ctx: dict[str, Any]) -> Any:
    if isinstance(node, ast.Expression):
        return _safe_eval_node(node.body, ctx)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in _SAFE_LITERALS:
            return _SAFE_LITERALS[node.id]
        if node.id in ctx:
            return ctx[node.id]
        return None
    if isinstance(node, ast.Attribute):
        if node.attr.startswith("_"):
            raise ValueError("Private attribute access blocked")
        obj = _safe_eval_node(node.value, ctx)
        if isinstance(obj, dict):
            return obj.get(node.attr)
        return getattr(obj, node.attr, None)
    if isinstance(node, ast.Subscript):
        obj = _safe_eval_node(node.value, ctx)
        key = _safe_eval_node(node.slice, ctx)
        if obj is None:
            return None
        try:
            return obj[key]
        except Exception:
            return None
    if isinstance(node, ast.List):
        return [_safe_eval_node(el, ctx) for el in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_safe_eval_node(el, ctx) for el in node.elts)
    if isinstance(node, ast.Dict):
        return {
            (_safe_eval_node(k, ctx) if k is not None else None): _safe_eval_node(v, ctx)
            for k, v in zip(node.keys, node.values)
        }
    if isinstance(node, ast.UnaryOp):
        op_fn = _SAFE_UNARYOPS.get(type(node.op))
        if not op_fn:
            raise ValueError("Unsupported unary operator")
        return op_fn(_safe_eval_node(node.operand, ctx))
    if isinstance(node, ast.BinOp):
        op_fn = _SAFE_BINOPS.get(type(node.op))
        if not op_fn:
            raise ValueError("Unsupported binary operator")
        return op_fn(_safe_eval_node(node.left, ctx), _safe_eval_node(node.right, ctx))
    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            val: Any = True
            for v in node.values:
                val = _safe_eval_node(v, ctx)
                if not val:
                    return val
            return val
        if isinstance(node.op, ast.Or):
            val = False
            for v in node.values:
                val = _safe_eval_node(v, ctx)
                if val:
                    return val
            return val
        raise ValueError("Unsupported boolean operator")
    if isinstance(node, ast.IfExp):
        cond = _safe_eval_node(node.test, ctx)
        return _safe_eval_node(node.body if cond else node.orelse, ctx)
    if isinstance(node, ast.Compare):
        left = _safe_eval_node(node.left, ctx)
        for op, comp_node in zip(node.ops, node.comparators):
            right = _safe_eval_node(comp_node, ctx)
            if isinstance(op, ast.Eq):
                ok = left == right
            elif isinstance(op, ast.NotEq):
                ok = left != right
            elif isinstance(op, ast.Lt):
                ok = left < right
            elif isinstance(op, ast.LtE):
                ok = left <= right
            elif isinstance(op, ast.Gt):
                ok = left > right
            elif isinstance(op, ast.GtE):
                ok = left >= right
            elif isinstance(op, ast.Is):
                ok = left is right
            elif isinstance(op, ast.IsNot):
                ok = left is not right
            elif isinstance(op, ast.In):
                ok = left in right if right is not None else False
            elif isinstance(op, ast.NotIn):
                ok = (left not in right) if right is not None else True
            else:
                raise ValueError("Unsupported comparison operator")
            if not ok:
                return False
            left = right
        return True
    if isinstance(node, ast.Call):
        if node.keywords:
            raise ValueError("Keyword arguments not allowed")
        if isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            fn = _SAFE_FUNCS[node.func.id]
            args = [_safe_eval_node(a, ctx) for a in node.args]
            return fn(*args)
        if isinstance(node.func, ast.Attribute) and node.func.attr == "get":
            target = _safe_eval_node(node.func.value, ctx)
            if isinstance(target, dict):
                args = [_safe_eval_node(a, ctx) for a in node.args]
                return target.get(*args)
        raise ValueError("Function call blocked")
    raise ValueError(f"Unsupported AST expression: {type(node).__name__}")


def _safe_eval_expr(expr: str, ctx: dict[str, Any]) -> Any:
    tree = ast.parse(expr, mode="eval")
    return _safe_eval_node(tree, ctx)


def _eval_jinja_expr(raw_expr: str, ctx: dict[str, Any]) -> tuple[Any, bool]:
    """Évalue une expression Jinja2 via un parseur AST strict (sans eval/exec)."""
    segments = _split_top_level_pipes(raw_expr.strip())
    is_safe = False
    base_expr = _preprocess_py_expr(segments[0])
    try:
        val = _safe_eval_expr(base_expr, ctx)
    except Exception:
        val = None

    for flt in segments[1:]:
        f = flt.strip()
        if f == "safe":
            is_safe = True
        elif f == "tojson":
            val = _filter_tojson(val)
            is_safe = True
        elif f == "int":
            val = _filter_int(val)
        elif f.startswith("default(") and f.endswith(")"):
            arg_str = _preprocess_py_expr(f[len("default(") : -1].strip())
            try:
                d_val = _safe_eval_expr(arg_str, ctx)
            except Exception:
                d_val = ""
            val = _filter_default(val, d_val)
        elif f.startswith("replace(") and f.endswith(")"):
            args_str = f[len("replace(") : -1]
            try:
                args = _safe_eval_expr(f"({args_str})", ctx)
                val = _filter_replace(val, args[0], args[1])
            except Exception:
                val = str(val) if val is not None else ""
    return val, is_safe


class _LoopHelper:
    def __init__(self, idx0: int, total: int) -> None:
        self.index0 = idx0
        self.index = idx0 + 1
        self.first = idx0 == 0
        self.last = idx0 == total - 1
        self.length = total


def _tokenize_template(src: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    for m in _TOKEN_RE.finditer(src):
        if m.start() > pos:
            tokens.append(("text", src[pos : m.start()]))
        tok = m.group(0)
        if tok.startswith("{{"):
            tokens.append(("expr", tok[2:-2].strip()))
        elif tok.startswith("{%"):
            tokens.append(("tag", tok[2:-2].strip()))
        pos = m.end()
    if pos < len(src):
        tokens.append(("text", src[pos:]))
    return tokens


def _parse_block(
    tokens: list[tuple[str, str]],
    idx: int,
    stop_tags: set[str],
) -> tuple[list[tuple[str, Any]], int, str | None]:
    nodes: list[tuple[str, Any]] = []
    n = len(tokens)
    while idx < n:
        kind, val = tokens[idx]
        if kind != "tag":
            nodes.append((kind, val))
            idx += 1
            continue

        head = val.split()[0] if val.split() else ""
        if head in stop_tags:
            return nodes, idx, val

        if head == "if":
            branches: list[tuple[str | None, list[tuple[str, Any]]]] = []
            cond = val[2:].strip()
            body, idx, hit = _parse_block(tokens, idx + 1, {"elif", "else", "endif"})
            branches.append((cond, body))
            while hit and (hit.startswith("elif ") or hit.startswith("elif(")):
                e_cond = hit[4:].strip()
                e_body, idx, hit = _parse_block(tokens, idx + 1, {"elif", "else", "endif"})
                branches.append((e_cond, e_body))
            if hit == "else":
                else_body, idx, hit = _parse_block(tokens, idx + 1, {"endif"})
                branches.append((None, else_body))
            idx += 1  # consommer endif
            nodes.append(("if", branches))
            continue

        if head == "for":
            m = re.match(r"for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\s+(.+)$", val, re.DOTALL)
            if not m:
                idx += 1
                continue
            var_name = m.group(1)
            iter_expr = m.group(2).strip()
            body, idx, _ = _parse_block(tokens, idx + 1, {"endfor"})
            idx += 1  # consommer endfor
            nodes.append(("for", (var_name, iter_expr, body)))
            continue

        if head == "set":
            m = re.match(r"set\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$", val, re.DOTALL)
            if m:
                nodes.append(("set", (m.group(1), m.group(2).strip())))
            idx += 1
            continue

        idx += 1
    return nodes, idx, None


def _render_nodes(nodes: list[tuple[str, Any]], ctx: dict[str, Any], out: list[str]) -> None:
    for kind, payload in nodes:
        if kind == "text":
            out.append(payload)
        elif kind == "expr":
            val, is_safe = _eval_jinja_expr(payload, ctx)
            rendered = "" if val is None else str(val)
            out.append(rendered if is_safe else _html.escape(rendered, quote=True))
        elif kind == "set":
            var_name, expr = payload
            val, _ = _eval_jinja_expr(expr, ctx)
            ctx[var_name] = val
        elif kind == "if":
            for cond, branch_nodes in payload:
                if cond is None:
                    _render_nodes(branch_nodes, ctx, out)
                    break
                res, _ = _eval_jinja_expr(cond, ctx)
                if bool(res):
                    _render_nodes(branch_nodes, ctx, out)
                    break
        elif kind == "for":
            var_name, iter_expr, body = payload
            iterable, _ = _eval_jinja_expr(iter_expr, ctx)
            items = list(iterable) if iterable else []
            total = len(items)
            prev_var = ctx.get(var_name)
            has_prev = var_name in ctx
            prev_loop = ctx.get("loop")
            has_loop = "loop" in ctx
            for idx0, item in enumerate(items):
                ctx[var_name] = item
                ctx["loop"] = _LoopHelper(idx0, total)
                _render_nodes(body, ctx, out)
            if has_prev:
                ctx[var_name] = prev_var
            else:
                ctx.pop(var_name, None)
            if has_loop:
                ctx["loop"] = prev_loop
            else:
                ctx.pop("loop", None)


def render_jinja_string(template_src: str, context: dict[str, Any]) -> str:
    """Rend un template Jinja2 SiteGenAI avec la seule bibliothèque standard Python."""
    tokens = _tokenize_template(template_src)
    ast_nodes, _, _ = _parse_block(tokens, 0, set())
    ctx: dict[str, Any] = {k: _wrap_ctx(v) for k, v in context.items()}
    out: list[str] = []
    _render_nodes(ast_nodes, ctx, out)
    return "".join(out)


class _MicroResponse:
    def __init__(
        self,
        body: str | bytes,
        status: int = 200,
        mimetype: str = "text/html",
        headers: dict[str, str] | None = None,
    ) -> None:
        self.body = body.encode("utf-8") if isinstance(body, str) else body
        self.status_code = status
        self.headers: dict[str, str] = {"Content-Type": f"{mimetype}; charset=utf-8" if "text" in mimetype or "json" in mimetype or "xml" in mimetype else mimetype}
        if headers:
            self.headers.update(headers)


class _HeaderDict(dict):
    def get(self, key: str, default: Any = None) -> Any:
        kl = key.lower()
        for k, v in self.items():
            if k.lower() == kl:
                return v
        return default


class _RequestLocal(threading.local):
    method: str = "GET"
    path: str = "/"
    host: str = "127.0.0.1"
    url_root: str = "http://127.0.0.1/"
    args: dict[str, str] = {}
    headers: _HeaderDict = _HeaderDict()
    remote_addr: str = "127.0.0.1"
    data: bytes = b""

    def get_json(self, silent: bool = False) -> Any:
        try:
            return json.loads(self.data.decode("utf-8") or "{}")
        except Exception:
            if silent:
                return None
            raise


class _RouteEntry:
    def __init__(self, rule: str, methods: list[str], fn: Any) -> None:
        self.rule = rule
        self.methods = {m.upper() for m in methods}
        self.fn = fn
        int_fields: set[str] = set()

        def _repl_param(m: re.Match[str]) -> str:
            conv, name = m.group(1), m.group(2)
            if conv == "int:":
                int_fields.add(name)
                return f"(?P<{name}>[0-9]+)"
            return f"(?P<{name}>[^/]+)"

        pattern = re.sub(r"<(int:)?([A-Za-z_][A-Za-z0-9_]*)>", _repl_param, rule)
        self.int_fields = int_fields
        self.regex = re.compile(f"^{pattern}$")


class _MicroFlask:
    def __init__(self, project_dir: Path, req_obj: _RequestLocal) -> None:
        self.project_dir = project_dir
        self._req = req_obj
        self._routes: list[_RouteEntry] = []
        self._before: list[Any] = []
        self._after: list[Any] = []

    def route(self, rule: str, methods: list[str] | None = None):
        def decorator(fn: Any) -> Any:
            self._routes.append(_RouteEntry(rule, methods or ["GET"], fn))
            return fn

        return decorator

    def before_request(self, fn: Any) -> Any:
        self._before.append(fn)
        return fn

    def after_request(self, fn: Any) -> Any:
        self._after.append(fn)
        return fn

    def _to_response(self, res: Any) -> _MicroResponse:
        if isinstance(res, _MicroResponse):
            return res
        if isinstance(res, tuple):
            body_or_resp = res[0]
            status = int(res[1]) if len(res) > 1 else 200
            extra_headers = res[2] if len(res) > 2 and isinstance(res[2], dict) else None
            if isinstance(body_or_resp, _MicroResponse):
                body_or_resp.status_code = status
                if extra_headers:
                    body_or_resp.headers.update(extra_headers)
                return body_or_resp
            return _MicroResponse(str(body_or_resp), status=status, headers=extra_headers)
        if isinstance(res, dict):
            return _MicroResponse(json.dumps(res, ensure_ascii=False), mimetype="application/json")
        return _MicroResponse(str(res), mimetype="text/html")

    def dispatch(self, method: str, path: str) -> _MicroResponse:
        for bfn in self._before:
            bfn()

        matched_entry: _RouteEntry | None = None
        matched_kwargs: dict[str, Any] = {}
        # Priorité aux routes exactes avant /<slug>
        ordered = sorted(self._routes, key=lambda r: ("<" in r.rule, r.rule.count("<"), r.rule == "/<slug>"))
        for entry in ordered:
            m = entry.regex.match(path)
            if not m:
                continue
            if method.upper() in entry.methods:
                matched_entry = entry
                matched_kwargs = {
                    k: (int(v) if k in entry.int_fields else unquote(v))
                    for k, v in m.groupdict().items()
                }
                break

        if matched_entry is None:
            resp = _MicroResponse("Not Found", status=404, mimetype="text/plain")
        else:
            raw = matched_entry.fn(**matched_kwargs)
            resp = self._to_response(raw)

        for afn in self._after:
            resp = afn(resp) or resp
        return resp


def _load_project_micro_app(project_dir: Path) -> tuple[_MicroFlask, _RequestLocal]:
    proj = project_dir.resolve()
    req_obj = _RequestLocal()
    g_obj = threading.local()

    # Charger .env s'il existe
    env_file = proj / ".env"
    if env_file.exists():
        import os

        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

    micro_app_holder: dict[str, _MicroFlask] = {}

    def _flask_ctor(*_args: Any, **_kwargs: Any) -> _MicroFlask:
        inst = _MicroFlask(proj, req_obj)
        micro_app_holder["app"] = inst
        return inst

    def _jsonify(obj: Any) -> _MicroResponse:
        return _MicroResponse(json.dumps(obj, ensure_ascii=False), mimetype="application/json")

    def _render_template(tpl_name: str, **ctx: Any) -> str:
        tpl_path = proj / "templates" / tpl_name
        if tpl_path.exists():
            tpl_src = tpl_path.read_text(encoding="utf-8")
        elif "dashboard" in tpl_name:
            tpl_src = DASHBOARD_HTML_TEMPLATE
        else:
            tpl_src = SITE_HTML_TEMPLATE
        return render_jinja_string(tpl_src, ctx)

    # Shims temporaires pour charger app.py (ou FLASK_APP_TEMPLATE si projet Django sans Django installé)
    flask_mod = types.ModuleType("flask")
    flask_mod.Flask = _flask_ctor
    flask_mod.Response = _MicroResponse
    flask_mod.g = g_obj
    flask_mod.jsonify = _jsonify
    flask_mod.render_template = _render_template
    flask_mod.request = req_obj

    dotenv_mod = types.ModuleType("dotenv")
    dotenv_mod.load_dotenv = lambda *a, **kw: False

    sys.path.insert(0, str(proj))
    saved_modules = {k: sys.modules.get(k) for k in ("flask", "dotenv") if k in sys.modules}
    sys.modules["flask"] = flask_mod
    sys.modules["dotenv"] = dotenv_mod
    for m_name in [m for m in list(sys.modules) if m == "site_engine" or m.startswith("site_engine.")]:
        del sys.modules[m_name]

    try:
        app_py = proj / "app.py"
        if app_py.exists():
            spec = importlib.util.spec_from_file_location("sg_preview_app", app_py)
            assert spec and spec.loader
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        else:
            mod = types.ModuleType("sg_preview_app")
            mod.__file__ = str(proj / "app.py")
            exec(compile(FLASK_APP_TEMPLATE, str(proj / "app.py"), "exec"), mod.__dict__)
            if hasattr(mod, "_init_db"):
                mod._init_db()
    finally:
        for k in ("flask", "dotenv"):
            if k in saved_modules:
                sys.modules[k] = saved_modules[k]
            else:
                sys.modules.pop(k, None)

    app_inst = micro_app_holder.get("app")
    if app_inst is None:
        raise RuntimeError("Impossible d'initialiser le serveur de prévisualisation SiteGenAI.")
    return app_inst, req_obj


def _is_v7_project(proj: Path) -> bool:
    bundle_file = proj / "site_bundle.json"
    if not bundle_file.exists():
        return False
    try:
        data = json.loads(bundle_file.read_text(encoding="utf-8"))
        return isinstance(data, dict) and data.get("format_kivy") == "v7"
    except Exception:
        return False


def _serve_static_directory(proj: Path, host: str, port: int) -> int:
    root = proj.resolve()

    class StaticHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            rel_path = unquote(parsed.path or "/").lstrip("/")
            if not rel_path or rel_path.endswith("/"):
                rel_path = f"{rel_path}index.html"
            target = (root / rel_path).resolve()
            try:
                target.relative_to(root)
            except ValueError:
                self.send_error(HTTPStatus.FORBIDDEN)
                return
            if target.is_dir():
                target = (target / "index.html").resolve()
            if not target.is_file() and "." not in Path(rel_path).name:
                # Support /slug/ -> templates/<slug>.html (Django v7 fallback) or <slug>.html
                cand_tpl = (root / "templates" / f"{rel_path.strip('/')}.html").resolve()
                cand_html = (root / f"{rel_path.strip('/')}.html").resolve()
                if cand_tpl.is_file():
                    target = cand_tpl
                elif cand_html.is_file():
                    target = cand_html
            if not target.is_file():
                # Root / -> templates/accueil.html for Django v7 without Django installed
                home_tpl = (root / "templates" / "accueil.html").resolve()
                if rel_path == "index.html" and home_tpl.is_file():
                    target = home_tpl
                else:
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return

            ctype, _ = mimetypes.guess_type(str(target))
            payload = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}; charset=utf-8" if str(ctype or "").startswith("text") else (ctype or "application/octet-stream"))
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(payload)

    httpd = ThreadingHTTPServer((host, port), StaticHandler)
    print(f"SiteGenAI Preview Statique prêt sur http://{host}:{port} (Ctrl+C pour arrêter)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur aperçu statique arrêté.", flush=True)
    finally:
        httpd.server_close()
    return 0


def serve_html_preview(html_doc: str, host: str = "127.0.0.1", port: int = 5000) -> int:
    """Démarre un serveur HTTP temporaire pour l'aperçu instantané d'un élément unique."""
    payload = html_doc.encode("utf-8")

    class OneDocHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    httpd = ThreadingHTTPServer((host, port), OneDocHandler)
    print(f"Aperçu élément prêt sur http://{host}:{port} (Ctrl+C pour arrêter)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur aperçu élément arrêté.", flush=True)
    finally:
        httpd.server_close()
    return 0


def serve_preview(project_dir: str | Path, host: str = "127.0.0.1", port: int = 5000) -> int:
    """Démarre le serveur HTTP local SiteGenAI jusqu'à interruption."""
    proj = Path(project_dir).resolve()
    if (proj / "index.html").exists() and not (proj / "app.py").exists() and not (proj / "manage.py").exists():
        return _serve_static_directory(proj, host=host, port=port)
    if _is_v7_project(proj) and not (proj / "app.py").exists():
        return _serve_static_directory(proj, host=host, port=port)

    micro_app, req_obj = _load_project_micro_app(proj)
    static_root = (proj / "static").resolve()

    class PreviewHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _handle_all(self, method: str) -> None:
            parsed = urlparse(self.path)
            path = parsed.path or "/"

            if method == "GET" and path.startswith("/static/"):
                rel = path[len("/static/") :].lstrip("/")
                target = (static_root / rel).resolve()
                try:
                    target.relative_to(static_root)
                except ValueError:
                    self.send_error(HTTPStatus.FORBIDDEN)
                    return
                if not target.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                ctype, _ = mimetypes.guess_type(str(target))
                payload = target.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", ctype or "application/octet-stream")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
                self.end_headers()
                self.wfile.write(payload)
                return

            content_len = int(self.headers.get("Content-Length", "0") or 0)
            if content_len > 5 * 1024 * 1024:
                err_payload = json.dumps({"erreur": "Requête trop volumineuse."}, ensure_ascii=False).encode("utf-8")
                self.send_response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(err_payload)))
                self.end_headers()
                self.wfile.write(err_payload)
                return
            body_bytes = self.rfile.read(content_len) if content_len > 0 else b""
            qs = parse_qs(parsed.query, keep_blank_values=True)
            req_obj.method = method
            req_obj.path = path
            host_hdr = str(self.headers.get("Host") or f"{host}:{port}")
            req_obj.host = host_hdr
            req_obj.url_root = f"http://{host_hdr}/"
            req_obj.args = {k: v[-1] for k, v in qs.items() if v}
            req_obj.headers = _HeaderDict(self.headers.items())
            req_obj.remote_addr = self.client_address[0] if self.client_address else "127.0.0.1"
            req_obj.data = body_bytes

            try:
                resp = micro_app.dispatch(method, path)
            except Exception:
                err_payload = json.dumps({"error": "Erreur interne du serveur."}, ensure_ascii=False).encode("utf-8")
                self.send_response(HTTPStatus.INTERNAL_SERVER_ERROR)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(err_payload)))
                self.end_headers()
                self.wfile.write(err_payload)
                return

            self.send_response(resp.status_code)
            for hk, hv in resp.headers.items():
                self.send_header(hk, hv)
            self.send_header("Content-Length", str(len(resp.body)))
            self.end_headers()
            self.wfile.write(resp.body)

        def do_GET(self) -> None:
            self._handle_all("GET")

        def do_POST(self) -> None:
            self._handle_all("POST")

        def do_PUT(self) -> None:
            self._handle_all("PUT")

        def do_PATCH(self) -> None:
            self._handle_all("PATCH")

        def do_DELETE(self) -> None:
            self._handle_all("DELETE")

    httpd = ThreadingHTTPServer((host, port), PreviewHandler)
    print(f"SiteGenAI Preview prêt sur http://{host}:{port} (Ctrl+C pour arrêter)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServeur aperçu arrêté.", flush=True)
    finally:
        httpd.server_close()
    return 0
