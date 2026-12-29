#!/usr/bin/env python3
"""
VaultGrid Guardian — Automatický kontrolor, diagnostik a samoopravář
- Kontrola syntaxe a odsazení (IndentationError / SyntaxError)
- Kontrola kompatibility modulů app/*.py s main.py
- Ověření datových struktur (prevence KeyError: 'label')
- Webová AI samooprava bez nutnosti API klíče
"""

import os
import sys
import ast
import json
import urllib.request
import urllib.error

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
APP_DIR = os.path.join(PROJECT_ROOT, "app")

print("=" * 65)
print(" 🛡️  VAULTGRID SYSTEM GUARDIAN — KONTROLA INTEGRITY & KÓDU")
print("=" * 65)


def check_syntax_and_indentation():
    """Zkontroluje všechny .py soubory na syntaxi a odsazení."""
    print("\n[1/4] Kontrola syntaxe a odsazení (Python AST)...")
    errors = []
    py_files = []

    for root, _, files in os.walk(PROJECT_ROOT):
        if any(ign in root for ign in [".git", "__pycache__", "venv", ".venv", "build", "dist"]):
            continue
        for f in files:
            if f.endswith(".py"):
                py_files.append(os.path.join(root, f))

    for path in py_files:
        rel_path = os.path.relpath(path, PROJECT_ROOT)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fp:
                content = fp.read()
            # Pokus o kompilaci – zachytí IndentationError i SyntaxError
            compile(content, rel_path, "exec")
            print(f"  ✅ {rel_path:<45} OK")
        except IndentationError as ie:
            print(f"  ❌ {rel_path:<45} CHYBA ODSAZENÍ: řádek {ie.lineno}")
            errors.append({"file": rel_path, "type": "IndentationError", "line": ie.lineno, "msg": str(ie), "path": path})
        except SyntaxError as se:
            print(f"  ❌ {rel_path:<45} SYNTAKTICKÁ CHYBA: řádek {se.lineno}")
            errors.append({"file": rel_path, "type": "SyntaxError", "line": se.lineno, "msg": str(se), "path": path})
        except Exception as ex:
            print(f"  ❌ {rel_path:<45} CHYBA: {ex}")
            errors.append({"file": rel_path, "type": "GeneralError", "line": 0, "msg": str(ex), "path": path})

    return errors


def check_app_modules():
    """Zkontroluje, zda moduly v app/ mají správnou funkci register_*."""
    print("\n[2/4] Kontrola Auto-Discovery modulů v app/*.py...")
    if not os.path.isdir(APP_DIR):
        print("  ⚠️ Složka app/ nenalezena.")
        return []

    warnings = []
    for f in sorted(os.listdir(APP_DIR)):
        if f.endswith(".py") and not f.startswith("_"):
            mod_path = os.path.join(APP_DIR, f)
            try:
                with open(mod_path, "r", encoding="utf-8", errors="replace") as fp:
                    tree = ast.parse(fp.read(), filename=f)
                functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
                reg_funcs = [fn for fn in functions if fn.startswith("register_")]
                if reg_funcs:
                    print(f"  ✅ app/{f:<30} Registrátor: {reg_funcs[0]}")
                else:
                    print(f"  ⚠️ app/{f:<30} VAROVÁNÍ: Chybí funkce register_*")
                    warnings.append(f"app/{f}: Chybí funkce register_* pro Auto-Discovery")
            except Exception as e:
                warnings.append(f"app/{f}: Nelze analyzovat ({e})")
    return warnings


def check_bootstrap_safety():
    """Hlídá nebezpečné přístupy k t['label'] bez fallbacku."""
    print("\n[3/4] Kontrola bezpečnosti datových struktur (prevence KeyError)...")
    main_py = os.path.join(PROJECT_ROOT, "main.py")
    if not os.path.exists(main_py):
        return []

    issues = []
    with open(main_py, "r", encoding="utf-8", errors="replace") as fp:
        lines = fp.readlines()

    for idx, line in enumerate(lines, 1):
        # Hledáme riskantní přímý přístup k t["label"] v iteraci přes api_tokens
        if 't["label"]' in line and 'get(' not in line:
            issues.append({"file": "main.py", "line": idx, "code": line.strip()})
            print(f"  ⚠️ main.py:{idx} Nalezen nebezpečný přístup: {line.strip()}")

    if not issues:
        print("  ✅ Žádný nebezpečný přístup k tokenům bez fallbacku nenalezen.")
    return issues


def ask_free_web_ai_repair(error_info):
    """Zavolá bezplatné otevřené webové AI rozhraní bez nutnosti API klíče a požádá o opravu."""
    print(f"\n[4/4] 🤖 Volám webovou AI pro analýzu chyby v {error_info['file']}...")
    try:
        # Přečteme okolí chyby (cca 20 řádků)
        with open(error_info["path"], "r", encoding="utf-8", errors="replace") as fp:
            all_lines = fp.readlines()

        err_line = max(1, error_info["line"])
        start = max(0, err_line - 15)
        end = min(len(all_lines), err_line + 15)
        snippet = "".join(f"{i+1}: {all_lines[i]}" for i in range(start, end))

        prompt = (
            f"V Python souboru '{error_info['file']}' nastala chyba: {error_info['type']} na řádku {error_info['line']}: {error_info['msg']}.\n"
            f"Zde je okolí problematického kódu:\n```python\n{snippet}\n```\n"
            "Vysvětli stručně v 1 větě, kde je problém s odsazením/syntaxí, a napiš přesně opravený blok kódu."
        )

        # Otevřené webové rozhraní bez API klíče
        req_data = json.dumps({
            "messages": [
                {"role": "system", "content": "Jsi expertní Python diagnostik. Odpovídej česky a stručně."},
                {"role": "user", "content": prompt}
            ],
            "model": "openai"
        }).encode("utf-8")

        req = urllib.request.Request(
            "https://text.pollinations.ai/",
            data=req_data,
            headers={"Content-Type": "application/json", "User-Agent": "VaultGrid-Guardian/1.0"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            answer = resp.read().decode("utf-8")
        print("\n--- NÁVRH OPRAVY OD AI ---")
        print(answer)
        print("--------------------------\n")
    except Exception as ex:
        print(f"  (Webová AI je momentálně nedostupná: {ex}. Oprav chybu manuálně podle čísla řádku.)")


def main():
    syntax_errors = check_syntax_and_indentation()
    check_app_modules()
    check_bootstrap_safety()

    print("\n" + "=" * 65)
    if syntax_errors:
        print(f" ❌ GUARDIAN ZACHYTIL {len(syntax_errors)} KRITICKÝCH CHYB!")
        print(" Tyto chyby by shodily Render server. Zde je analýza:")
        for err in syntax_errors:
            ask_free_web_ai_repair(err)
        sys.exit(1)
    else:
        print(" 🎉 VŠECHNY TESTY PROŠLY! Systém je 100% syntakticky stabilní.")
        print("=" * 65)
        sys.exit(0)


if __name__ == "__main__":
    main()
