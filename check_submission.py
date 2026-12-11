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

# Kör i en separat process med projektets Python. Slutmarkören gör även ett
# för tidigt exit(0) vid import till en utebliven kontroll.
DOCTEST_RUNNER = dedent("""\
    import ast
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
    # Bara en fil med relativ import (`from .x import …`) importeras som del av
    # sitt paket; alla andra laddas direkt från filen som tidigare. En relativ
    # import kräver paketet, och ett paket kan sakna __init__.py (namespace-
    # paket, kapitel 4). Då räknas namnet från inlämningsmappen, som
    # verktygen kör i.
    try:
        relative = any(
            isinstance(node, ast.ImportFrom) and node.level > 0
            for node in ast.walk(ast.parse(path.read_bytes()))
        )
    except (SyntaxError, ValueError):
        relative = False
    project_root = Path.cwd().resolve()
    if relative and project_root in import_root.parents:
        module_parts = [*import_root.relative_to(project_root).parts, *module_parts]
        import_root = project_root
    sys.path.insert(0, str(import_root))
    if path.parent != import_root:
        if path.stem in sys.stdlib_module_names:
            # Sist, så att filen (desk/statistics.py) inte skuggar den
            # standardmodul den själv importerar.
            sys.path.append(str(path.parent))
        else:
            sys.path.insert(1, str(path.parent))
    module_name = ".".join(module_parts)
    if relative and path.parent != import_root and module_parts[0] not in sys.modules:
        # Via paketet, så att __init__.py körs först; annars faller en
        # relativ import när __init__.py återexporterar modulen.
        module = importlib.import_module(module_name)
    else:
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


# Orörda frivilliga startfiler (efter normalisering av BOM och radslut) räknas inte i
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


# Samma tidsgränser som i labcheck.py, i sekunder.
COLLECT_TIMEOUT = 30
PYTEST_TIMEOUT = 60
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
    command: list[str], *, cwd: Path, timeout: int, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Kör ett kommando och döda hela processträdet om tiden tar slut.

    Args:
        command: Kommandot.
        cwd: Mappen det körs i.
        timeout: Högsta tid i sekunder.
        env: Miljön för processen. None ärver anroparens miljö.

    Returns:
        Den avslutade processen.

    Raises:
        subprocess.TimeoutExpired: Tiden tog slut; processerna är då dödade.
    """
    with subprocess.Popen(
        command,
        cwd=cwd,
        env=env,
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
    if result.returncode == 5 and not stdout.strip():
        return 0  # tom svit med `-q` i addopts: pytest skriver ingenting
    # Med `-q` i projektets addopts blir `--collect-only -q` dubbelt tyst
    # och skriver bara en rad per fil: "test_game.py: 10".
    per_file = re.findall(r"^\S+\.py: (\d+)$", stdout, flags=re.MULTILINE)
    if per_file:
        return sum(int(count) for count in per_file)
    if result.returncode != 0:
        return None
    return sum(
        1
        for line in stdout.split("\n")
        if " test " in line.lower() or line.strip().startswith("test_")
    )


def _run_b6_pytest(folder: Path) -> tuple[int | None, bool]:
    """Returnera antal passerade tester och om sviten misslyckades."""
    try:
        result = _uv_run(folder, ["pytest", "-v"], PYTEST_TIMEOUT)
    except NOT_STARTED:
        return None, False
    if result.returncode == 5:  # Pytests exitkod för en tom svit.
        return 0, False
    if result.returncode not in (0, 1, 2):
        return None, False

    # Samma utfall fyller golvet som i labcheck.py:s _check_pytest_outcomes.
    pattern = r"(\d+) (passed|skipped|xfailed|xpassed|failed|errors?)\b"
    for line in reversed((result.stdout or "").splitlines()):
        outcomes = {word: int(number) for number, word in re.findall(pattern, line)}
        if outcomes:
            passed = outcomes.get("passed", 0) + outcomes.get("xpassed", 0)
            return passed, result.returncode != 0
    return None, False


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
        source = path.read_bytes()
    except OSError:
        return False
    source = source.replace(b"\r\n", b"\n")
    source = source.removeprefix(b"\xef\xbb\xbf").replace(b"\r", b"\n")
    accepted = (expected,) if isinstance(expected, str) else tuple(expected)
    return hashlib.sha256(source).hexdigest() in accepted


def _is_test_file_for_floors(relative: Path, *, b6: bool) -> bool:
    return relative.name.startswith("test_") or (
        b6 and (relative.name == "conftest.py" or "tests" in relative.parts[:-1])
    )


def _doctest_command(folder: Path, path: Path) -> str:
    """Välj kommandot för en B6-fil med eller utan paket."""
    package = None
    for parent in path.parents:
        if parent == folder or not (parent / "__init__.py").is_file():
            break
        package = parent
    if package is not None:
        target = package.relative_to(folder).as_posix()
        return f"uv run pytest --doctest-modules {target} -v"
    return f"uv run python -m doctest {path.relative_to(folder).as_posix()} -v"


def check_counts(
    folder: Path, *, min_modules: int, min_pytest: int, min_doctest: int
) -> tuple[list[str], list[str], dict[str, int | None]]:
    """Räkna moduler, pytest-tester och funktioner med doctests.

    Räknar som labcheck.py och kör varje fils doctests: ett exempel
    som inte stämmer är ett problem i vilken fil som helst, även i testfiler.
    Allt som tolkar eller kör studentens kod gör det med projektets Python.

    Args:
        folder: Labbmappen, ett uv-projekt.
        min_modules: Minsta antal moduler utanför testfiler och orörda startfiler.
        min_pytest: Minsta antal pytest-tester (passerade i B6).
        min_doctest: Minsta antal funktioner med doctests i programkoden.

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
    b6 = lab == "lab-b6"
    unchanged = UNCHANGED_STARTERS.get(lab, {})
    files = python_files(folder)
    modules = len(
        [
            path
            for path in files
            if not _is_test_file_for_floors(path.relative_to(folder), b6=b6)
            and not _is_unchanged_starter(folder, path, unchanged)
        ]
    )
    counted["modules"] = modules
    if modules < min_modules:
        excluded = (
            "Testfiler (test_*.py, conftest.py och filer under tests/) räknas inte."
            if b6
            else "En modul är en .py-fil vars namn inte börjar med test_."
        )
        problems.append(
            f"För få moduler: {modules} st, kravet är minst {min_modules}. "
            f"{excluded} Orörda utdelade *_starter.py räknas inte."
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
        if b6:
            pytest_command = "uv run pytest -v"
            tests, failed = _run_b6_pytest(folder)
            if failed:
                problems.append(
                    f"Vissa pytest-tester misslyckas. Kör: cd {folder} && {pytest_command}"
                )
        else:
            pytest_command = "uv run pytest --collect-only -q"
            tests = count_pytest_tests(folder)
            failed = False
        counted["pytest"] = tests
        if tests is None:
            notes.append(
                "Pytest-testerna kunde inte räknas. Prova: cd "
                f"{folder} && {pytest_command}"
            )
        elif tests < min_pytest and not failed:
            # Som labcheck.py: en röd svit rapporteras som misslyckade tester,
            # inte också som för få passerade.
            description = "pytest-tester som passerar" if b6 else "pytest-tester"
            problems.append(
                f"För få {description}: {tests} st, kravet är minst {min_pytest}."
            )

    unknown = False
    candidates = []
    # Filerna räknas om EFTER att pytest har samlat in testerna: en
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
        relative = path.relative_to(folder)
        rel = relative.as_posix()
        command = (
            _doctest_command(folder, path)
            if b6
            else f"uv run python -m doctest {rel} -v"
        )
        hint = f"Kör: cd {folder} && {command}"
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
        if not _is_test_file_for_floors(relative, b6=b6):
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
        location = (
            "i programkoden" if b6 else "i en fil vars namn inte börjar med test_"
        )
        problems.append(
            f"För få funktioner med doctests: {functions} st, kravet är minst "
            f"{min_doctest}. En funktion räknas när dess docstring har minst "
            f"ett exempel med >>> som körs, {location}. "
            "Orörda utdelade *_starter.py räknas inte."
        )
    return problems, notes, counted


# En Markdown-rubrik vars text INNEHÅLLER ordet Moduler, Modulerna eller
# Modules, eller ordet arkitektur från den äldre mallen, skiftlägesokänsligt:
# `## Moduler`, `## 3. Moduler`, `## Programmets moduler`, `## **Moduler**`,
# eller en sådan rad understruken med = eller -. README-mallen i B6.7 har fyra
# rubriker (Jonas 2026-11-29, OQ-301 Q20 A); verktyget kontrollerar bara
# Moduler, och rubrikens form är fri. Ensamt "modul" godtas inte, så en
# kommentar som `# Kör doctest för varje modul` i ett kodblock eller en titel
# som `# Modulär planerare` räknas inte. Uttrycket och read_markdown är tecken
# för tecken lika i labcheck.py och check_submission.py;
# tests/test_check_submission.py jämför dem.
MODULES_HEADING = re.compile(
    r"^ {0,3}#{1,6}[ \t]+[^\n]*(?:\bmodul(?:er|erna|es)\b|arkitektur)"
    r"|^ {0,3}[^\n]*(?:\bmodul(?:er|erna|es)\b|arkitektur)[^\n]*\n {0,3}(=+|-+)[ \t]*$",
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
    """Kontrollera slutprojektets README.md.

    README.md ska ha en rubrik som innehåller ordet Moduler.
    Samma regel finns i labcheck.py.

    Args:
        folder: Labbmappen.

    Returns:
        Problem att rätta.
    """
    problems = []
    readme = folder / "README.md"
    if not readme.is_file():
        problems.append("README.md saknas.")
    elif not MODULES_HEADING.search(read_markdown(readme)):
        problems.append(
            "README.md saknar avsnittet Moduler: en rubrik som ## Moduler, "
            "med en rad per fil om dess ansvar (B6.7)."
        )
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
        documentation: Kontrollera slutprojektets README.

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
