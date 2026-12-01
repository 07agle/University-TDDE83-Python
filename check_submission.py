#!/usr/bin/env python3
"""Visa typannoteringar, ofärdiga kroppar, dokument och antal som kan saknas.

Kör i labbrepots rot, till exempel:
    python3 check_submission.py lab-b5 --types
    python3 check_submission.py lab-b6 --counts --min-modules 3 --min-pytest 10 --min-doctest 3

Kontrollen ger återkoppling. Handledaren bedömer själva lösningen.
"""

from __future__ import annotations

import argparse
import ast
import doctest
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

from check_docstrings import (
    FULL_SYNTAX,
    is_uv_template_function,
    iter_structure_candidates,
    python_files,
)


# --- Antal moduler, tester och doctests (OQ-327 Q6) --------------------------
#
# `--counts` räknar som handledarens labcheck.py (LAB_REQUIREMENTS["lab-B6"]:
# min_modules, min_pytest, min_doctest), så att ett par inte får [OK] här och
# sedan komplettering för för få moduler eller tester. Skriptet kopieras till
# mallrepot utan labcheck.py och får därför inte importera den. Det som MÅSTE
# vara lika står som kopior nedan, och tests/test_check_submission.py jämför
# varje kopia med labcheck.py, så att en ändring där fäller sviten:
#   * DOCTEST_RUNNER är tecken för tecken labcheck.py:s DOCTEST_RUNNER;
#   * UNCHANGED_STARTERS är labcheck.py:s `remind_if_unchanged` per labb;
#   * gränserna står INTE här: handin.toml skickar dem på kommandoraden, och
#     testet jämför handin.toml:s tal med LAB_REQUIREMENTS åt båda hållen.

# Kör i en separat process med samma Python som labcheck. Slutmarkören gör
# även ett för tidigt exit(0) vid import till en utebliven kontroll.
DOCTEST_RUNNER = dedent("""\
    import doctest
    import importlib.util
    import inspect
    import json
    import sys
    from pathlib import Path

    path = Path(sys.argv[1])
    module_parts = [] if path.name == "__init__.py" else [path.stem]
    import_root = path.parent
    while (import_root / "__init__.py").is_file():
        module_parts.insert(0, import_root.name)
        import_root = import_root.parent
    sys.path.insert(0, str(import_root))
    if path.parent != import_root:
        sys.path.insert(1, str(path.parent))
    module_name = ".".join(module_parts)
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    result = doctest.testmod(module)
    # Funktioner och metoder som doctest SJÄLV hittade, med minst ett exempel
    # utan +SKIP: B6:s golv räknar just dem.
    # Objekten doctest faktiskt hittade, inte en rekonstruktion ur namnen:
    # `__test__`-poster och property-getters når man inte med getattr.
    found = []

    class Finder(doctest.DocTestFinder):
        def _get_test(self, obj, name, module, globs, source_lines):
            test = super()._get_test(obj, name, module, globs, source_lines)
            if test is not None:
                found.append((obj, test))
            return test

    Finder().find(module)

    def underlying(obj):
        # Samma funktion via en bunden metod, classmethod/staticmethod eller
        # en property och dess fget räknas EN gång.
        if isinstance(obj, property):
            obj = obj.fget
        while isinstance(obj, (classmethod, staticmethod)) or inspect.ismethod(obj):
            obj = obj.__func__
        return obj

    functions = len(
        {
            id(underlying(obj))
            for obj, test in found
            if (inspect.isroutine(obj) or isinstance(obj, property))
            and any(not ex.options.get(doctest.SKIP) for ex in test.examples)
        }
    )
    print("LABCHECK_DOCTEST_FUNCTIONS=" + str(functions))
    print("LABCHECK_DOCTEST=" + json.dumps([result.failed, result.attempted - result.skipped, result.skipped]))
    sys.exit(bool(result.failed))
""")


