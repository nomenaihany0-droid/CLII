"""Moteur de calcul exact en Decimal pour formules de prix et devis."""

from __future__ import annotations

import ast
import operator
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from .errors import FormulaError

VAR_PATTERN = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}

_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_SAFE_FUNCS = {
    "min": min,
    "max": max,
    "abs": abs,
    "round": lambda val, ndigits=0: val.quantize(
        Decimal("1") if int(ndigits) <= 0 else Decimal("1." + "0" * int(ndigits)),
        rounding=ROUND_HALF_UP,
    ),
}


def extraire_variables_formule(formule: str) -> list[str]:
    """Extrait tous les noms de variables `{nom}` présents dans une formule."""
    if not isinstance(formule, str):
        return []
    return list(dict.fromkeys(VAR_PATTERN.findall(formule)))


def to_decimal(value: Any, champ: str = "valeur") -> Decimal:
    """Convertit une valeur en Decimal strict sans passer par float binaire."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        return Decimal("1") if value else Decimal("0")
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, str):
        cleaned = value.strip().replace(",", ".").replace(" ", "")
        if not cleaned:
            return Decimal("0")
        try:
            return Decimal(cleaned)
        except InvalidOperation as exc:
            raise FormulaError(
                code="ERREUR_FORMULE",
                message=f"Valeur numérique invalide pour {champ}: '{value}'",
                champ=champ,
            ) from exc
    if isinstance(value, dict) and "valeur" in value:
        return to_decimal(value["valeur"], champ=champ)
    raise FormulaError(
        code="ERREUR_FORMULE",
        message=f"Type non numérique pour {champ}: {type(value).__name__}",
        champ=champ,
    )


def _eval_node(node: ast.AST, env: dict[str, Decimal]) -> Decimal:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body, env)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return Decimal(str(node.value))
        raise FormulaError("ERREUR_FORMULE", f"Constante non supportée: {node.value!r}")
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise FormulaError(
                code="VARIABLE_INCONNUE",
                message=f"Variable '{node.id}' inconnue dans la formule.",
                champ=node.id,
            )
        return env[node.id]
    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type is ast.Pow:
            left = _eval_node(node.left, env)
            right = _eval_node(node.right, env)
            if abs(right) > Decimal("10"):
                raise FormulaError("ERREUR_FORMULE", "Exposant trop élevé dans la formule.")
            return left ** right
        if op_type not in _BIN_OPS:
            raise FormulaError("ERREUR_FORMULE", f"Opérateur interdit: {op_type.__name__}")
        left = _eval_node(node.left, env)
        right = _eval_node(node.right, env)
        if op_type in (ast.Div, ast.FloorDiv, ast.Mod) and right == Decimal("0"):
            raise FormulaError("ERREUR_FORMULE", "Division par zéro dans la formule.")
        return _BIN_OPS[op_type](left, right)
    if isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in _UNARY_OPS:
            raise FormulaError("ERREUR_FORMULE", f"Opérateur unaire interdit: {op_type.__name__}")
        return _UNARY_OPS[op_type](_eval_node(node.operand, env))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fname = node.func.id
        if fname not in _SAFE_FUNCS or node.keywords:
            raise FormulaError("ERREUR_FORMULE", f"Fonction non autorisée: {fname}")
        args = [_eval_node(arg, env) for arg in node.args]
        return _SAFE_FUNCS[fname](*args)
    raise FormulaError("ERREUR_FORMULE", f"Expression non supportée: {type(node).__name__}")


def evaluer_formule(
    formule: str,
    variables: dict[str, Any] | None = None,
    champs: dict[str, Any] | None = None,
    decimales: int = 2,
) -> Decimal:
    """Évalue une formule arithmétique en Decimal exact."""
    if not formule or not isinstance(formule, str):
        raise FormulaError("ERREUR_FORMULE", "Formule vide ou invalide.")

    env: dict[str, Decimal] = {}
    for k, v in (variables or {}).items():
        env[k] = to_decimal(v, champ=k)
    for k, v in (champs or {}).items():
        env[k] = to_decimal(v, champ=k)

    # Remplace {var} par var après vérification explicite
    for var_name in extraire_variables_formule(formule):
        if var_name not in env:
            raise FormulaError(
                code="VARIABLE_INCONNUE",
                message=f"La variable '{{{var_name}}}' n'est pas déclarée dans Variables ou Champs.",
                champ=var_name,
            )

    expr = VAR_PATTERN.sub(lambda m: m.group(1), formule.strip())
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise FormulaError("ERREUR_FORMULE", f"Syntaxe de formule invalide: {exc.msg}") from exc

    result = _eval_node(tree, env)
    quant = Decimal("1") if decimales <= 0 else Decimal("1." + "0" * decimales)
    return result.quantize(quant, rounding=ROUND_HALF_UP)


def interpoler_variables_texte(
    texte: str,
    variables: dict[str, Any] | None = None,
) -> str:
    """Remplace {variable} dans un texte (prix/descriptions) de manière sûre."""
    if not texte or "{" not in texte:
        return texte
    vars_map = variables or {}

    def _repl(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in vars_map:
            return match.group(0)
        val = vars_map[name]
        if isinstance(val, dict):
            raw = val.get("valeur", "")
            unite = val.get("unite", "")
            return f"{raw}{(' ' + unite) if unite else ''}".strip()
        return str(val)

    return VAR_PATTERN.sub(_repl, texte)


def creer_snapshot_devis(
    devis_titre: str,
    formule: str,
    variables: dict[str, Any],
    champs_saisis: dict[str, Any],
    devise: str = "EUR",
) -> dict[str, Any]:
    """Calcule le devis en Decimal et fige un snapshot immuable."""
    resultat = evaluer_formule(formule, variables=variables, champs=champs_saisis, decimales=2)
    vars_snapshot: dict[str, str] = {}
    for k, v in (variables or {}).items():
        vars_snapshot[k] = str(to_decimal(v, champ=k))
    champs_snapshot: dict[str, str] = {}
    for k, v in (champs_saisis or {}).items():
        champs_snapshot[k] = str(to_decimal(v, champ=k))
    return {
        "titre": devis_titre,
        "formule": formule,
        "variables_snapshot": vars_snapshot,
        "champs_snapshot": champs_snapshot,
        "resultat": str(resultat),
        "devise": devise,
    }
