"""Valutazione sicura di espressioni su colonne 'albero.ramo'.

Il parser supporta un sottoinsieme di ROOT/C++ e Python. Non esegue codice
arbitrario: i nodi dell'AST vengono interpretati uno alla volta.
"""

from __future__ import annotations

import ast
import difflib
import operator
import re
from typing import Mapping

import numpy as np
import pandas as pd

_FUNCTIONS = {
    "abs": np.abs, "sqrt": np.sqrt, "log": np.log, "log10": np.log10,
    "exp": np.exp, "sin": np.sin, "cos": np.cos, "tan": np.tan,
    "arcsin": np.arcsin, "arccos": np.arccos, "arctan": np.arctan,
    "arctan2": np.arctan2, "sinh": np.sinh, "cosh": np.cosh,
    "tanh": np.tanh, "floor": np.floor, "ceil": np.ceil,
    "minimum": np.minimum, "maximum": np.maximum, "where": np.where,
    "clip": np.clip, "isfinite": np.isfinite, "isnan": np.isnan,
    "pow": np.power,
}
_CONSTANTS = {"pi": np.pi, "e": np.e, "True": True, "False": False}
_BINARY = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.BitAnd: np.logical_and, ast.BitOr: np.logical_or,
}
_COMP = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
}
_ROOT_FUNCS = {
    "Abs": "abs", "Sqrt": "sqrt", "Log": "log", "Log10": "log10",
    "Exp": "exp", "Sin": "sin", "Cos": "cos", "Tan": "tan",
    "Power": "pow", "Finite": "isfinite",
}


def _normalize(expr: str) -> str:
    expr = re.sub(r"TMath::([A-Za-z_]\w*)\s*\(",
                  lambda m: _ROOT_FUNCS.get(m.group(1), m.group(1).lower()) + "(", expr)
    expr = re.sub(r"\bfabs\s*\(", "abs(", expr)
    expr = re.sub(r"\btrue\b", "True", expr, flags=re.IGNORECASE)
    expr = re.sub(r"\bfalse\b", "False", expr, flags=re.IGNORECASE)
    return _booleanize(expr)


def _booleanize(expr: str) -> str:
    # Il simbolo ^ resta XOR bit a bit, mentre la potenza è ** come in Python.
    expr = expr.replace("&&", " and ").replace("||", " or ")
    expr = re.sub(r"!(?!=)", " not ", expr)
    return expr.strip()


def _attribute_name(node: ast.AST) -> str | None:
    names = []
    while isinstance(node, ast.Attribute):
        if node.attr.startswith("_"):
            return None
        names.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name) or node.id.startswith("_"):
        return None
    names.append(node.id)
    return ".".join(reversed(names))


def _evaluate(node: ast.AST, columns: Mapping[str, np.ndarray]):
    if isinstance(node, ast.Constant) and isinstance(node.value, (float, int, bool)):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in columns:
            return columns[node.id]
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise KeyError(node.id)
    if isinstance(node, ast.Attribute):
        name = _attribute_name(node)
        if name in columns:
            return columns[name]
        raise KeyError(name or "attributo non consentito")
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        return _BINARY[type(node.op)](_evaluate(node.left, columns), _evaluate(node.right, columns))
    if isinstance(node, ast.UnaryOp):
        v = _evaluate(node.operand, columns)
        if isinstance(node.op, ast.USub):
            return -v
        if isinstance(node.op, ast.UAdd):
            return +v
        if isinstance(node.op, (ast.Not, ast.Invert)):
            return np.logical_not(as_mask(v))
    if isinstance(node, ast.BoolOp):
        values = [as_mask(_evaluate(v, columns)) for v in node.values]
        combine = np.logical_and if isinstance(node.op, ast.And) else np.logical_or
        result = values[0]
        for value in values[1:]:
            result = combine(result, value)
        return result
    if isinstance(node, ast.Compare):
        lhs = _evaluate(node.left, columns)
        result = True
        for op, other in zip(node.ops, node.comparators):
            if type(op) not in _COMP:
                raise ValueError("Operatore di confronto non consentito")
            rhs = _evaluate(other, columns)
            result = np.logical_and(result, _COMP[type(op)](lhs, rhs))
            lhs = rhs
        return result
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        name = node.func.id
        if name not in _FUNCTIONS or node.keywords:
            raise ValueError(f"Funzione non consentita: {name}")
        return _FUNCTIONS[name](*[_evaluate(a, columns) for a in node.args])
    raise ValueError(f"Espressione non supportata: {type(node).__name__}")


def evaluate(df: pd.DataFrame, expr: str | np.ndarray | pd.Series | None) -> np.ndarray:
    """Valuta espressioni numeriche o booleane su un DataFrame.

    I branch si scrivono ``albero.ramo``. Sono supportati ``&&``, ``||``, ``!``,
    confronti concatenati, aritmetica e funzioni matematiche selezionate.
    Espressione vuota o None restituisce una maschera di soli True.
    Esempi: ``"module.issignal && baseline.RMS < 0.01"``;
    ``"sqrt(optimumfilter.Chi2)"``; ``"2 < baseline.RMS*1000 < 5"``.
    """
    if expr is None or (isinstance(expr, str) and not expr.strip()):
        return np.ones(len(df), dtype=bool)
    if not isinstance(expr, str):
        result = np.asarray(expr)
    elif expr in df.columns:
        result = df[expr].to_numpy()
    else:
        columns = {str(key): df[key].to_numpy() for key in df.columns}
        try:
            tree = ast.parse(_normalize(expr), mode="eval")
            with np.errstate(all="ignore"):
                result = np.asarray(_evaluate(tree.body, columns))
        except (KeyError, ValueError, TypeError, SyntaxError) as exc:
            missing = exc.args[0] if isinstance(exc, KeyError) else None
            if missing:
                matches = difflib.get_close_matches(str(missing), list(df.columns), n=5, cutoff=0.25)
                hint = f" Branch simili: {', '.join(matches)}" if matches else ""
                raise ValueError(f"Branch '{missing}' non trovato.{hint}") from exc
            raise ValueError(f"Espressione non valida {expr!r}: {exc}") from exc
    if result.ndim == 0:
        return np.full(len(df), result.item())
    if result.shape != (len(df),):
        raise ValueError(f"Espressione con forma {result.shape}; attesa ({len(df)},)")
    return result


def as_mask(result) -> np.ndarray:
    """Converte il risultato in una maschera; valori non finiti non passano."""
    x = np.asarray(result)
    if x.dtype == bool:
        return x
    if np.issubdtype(x.dtype, np.number):
        return np.isfinite(x) & (x != 0)
    raise ValueError("La condizione deve produrre numeri o booleani")


def referenced_branches(expression: str) -> set[str]:
    """Elenca i riferimenti a branch presenti nell'espressione.

    I nomi delle funzioni non vengono restituiti. Utile per verificare i tagli
    automatici prima di applicarli a un gruppo di TTree.
    """
    tree = ast.parse(_normalize(expression), mode="eval")
    refs = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            name = _attribute_name(node)
            if name:
                refs.add(name)
        elif isinstance(node, ast.Name) and node.id not in _FUNCTIONS and node.id not in _CONSTANTS:
            if not any(isinstance(x, ast.Attribute) and node in list(ast.walk(x.value)) for x in ast.walk(tree)):
                refs.add(node.id)
    return refs
