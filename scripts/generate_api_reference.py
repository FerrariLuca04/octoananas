"""Rigenera la pagina di riferimento API dal codice e dalle docstring.

Esecuzione dalla radice del progetto:
    python scripts/generate_api_reference.py
"""

from __future__ import annotations

import inspect
from pathlib import Path
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import octoananas as oa  # noqa: E402


def signature(item):
    try:
        return str(inspect.signature(item))
    except (TypeError, ValueError):
        return "(...)"


def description(item):
    text = inspect.getdoc(item)
    return text if text else "Documentazione da integrare."


def main():
    lines = [
        "# API completa (versione 0.1)", "",
        "**Come usare questa pagina.** Questo è un riferimento tecnico delle funzioni pubbliche; "
        "per chi inizia è consigliato partire dalla "
        "[Guida rapida](guida-rapida.md) e dai "
        "[Concetti fondamentali](concetti.md). Per ciascuna funzione, le parentesi "
        "della firma mostrano gli argomenti obbligatori e i valori di default. "
        "Per spiegazioni estese dei parametri, con esempi e risultati attesi, consulta "
        "[Lettura ROOT](lettura-root.md), [Tagli](tagli.md), [Grafici](grafici.md), "
        "[Analisi fisica](analisi.md), [Pipeline](pipeline.md) e "
        "[Terminale](terminale.md).", "",
        "Questa pagina elenca **tutti i simboli pubblici** esposti direttamente da "
        "`import octoananas as oa`, con le firme effettive del codice e le docstring. "
        "Per un'introduzione ai parametri di uso comune consultare le altre pagine della Wiki.",
        "", "Le firme includono parametri facoltativi e valori predefiniti. "
        "Le proprietà sono elencate sotto la rispettiva classe.", "",
    ]
    done = set()
    for name in oa.__all__:
        if name in done:
            continue
        done.add(name)
        item = getattr(oa, name)
        if not (inspect.isclass(item) or inspect.isfunction(item)):
            lines.extend([f"## `{name}`", "", f"Valore esportato: `{type(item).__name__}`.", ""])
            continue
        lines.extend([f"## `{name}`", "", "```python", f"oa.{name}{signature(item)}", "```", "", description(item), ""])
        if inspect.isclass(item):
            members = []
            for child_name, member in inspect.getmembers(item):
                if child_name.startswith("_"):
                    continue
                if isinstance(member, property) or inspect.isfunction(member):
                    members.append((child_name, member))
            if members:
                lines.extend(["### Proprietà e metodi pubblici", ""])
                for child_name, member in members:
                    if isinstance(member, property):
                        lines.extend([f"**`.{child_name}`** (proprietà)", "",
                                      description(member.fget), ""])
                    else:
                        lines.extend(["```python", f".{child_name}{signature(member)}", "```", "",
                                      description(member), ""])
    outfile = ROOT / "docs/wiki/API.md"
    outfile.write_text("\n".join(lines), encoding="utf-8")
    print(f"Generata {outfile} ({len(lines)} righe Markdown)")


if __name__ == "__main__":
    main()