# Orörda frivilliga startfiler (byte för byte de utdelade) räknas inte i
# doctestgolvet, som i labcheck.py:s _run_doctests, och sedan 2026-11-20
# (OQ-350 Q2) inte heller i antalet moduler, som i labcheck.py:s
# _check_file_structure.
# Ett värde är en hash eller en tuple (nuvarande, äldre, ...): en äldre version
# ur mallen räknas också som orörd, precis som i labcheck.py.
UNCHANGED_STARTERS = {
    "lab-b6": {
        "campus_starter.py": "924bf1312e996ac7a8e329ddc6545e7dbb9efbdfd37e48082bc5adb58b64a01c",
        "wordle_starter.py": (
            "77f8f56f3eee1608ae75b9010038aff7333f00ebf961ef06ea9fff44ce8557e0",
            "ef083450860ddf5ac74019905e4676c34f9be7d4af39015451cc544288244a78",
        ),
        "servicedesk_starter.py": "8b7b4b41089484cfcc8a9ba8aa1921481756968b3d5c15cd651b72577fec81e8",
        "budget_starter.py": "87e7318d3e11ee4d717841da76f9d8a2d2545c03b34c015c33e7d9aab0fd9e1e",
        "game_starter.py": "827ce7b476e35d9ad95a5baf08b18b96ebbd97569a3a5e82621c5d4d19f9deb6",
        "boardgame_starter.py": "25a9d10901aad135b46dc85574b7a4196e4468f5b6c0a29765618bfaf3d07ecb",
    },
}

UV_OK_MARKER = "CHECK_SUBMISSION_UV_OK"

# Som namngivna tupler och inte `except (A, B):`, som `ruff format` (mål 3.14)
# skriver om till `except A, B:` (PEP 758) – den formen kan studentens Python
# 3.12 inte läsa.
NOT_STARTED = (OSError, subprocess.TimeoutExpired)
UNREADABLE = (OSError, UnicodeDecodeError)


# Tidsgränser i sekunder. Insamlingen har labcheck.py:s 30 och doctesterna
# dess 60 (_count_pytest_tests och _run_doctests).
COLLECT_TIMEOUT = 30
DOCTEST_TIMEOUT = 60


def _kill_tree(process: subprocess.Popen) -> None:
    """Döda processen och allt den har startat.

    `uv run` startar studentens Python som ett barn till uv. Att döda bara uv
    lämnar en oändlig loop i studentens kod kvar på full fart
    (rc8-granskningen 2026-11-03), så hela gruppen dödas.

    Args:
        process: Processen, startad i en egen processgrupp.
    """
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(process.pid)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=30,
            )
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except NOT_STARTED:
        pass
    try:
        process.kill()
    except OSError:
        pass


def _run_tree(
    command: list[str], *, cwd: Path, timeout: int
) -> subprocess.CompletedProcess:
    """Kör ett kommando och döda hela processträdet om tiden tar slut.

    Args:
        command: Kommandot.
        cwd: Mappen det körs i.
        timeout: Högsta tid i sekunder.

    Returns:
        Den avslutade processen.

    Raises:
        subprocess.TimeoutExpired: Tiden tog slut; processerna är då dödade.
    """
    with subprocess.Popen(
        command,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        # En egen processgrupp, så att _kill_tree når studentens process.
        start_new_session=os.name != "nt",
        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        if os.name == "nt"
        else 0,
    ) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(process)
            # En process utanför gruppen kan hålla rören öppna; vänta inte
            # på den i all evighet.
            try:
                process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            raise
        except KeyboardInterrupt:
            # Den egna processgruppen får inte Ctrl+C från terminalen, så
            # utan detta lever studentens loop kvar när kontrollen avbryts
            # (rc9-granskningen 2026-11-03).
            _kill_tree(process)
            try:
                process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            raise
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def _uv_run(folder: Path, args: list[str], timeout: int) -> subprocess.CompletedProcess:
    """Kör `uv run --frozen ...` i labbmappen, som kursens övriga kontroller.

    Args:
        folder: Labbmappen, som är ett uv-projekt.
        args: Det som ska köras efter `uv run --frozen`.
        timeout: Högsta tid i sekunder.

    Returns:
        Den avslutade processen.
    """
    return _run_tree(["uv", "run", "--frozen", *args], cwd=folder, timeout=timeout)


def _uv_works(folder: Path) -> bool:
    """Kan uv starta projektets Python i mappen?

    Args:
        folder: Labbmappen.

    Returns:
        True om `uv run --frozen python` startade och skrev markören.
    """
    try:
        result = _uv_run(folder, ["python", "-c", f"print('{UV_OK_MARKER}')"], 300)
    except NOT_STARTED:
        return False
    return result.returncode == 0 and UV_OK_MARKER in (result.stdout or "")


def count_pytest_tests(folder: Path) -> int | None:
    """Räkna insamlade pytest-tester som labcheck.py:s _count_pytest_tests.

    Args:
        folder: Labbmappen.

    Returns:
        Antalet tester, eller None om pytest inte kunde köras. None är inte 0:
        då vet kontrollen ingenting om testerna.
    """
    try:
        result = _uv_run(folder, ["pytest", "--collect-only", "-q"], COLLECT_TIMEOUT)
    except NOT_STARTED:
        return None
    stdout = result.stdout or ""
    collected = re.search(r"(\d+) tests? collected", stdout)
    if collected:
        return int(collected.group(1))
    if "no tests collected" in stdout or "no tests ran" in stdout:
        return 0
    if result.returncode != 0:
        return None
    return sum(
        1
        for line in stdout.split("\n")
        if " test " in line.lower() or line.strip().startswith("test_")
    )


def _docstring_examples(tree: ast.Module) -> tuple[bool, bool]:
    """Har filen doctestexempel, som labcheck.py:s _run_doctests avgör det?

    Args:
        tree: Filens syntaxträd.

    Returns:
        (has_examples, worth_running): exempel i en def/class på modulnivå
        eller i modulens docstring, och om doctest alls behöver köras.

    Raises:
        ValueError: En docstring har ett felskrivet exempel, t.ex. `>>>x`.
    """
    parser = doctest.DocTestParser()
    # Ett namn per kvalificerat namn, som i labcheck.py: en senare definition
    # med samma namn ersätter den tidigare.
    examples: dict[str, list] = {}

    def collect(node: ast.AST, prefix: str = "") -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = prefix + child.name
                doc = ast.get_docstring(child) or ""
                examples[name] = parser.get_examples(doc)
                collect(child, name + ".")

    collect(tree)
    has_examples = any(examples.values()) or bool(
        parser.get_examples(ast.get_docstring(tree) or "")
    )
    any_docstring_examples = any(
        parser.get_examples(ast.get_docstring(node) or "")
        for node in ast.walk(tree)
        if isinstance(
            node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        )
    )
    assigns_doctests = any(
        (isinstance(target, ast.Name) and target.id == "__test__")
        or (isinstance(target, ast.Attribute) and target.attr == "__doc__")
        for node in ast.walk(tree)
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
        for target in (node.targets if isinstance(node, ast.Assign) else [node.target])
    )
    return has_examples, any_docstring_examples or assigns_doctests


ANALYZE_FLAG = "--analyze-sources"
ANALYSIS_MARKER = "CHECK_SUBMISSION_ANALYSIS="


def analyze_sources(paths: list[str]) -> list[dict[str, object]]:
    """Läs och tolka filerna med den Python som kör funktionen.

    Körs av `--counts` med PROJEKTETS Python (via uv), inte med den som kör
    handin.py: en äldre Python kan inte läsa 3.14-syntax och fick då gissa.

    Args:
        paths: Filerna som ska läsas.

    Returns:
        En post per fil: `error` (unreadable, syntax, malformed) med `detail`,
        eller `has_examples` och `worth_running`.
    """
    found: list[dict[str, object]] = []
    for name in paths:
        try:
            source = Path(name).read_text(encoding="utf-8-sig")
        except UNREADABLE:
            found.append({"error": "unreadable"})
            continue
        try:
            tree = ast.parse(source, filename=name)
        except SyntaxError as error:
            found.append({"error": "syntax", "detail": str(error.lineno)})
            continue
        try:
            has_examples, worth_running = _docstring_examples(tree)
        except ValueError as error:
            found.append({"error": "malformed", "detail": str(error)})
            continue
        found.append({"has_examples": has_examples, "worth_running": worth_running})
    return found


def _project_analysis(folder: Path, paths: list[Path]) -> list[dict] | None:
    """Kör analyze_sources med projektets Python. None = kunde inte köras.

    Args:
        folder: Labbmappen.
        paths: Filerna som ska läsas.

    Returns:
        En post per fil, eller None.
    """
    if not paths:
        return []
    script = str(Path(__file__).resolve())
    try:
        result = _uv_run(
            folder,
            ["python", script, ANALYZE_FLAG, *[str(path.resolve()) for path in paths]],
            120,
        )
    except NOT_STARTED:
        return None
    for line in (result.stdout or "").splitlines():
        if line.startswith(ANALYSIS_MARKER):
            found = json.loads(line[len(ANALYSIS_MARKER) :])
            return found if len(found) == len(paths) else None
    return None


def _lock_is_current(folder: Path) -> bool:
    """Stämmer uv.lock med pyproject.toml?

    Med en inaktuell uv.lock kör `uv run --frozen` en miljö där ett nytt
    beroende saknas, och en korrekt doctest ser då ut att misslyckas.

    Args:
        folder: Labbmappen.

    Returns:
        True om mappen inte är ett uv-projekt eller om `uv lock --check` godtar
        uv.lock, annars False.
    """
    if not (folder / "pyproject.toml").is_file():
        return True
    try:
        result = _run_tree(["uv", "lock", "--check"], cwd=folder, timeout=120)
    except NOT_STARTED:
        return False
    return result.returncode == 0


def _is_unchanged_starter(
    folder: Path, path: Path, unchanged: dict[str, str | tuple[str, ...]]
) -> bool:
    """Om filen är en frivillig startfil som ligger kvar orörd.

    Args:
        folder: Labbmappen.
        path: Filen.
        unchanged: Labbens poster i UNCHANGED_STARTERS.

    Returns:
        True om filen har en av startfilens hashar, annars False (också
        när filen inte kan läsas).
    """
    expected = unchanged.get(path.relative_to(folder).as_posix())
    if not expected:
        return False
    try:
        source = path.read_text(encoding="utf-8-sig")
    except UNREADABLE:
        return False
    accepted = (expected,) if isinstance(expected, str) else tuple(expected)
    return hashlib.sha256(source.encode()).hexdigest() in accepted


def check_counts(
    folder: Path, *, min_modules: int, min_pytest: int, min_doctest: int
) -> tuple[list[str], list[str], dict[str, int | None]]:
    """Räkna moduler, pytest-tester och funktioner med doctests.

    Räknar som labcheck.py och kör dessutom varje fils doctests: ett exempel
    som inte stämmer är ett problem i vilken fil som helst, även i test_*.py.
    Allt som tolkar eller kör studentens kod gör det med projektets Python.

    Talen är labcheck.py:s när labcheck körs som README:t beskriver, från
    inlämningens eget projekt (`uv run python labcheck.py …`): labcheck kör
    doctesterna med sin egen Python, och startas den utanför projektet saknas
    projektets beroenden där (rc6-granskningen 2026-11-03, punkt 4).

    Args:
        folder: Labbmappen, ett uv-projekt.
        min_modules: Minsta antal .py-filer som inte heter test_* och inte
            är en orörd startfil.
        min_pytest: Minsta antal pytest-tester.
        min_doctest: Minsta antal funktioner med doctests utanför test_*.py.

    Returns:
        Problem, anteckningar om det som inte kunde kontrolleras, och de
        uppmätta talen (None = kunde inte mätas).
    """
    problems, notes = [], []
    counted: dict[str, int | None] = {"modules": None, "pytest": None, "doctest": None}
    if not folder.is_dir():
        return [f"Mappen {folder} saknas."], notes, counted
    # Labbens namn ur argumentet, inte ur den upplösta sökvägen: en symlänk
    # lab-b6 till en mapp med annat namn ska behålla startfilernas undantag.
    lab = Path(os.path.abspath(folder)).name.lower()
    unchanged = UNCHANGED_STARTERS.get(lab, {})
    files = python_files(folder)
    modules = len(
        [
            path
            for path in files
            if not path.name.startswith("test_")
            and not _is_unchanged_starter(folder, path, unchanged)
        ]
    )
    counted["modules"] = modules
    if modules < min_modules:
        problems.append(
            f"För få moduler: {modules} st, kravet är minst {min_modules}. "
            "En modul är en .py-fil vars namn inte börjar med test_. Orörda "
            "utdelade *_starter.py räknas inte."
        )

    uv_ok = _uv_works(folder)
    if not uv_ok:
        notes.append(
            f"uv kunde inte starta projektets Python i {folder} – pytest-tester "
            "och doctests kunde inte räknas. Prova: cd "
            f"{folder} && uv run python --version"
        )
        return problems, notes, counted
    if not _lock_is_current(folder):
        notes.append(
            f"uv.lock stämmer inte med pyproject.toml i {folder}, så testerna "
            "kunde inte köras i rätt miljö. Kör: cd "
            f"{folder} && uv lock && uv sync – och committa sedan uv.lock."
        )
        return problems, notes, counted

    if min_pytest > 0:
        tests = count_pytest_tests(folder)
        counted["pytest"] = tests
        if tests is None:
            notes.append(
                "Pytest-testerna kunde inte räknas. Prova: cd "
                f"{folder} && uv run pytest --collect-only -q"
            )
        elif tests < min_pytest:
            problems.append(
                f"För få pytest-tester: {tests} st, kravet är minst {min_pytest}."
            )

    unknown = False
    candidates = []
    # Filerna räknas om EFTER pytest-insamlingen, som i labcheck.py: en
    # conftest.py kan skapa en modul under insamlingen.
    for path in python_files(folder):
        if _is_unchanged_starter(folder, path, unchanged):
            continue
        candidates.append(path)
    # Känd skillnad (rc8, nit 2): filerna analyseras i ett svep före körningen,
    # så en import som skriver om en senare fil syns inte här men i labcheck.
    analysis = _project_analysis(folder, candidates)
    if analysis is None:
        notes.append(
            "Filerna kunde inte läsas med projektets Python, så antalet "
            "funktioner med doctests kunde inte räknas."
        )
        return problems, notes, counted

    functions = 0
    for path, facts in zip(candidates, analysis):
        rel = path.relative_to(folder).as_posix()
        hint = f"Kör: cd {folder} && uv run python -m doctest {rel} -v"
        error = facts.get("error")
        if error == "unreadable":
            notes.append(f"{rel}: kunde inte läsas.")
            unknown = True
            continue
        if error == "syntax":
            problems.append(f"{path.name}: syntaxfel.")
            continue
        if error == "malformed":
            problems.append(
                f"{rel}: en doctest är felskriven ({facts.get('detail')}). Efter "
                f">>> ska det stå ett mellanslag. {hint}"
            )
            continue
        if not facts["worth_running"]:
            continue
        try:
            result = _uv_run(
                folder,
                ["python", "-c", DOCTEST_RUNNER, str(path.resolve())],
                DOCTEST_TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            problems.append(f"{rel}: doctesterna tog för lång tid och avbröts. {hint}")
            continue
        except OSError:
            unknown = True
            continue
        lines = (result.stdout or "").splitlines()
        if result.returncode != 0:
            problems.append(f"{rel}: minst en doctest stämmer inte. {hint}")
            continue
        if not lines or not lines[-1].startswith("LABCHECK_DOCTEST="):
            problems.append(f"{rel}: doctesterna kördes inte färdigt. {hint}")
            continue
        failed, attempted, skipped = json.loads(lines[-1][len("LABCHECK_DOCTEST=") :])
        if failed or (facts["has_examples"] and attempted + skipped == 0):
            problems.append(
                f"{rel}: doctesterna misslyckades eller kördes inte. {hint}"
            )
            continue
        if not path.name.startswith("test_"):
            prefix = "LABCHECK_DOCTEST_FUNCTIONS="
            functions += next(
                (int(line[len(prefix) :]) for line in lines if line.startswith(prefix)),
                0,
            )
    if unknown:
        notes.append("Antalet funktioner med doctests kunde inte räknas.")
        return problems, notes, counted
    counted["doctest"] = functions
    if functions < min_doctest:
        problems.append(
            f"För få funktioner med doctests: {functions} st, kravet är minst "
            f"{min_doctest}. En funktion räknas när dess docstring har minst "
            "ett exempel med >>> som körs, i en fil vars namn inte börjar "
            "med test_. Orörda utdelade *_starter.py räknas inte."
        )
    return problems, notes, counted


# En Markdown-rubrik vars text INNEHÅLLER ordet arkitektur, skiftlägesokänsligt:
# `## Arkitektur`, `## 4. Arkitektur`, `## Programmets arkitektur`,
# `## **Arkitektur**`, eller en sådan rad understruken med = eller -. Miniminivån
# säger bara "ett kort avsnitt om arkitekturen", så rubrikens form är fri.
# Engelska "Architecture" godtas inte: labbtexten och README-mallen säger
# Arkitektur. Uttrycket och read_markdown är tecken för tecken lika i
# labcheck.py och check_submission.py; tests/test_check_submission.py jämför dem.
ARCHITECTURE_HEADING = re.compile(
    r"^ {0,3}#{1,6}[ \t]+[^\n]*arkitektur"
    r"|^ {0,3}[^\n]*arkitektur[^\n]*\n {0,3}(=+|-+)[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)


def read_markdown(path: Path) -> str:
    """Läs en Markdown-fil utan BOM och med bara LF som radslut.

    Args:
        path: Filen.

    Returns:
        Texten; CRLF och ensamma CR är LF, och ogiltig UTF-8 är ersatt.
    """
    text = path.read_bytes().decode("utf-8-sig", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def check_documentation(folder: Path) -> list[str]:
    """Kontrollera slutprojektets README.md och arbetslogg.

    README.md ska ha en rubrik som innehåller ordet arkitektur, och minst en
    av PAIR_LOG.md och WORK_LOG.md ska finnas och inte vara tom (OQ-350 Q2,
    Jonas 2026-11-20): att filerna fanns räckte inte, eftersom `uv init`
    alltid skapar en tom README.md. Samma regler som labcheck.py.

    Args:
        folder: Labbmappen.

    Returns:
        Problem att rätta.
    """
    problems = []
    readme = folder / "README.md"
    if not readme.is_file():
        problems.append("README.md saknas.")
    elif not ARCHITECTURE_HEADING.search(read_markdown(readme)):
        problems.append(
            "README.md saknar avsnittet Arkitektur: en rubrik som ## Arkitektur, "
            "med ett kort stycke om modulerna och deras ansvar (B6.5)."
        )
    logs = [folder / name for name in ("PAIR_LOG.md", "WORK_LOG.md")]
    present = [path for path in logs if path.is_file()]
    if not present:
        problems.append("PAIR_LOG.md saknas (WORK_LOG.md om du arbetar ensam).")
    elif not any(read_markdown(path).strip() for path in present):
        names = " och ".join(path.name for path in present)
        verb = "är tom" if len(present) == 1 else "är tomma"
        problems.append(f"{names} {verb}. Vad loggen ska innehålla står i B6.5.")
    return problems


def check_folder(
    folder: Path,
    *,
    types: bool = False,
    stubs: bool = False,
    documentation: bool = False,
) -> tuple[list[str], list[str]]:
    """Returnera problem och filer som kontrollen inte kunde läsa.

    Args:
        folder: Labbmappen.
        types: Kontrollera typannoteringar med handledarverktygets undantag.
        stubs: Leta efter tomma funktionskroppar utanför protokoll.
        documentation: Kontrollera slutprojektets README och arbetslogg.

    Returns:
        Problem att rätta och anteckningar om överhoppade filer.
    """
    problems, notes = [], []
    if not folder.is_dir():
        return [f"Mappen {folder} saknas."], notes
    if documentation:
        problems += check_documentation(folder)
    for path in python_files(folder):
        # Oanvända frivilliga alternativ ska inte ge råd om tomma kroppar.
        if path.name.endswith("_starter.py") and not types:
            continue
        try:
            tree = ast.parse(path.read_bytes(), filename=str(path))
        except SyntaxError:
            if sys.version_info < FULL_SYNTAX:
                notes.append(f"{path.name}: kunde inte läsas med denna Python-version.")
            else:
                problems.append(f"{path.name}: syntaxfel.")
            continue
        except OSError:
            notes.append(f"{path.name}: kunde inte läsas.")
            continue
        protocol_functions = {
            id(node)
            for cls in ast.walk(tree)
            if isinstance(cls, ast.ClassDef)
            and any(
                ast.unparse(base).split(".")[-1] == "Protocol" for base in cls.bases
            )
            for node in cls.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        for node, _ in iter_structure_candidates(tree):
            if path.name.startswith("test_") and node.name.startswith("test_"):
                continue
            if is_uv_template_function(node):
                continue
            where = f"{path.relative_to(folder)}:{node.lineno}: {node.name}"
            if types:
                if node.returns is None:
                    problems.append(f"{where} saknar returtyp.")
                all_args = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
                all_args += [
                    arg
                    for arg in (node.args.vararg, node.args.kwarg)
                    if arg is not None
                ]
                for arg in all_args:
                    if arg.annotation is None and (
                        arg.arg not in {"self", "cls"}
                        or arg is node.args.vararg
                        or arg is node.args.kwarg
                    ):
                        problems.append(f"{where}: {arg.arg} saknar typ.")
            body = node.body[1:] if ast.get_docstring(node) is not None else node.body
            empty = not body or all(
                isinstance(item, ast.Pass)
                or isinstance(item, ast.Expr)
                and isinstance(item.value, ast.Constant)
                and item.value.value is Ellipsis
                for item in body
            )
            abstract = any(
                ast.unparse(item).split(".")[-1] in {"abstractmethod", "overload"}
                for item in node.decorator_list
            )
            if (
                stubs
                and not path.name.endswith("_starter.py")
                and empty
                and id(node) not in protocol_functions
                and not abstract
            ):
                problems.append(
                    f"{where} har en tom kropp; kontrollera att den är färdig."
                )
    return problems, notes


def main(argv: list[str] | None = None) -> int:
    """Kör kontrollen och ge exitkod 1 när något behöver ses över.

    Args:
        argv: Kommandoradsargument, eller None för sys.argv.

    Returns:
        Noll om inget hittades, ett vid problem och två om något (en fil, uv
        eller pytest) inte kunde kontrolleras men inget problem hittades.
    """
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure:
        reconfigure(errors="replace")
    arguments = sys.argv[1:] if argv is None else argv
    if arguments[:1] == [ANALYZE_FLAG]:
        # Intern del av --counts: körs med projektets Python, se analyze_sources.
        print(ANALYSIS_MARKER + json.dumps(analyze_sources(arguments[1:])))
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--types", action="store_true")
    parser.add_argument("--stubs", action="store_true")
    parser.add_argument("--documentation", action="store_true")
    parser.add_argument("--counts", action="store_true")
    parser.add_argument("--min-modules", type=int)
    parser.add_argument("--min-pytest", type=int)
    parser.add_argument("--min-doctest", type=int)
    args = parser.parse_args(argv)
    limits = (args.min_modules, args.min_pytest, args.min_doctest)
    if args.counts and None in limits:
        parser.error("--counts kräver --min-modules, --min-pytest och --min-doctest")
    problems, notes = [], []
    # I ett rent --counts-läge avgör projektets Python vad som går att läsa:
    # en anteckning om att handin.py:s äldre Python inte kunde läsa en fil
    # får då inte göra en fullt mätt körning till "kunde inte kontrolleras".
    if args.types or args.stubs or args.documentation or not args.counts:
        problems, notes = check_folder(
            args.folder,
            types=args.types,
            stubs=args.stubs,
            documentation=args.documentation,
        )
    if args.counts:
        more_problems, more_notes, counted = check_counts(
            args.folder,
            min_modules=args.min_modules,
            min_pytest=args.min_pytest,
            min_doctest=args.min_doctest,
        )
        # check_folder och check_counts säger samma sak om ett syntaxfel.
        problems += [line for line in more_problems if line not in problems]
        notes += [line for line in more_notes if line not in notes]
        shown = {
            key: "okänt" if value is None else str(value)
            for key, value in counted.items()
        }
        print(
            f"Räknat i {args.folder}: moduler {shown['modules']} (krav minst "
            f"{args.min_modules}), pytest-tester {shown['pytest']} (krav minst "
            f"{args.min_pytest}), funktioner med doctests {shown['doctest']} "
            f"(krav minst {args.min_doctest})."
        )
    for line in notes + problems:
        print(line)
    things = "sak" if len(problems) == 1 else "saker"
    unchecked = "sak" if len(notes) == 1 else "saker"
    print(
        f"{len(problems)} {things} att se över i {args.folder}; "
        f"{len(notes)} {unchecked} kunde inte kontrolleras."
    )
    if problems:
        return 1
    return 2 if notes else 0


if __name__ == "__main__":
    raise SystemExit(main())
