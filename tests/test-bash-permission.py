#!/usr/bin/env python3
"""Tests für check-bash-permission.py – verifiziert deny/allow/ask (WSL-native Toolchain)."""
import sys
import os
from functools import partial

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from importlib import import_module

hook = import_module("prozesscode.hooks.check-bash-permission")

# Die Fälle prüfen wie in einer Session, für die Claude Code dieses Scratchpad nennt
# (`scratchpad_dir` der Hook-Eingabe, Form wie unter 2.1.337).
SCRATCH = "/tmp/claude-1000/s/716112625768/scratchpad"
check_command = partial(hook.check_command, scratchpad=SCRATCH)
split_compound_command = hook.split_compound_command
has_unsafe_output_redirect = partial(hook.has_unsafe_output_redirect, scratchpad=SCRATCH)
normalize_repo_paths = hook.normalize_repo_paths
build_allow_output = hook._build_allow_output

strip_heredoc_bodies = hook.strip_heredoc_bodies
expand_segment = hook.expand_segment
mask_data_strings = hook.mask_data_strings

# Repo-Root wie der Hook ihn auf dieser Maschine auflöst (für Pfad-Normalisierungs-Tests).
REPO_ROOT = hook._NORMALIZE_ROOT


class Colors:
    GREEN = "\033[92m"
    RED = "\033[91m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


def assert_decision(command: str, expected: str, description: str = "") -> bool:
    decision, reason, log_type = check_command(command)
    label = description or command
    if decision == expected:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [{expected:12s}] {label}")
        return True
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [{expected:12s}] {label}")
        print(f"       Got: {decision!r} (log_type={log_type!r}) | reason: {reason[:80] if reason else ''}")
        return False


# ---------------------------------------------------------------------------

def test_compound_detection() -> int:
    print(f"\n{Colors.BOLD}=== Compound-Command-Erkennung & Splitting ==={Colors.RESET}")
    failures = 0

    compound_cases = [
        ("ls -la", False, "Einfacher Befehl"),
        ("ls | grep foo", True, "Pipe"),
        ("ls && echo done", True, "AND"),
        ("echo hello; echo world", True, "Semikolon"),
        ("echo 'hello | world'", False, "Pipe in Single-Quotes"),
        ('echo "hello && world"', False, "AND in Double-Quotes"),
        ('echo "a | b"', False, "Pipe in Double-Quotes"),
    ]
    for command, expected, desc in compound_cases:
        result = len(split_compound_command(command)) > 1
        if result == expected:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [compound={str(expected):5s}] {desc}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [compound={str(expected):5s}] {desc}: {command}")
            print(f"       Got: {result}")
            failures += 1

    split_cases = [
        ("ls | grep foo", ["ls", "grep foo"], "| → 2 Segmente"),
        ("ls -la && echo done", ["ls -la", "echo done"], "&& → 2 Segmente"),
        ("a; b; c", ["a", "b", "c"], "; → 3 Segmente"),
        ("a || b", ["a", "b"], "|| → 2 Segmente"),
        ('echo "a && b" 2>&1 | tail -60', ['echo "a && b" 2>&1', 'tail -60'], "&& in Quotes bleibt Segment, dann Pipe-Split"),
        ("grep foo file | wc -l", ["grep foo file", "wc -l"], "grep | wc"),
    ]
    for command, expected_segs, desc in split_cases:
        result = split_compound_command(command)
        if result == expected_segs:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [split      ] {desc}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [split      ] {desc}: {command}")
            print(f"       Expected: {expected_segs}")
            print(f"       Got:      {result}")
            failures += 1

    return failures


def test_redirect_detection() -> int:
    print(f"\n{Colors.BOLD}=== Redirect-Detektion ==={Colors.RESET}")
    failures = 0

    # (command, expected_has_unsafe_redirect, description)
    cases = [
        # Sicher: kein Redirect
        ("ls -la", False, "kein Redirect"),
        ("grep pattern file", False, "kein Redirect"),
        ("grep '>' file", False, "Pipe in Single-Quote ist kein Redirect"),
        # Sicher: erlaubte Ziele
        ("echo text > /dev/null", False, "/dev/null"),
        ("cat file > /dev/null", False, "cat > /dev/null"),
        (f"echo text > {SCRATCH}/output.txt", False, "Scratchpad"),
        (f"grep foo file >> {SCRATCH}/results.txt", False, "append zu Scratchpad"),
        # .claude/tmp/ ist seit S121 KEIN Schreibziel mehr (OBS-S111-4): Wegwerf-
        # Artefakte gehören ins Scratchpad, sonst bleiben sie im Repo liegen.
        ("echo text > .claude/tmp/output.txt", True, ".claude/tmp/ nicht mehr erlaubt"),
        ("cat file > /dev/stderr", False, "/dev/stderr"),
        # Sicher: File-Descriptor-Redirect (2>&1 etc.)
        ("dotnet build 2>&1", False, "2>&1 kein Datei-Redirect"),
        ("some-cmd >&2", False, ">&2 kein Datei-Redirect"),
        # Unsicher: Redirect zu Produktionsdateien
        ("echo '' > CLAUDE.md", True, "Redirect auf CLAUDE.md"),
        ("cat /dev/null > Server/Program.cs", True, "cat > .cs-Datei"),
        ("sort output.txt > important_file.cs", True, "sort > .cs"),
        ("grep -v test file > file", True, "grep > gleiche Datei"),
        ("echo bad > .claude/settings.json", True, "Redirect auf settings.json"),
        ("echo text >> prozesscode/hooks/check-bash-permission.py", True, "Append auf Hook"),
        ("echo text > /tmp/file", True, "/tmp/ ist kein erlaubtes Verzeichnis"),
    ]

    for command, expected, desc in cases:
        result = has_unsafe_output_redirect(command)
        if result == expected:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [unsafe={str(expected):5s}] {desc}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [unsafe={str(expected):5s}] {desc}: {command}")
            print(f"       Got: {result}")
            failures += 1

    return failures


def test_deny_patterns() -> int:
    print(f"\n{Colors.BOLD}=== Wrong-Approach-Patterns (kein Override ohne Marker) ==={Colors.RESET}")
    failures = 0

    deny_cases = [
        # dotnet test: immer via Script
        ("dotnet test", "dotnet test direkt"),
        ("dotnet test --filter FooTest", "dotnet test mit Filter"),
        ("dotnet test | tail -60", "dotnet test mit Pipe"),
        # Stryker: immer via Script, nie direkt
        ("dotnet stryker", "Stryker allein"),
        ("dotnet stryker --mutate src/Foo.cs", "Stryker --mutate allein"),
        # python3 mit absolutem Pfad
        ("python3 /tmp/script.py", "python3 /tmp/"),
        ("python3 /absolute/path/script.py", "python3 absoluter Pfad"),
        ("python3 ~/scripts/foo.py", "python3 ~/..."),
        # Hinweis: absoluter Repo-Pfad zu .claude-Script wird seit OBS-1 normalisiert → allow
        # (s. test_path_normalization). Fremde absolute Pfade bleiben deny.
        # git add -f: Secrets-Risiko, kein Override
        ("git add -f .env", "git add -f"),
        ("git add secrets.json --force", "git add --force am Ende"),
        ("git add -f .", "git add -f ."),
        # Unsafe Output-Redirects (außerhalb .claude/tmp/, /dev/null etc.)
        ("echo '' > CLAUDE.md", "echo > CLAUDE.md"),
        ("cat /dev/null > Server/Program.cs", "cat > .cs-Datei"),
        ("grep foo file > output.cs", "grep > .cs"),
        ("sort input.txt > sorted.cs", "sort > .cs"),
        # Frontend Tests: immer via Python-Script, nie direkt
        ("npm run test", "npm run test direkt"),
        ("npm run test -- run", "npm run test -- run direkt"),
        ("npm run test:e2e", "npm run test:e2e direkt"),
        ("npx vitest run", "npx vitest run"),
        ("npx playwright test e2e/ingredients.spec.ts", "npx playwright test"),
        ("npx stryker run", "npx stryker run"),
        # Lint/Mutation: immer via Wrapper
        ("npm run lint", "npm run lint direkt"),
        ("npm run lint:duplicates", "npm run lint:duplicates direkt"),
        ("npx eslint .", "npx eslint direkt"),
        ("npx jscpd src/", "npx jscpd direkt"),
        # --prefix darf die Wrapper-Pflicht NICHT umgehen: die Muster verlangen sonst npm und run
        # direkt nebeneinander, und --prefix dazwischen hätte sie alle blind gemacht.
        ("npm --prefix Client run test", "npm --prefix run test (Wrapper-Pflicht)"),
        ("npm --prefix Client run test:e2e", "npm --prefix run test:e2e (Wrapper-Pflicht)"),
        ("npm --prefix Client run lint", "npm --prefix run lint (Wrapper-Pflicht)"),
        ("npm --prefix Client run lint:duplicates", "npm --prefix run lint:duplicates (Wrapper-Pflicht)"),
    ]

    for command, desc in deny_cases:
        if not assert_decision(command, "deny", f"{desc}: {command}"):
            failures += 1

    # Der Hinweis muss den richtigen Wrapper nennen, nicht nur ablehnen: `lint\b` traf auch
    # `lint:duplicates` und schickte zu eslint-run statt jscpd-run.
    for command, wrapper in [
        ("npm run lint", "eslint-run"),
        ("npm run lint:duplicates", "jscpd-run"),
        ("npm --prefix Client run lint:duplicates", "jscpd-run"),
    ]:
        _decision, reason, _log = hook.check_command(command)
        if wrapper in reason:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [hint        ] {command} → {wrapper}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [hint        ] {command} → erwartet {wrapper}")
            failures += 1

    return failures


def test_allow_patterns() -> int:
    print(f"\n{Colors.BOLD}=== Allow-Patterns ==={Colors.RESET}")
    failures = 0

    allow_cases = [
        # dotnet build (nativ)
        ("dotnet build", "dotnet build"),
        ("dotnet build --no-restore", "dotnet build --no-restore"),
        ("dotnet build | grep -E 'error|warning CS'", "dotnet build | grep (Compound)"),
        # dotnet run (nativ)
        ("dotnet run --project Server", "dotnet run --project Server"),
        ("dotnet run --project Server &", "dotnet run im Hintergrund"),
        # dotnet ef (sichere Subcommands)
        ("dotnet ef migrations add InitialCreate", "dotnet ef migrations add"),
        ("dotnet ef migrations remove", "dotnet ef migrations remove"),
        ("dotnet ef migrations list", "dotnet ef migrations list"),
        ("dotnet ef database update", "dotnet ef database update"),
        # dotnet tool (lokales Manifest)
        ("dotnet tool restore", "dotnet tool restore"),
        ("dotnet tool list", "dotnet tool list"),
        # Update-Abfragen der Abhängigkeits-Durchsicht (lesend; dev-workflow.md)
        ("dotnet list mahl.slnx package --outdated", "dotnet list package --outdated"),
        ("dotnet list package --outdated", "dotnet list package --outdated ohne Projekt"),
        ("dotnet list mahl.slnx package --vulnerable --include-transitive",
         "dotnet list package --vulnerable"),
        ("dotnet tool search dotnet-stryker --take 3", "dotnet tool search"),
        (".venv/bin/pip list --outdated", "pip list --outdated (Python-Werkzeuge)"),
        ("dotnet --version", "Toolchain-Version: dotnet"),
        ("node --version", "Toolchain-Version: node"),
        ("npm --version", "Toolchain-Version: npm"),
        ("python3 --version", "Toolchain-Version: python3"),
        ("docker --version", "Toolchain-Version: docker"),
        ("claude plugin validate .claude/mods/tracker-diff", "Mod prüfen"),
        ("claude plugin test .claude/mods/tracker-diff", "Mod-Tests"),
        # npm run / audit / outdated / update / ci (nativ)
        ("npm run build", "npm run build"),
        ("npm run dev", "npm run dev"),
        ("npm run test:coverage", "npm run test:coverage (kein Wrapper)"),
        # --prefix erspart das cd nach Client/, das danach jeden Wrapper-Aufruf scheitern ließ.
        ("npm --prefix Client run typecheck", "npm --prefix run typecheck"),
        ("npm --prefix Client run build", "npm --prefix run build"),
        ("npm --prefix Client ci", "npm --prefix ci"),
        ("npm audit", "npm audit"),
        ("npm outdated", "npm outdated"),
        ("npm update", "npm update"),
        ("npm ci", "npm ci (reproduzierbarer Lock-Install)"),
        # kill per PID (gezielt)
        ("kill 1234", "kill PID"),
        ("kill -9 99999", "kill -9 PID"),
        # python3 -m pytest auf tests/
        ("python3 -m pytest tests/ -p no:cacheprovider -s -q", "pytest tests/"),
        ("python3 -m pytest tests/test_hook_io.py -q", "pytest einzelne Testdatei"),
        # Code Mode setzt einen als Wert übergebenen Pfad in einfache Anführungszeichen.
        ("python3 -m pytest 'tests/test_hook_io.py' -q", "pytest, Pfad in Hochkommas"),
        # Eigenständige Runner in tests/ – test-bash-permission.py bringt sein eigenes
        # main() mit und wird von der Fehlermeldung genau so zum Nachfahren angeboten.
        ("python3 tests/test-bash-permission.py", "eigenständiger Test-Runner"),
        ("python3 'tests/test-bash-permission.py'", "Test-Runner, Pfad in Hochkommas"),
        # Projekt-Scripts
        ("python3 -m prozesscode.dotnet-test --filter TestName", "dotnet-test.py"),
        ("python3 -m prozesscode.dotnet-stryker --mutate Domain/Foo.cs --verbose", "dotnet-stryker.py"),
        # Docker v2-Plugin (nativ in WSL); v1 docker-compose → deny (s. test_deny)
        ("docker compose up -d", "docker compose up"),
        ("docker compose down", "docker compose down"),
        # Lese-Befehle
        ("ls", "ls solo"),
        ("ls -la", "ls -la"),
        ("ls -la /home/user/.claude/", "ls mit Pfad"),
        ("cat README.md", "cat"),
        ("tail -20 some.log", "tail"),
        ("head -5 file.txt", "head"),
        ("wc -l file.txt", "wc"),
        ("grep -r 'pattern' src/", "grep"),
        ("find . -name '*.cs'", "find ohne destruktive Flags"),
        ("echo hello", "echo"),
        ("pwd", "pwd"),
        ("date", "date"),
        ("which dotnet", "which"),
        ("diff file1 file2", "diff"),
        ("jq '.' .claude/settings.json", "jq read"),
        ("jq '.permissions' .claude/settings.json", "jq mit Filter"),
        # Datei-/Verzeichnis-Verwaltung
        ("mkdir -p Server/Domain", "mkdir -p"),
        ("mkdir .claude/tmp", "mkdir"),
        ("touch Server/Domain/NewType.cs", "touch"),
        ("chmod +x prozesscode/hooks/new-hook.sh", "chmod +x"),
        ("chmod +x script.sh", "chmod +x solo"),
        # rm: einzelne Dateien (ohne -r/-R)
        ("rm Client/src/services/ingredientsApi.test.ts", "rm einzelne Datei"),
        ("rm -f some-file.ts", "rm -f (kein -r)"),
        ("rm file1.ts file2.ts", "rm mehrere Dateien"),
        # git rm: Spiegel der rm-Regel (OBS-S154-2) – versionierte Dateien, nie rekursiv
        ("git rm Client/src/hooks/useX.ts", "git rm einzelne Datei"),
        ("git rm -q -f a.ts b.ts", "git rm -q -f mehrere Dateien"),
        ("git rm --cached a.ts", "git rm --cached"),
        ("git -C /home/kieritz/repos/mahl rm a.ts", "git -C <pfad> rm"),
        # mv: Dateien verschieben/umbenennen (kaizen-Archivierung)
        ("mv docs/kaizen/lessons_learned.md docs/kaizen/archive/session_056_to_063.md", "mv kaizen archivieren"),
        ("mv some-file.ts other-file.ts", "mv umbenennen"),
        # cp: Dateien kopieren (ohne -r/-R)
        ("cp .claude/skills/kaizen/references/lessons_learned_template.md docs/kaizen/lessons_learned.md", "cp template"),
        ("cp some-file.ts backup-file.ts", "cp einfach"),
        ("cp -p source.txt dest.txt", "cp -p (preserve, kein -r)"),
        # Python: nur .claude/
        ("python3 -m prozesscode.stryker-summary", "python3 prozesscode/"),
        ("python3 -m prozesscode.retro_ausloeser", "retro_ausloeser.py"),
        ("python3 -m prozesscode.retro_ausloeser --file docs/kaizen/lessons_learned.md", "retro_ausloeser.py mit --file"),
        # Globales recall-session-Script (read-only, außerhalb des Repos → absoluter Pfad erlaubt)
        ("python3 /home/kieritz/.claude/skills/recall-session/scripts/recall.py sessions --limit 5",
         "recall.py (absoluter Pfad)"),
        ('python3 ~/.claude/skills/recall-session/scripts/recall.py search "review"',
         "recall.py (~-Pfad)"),
        ("python3 /home/kieritz/.claude/skills/recall-session/scripts/recall.py extract --session last | head -50",
         "recall.py | head (Compound, read-only)"),
        # Redirects auf erlaubte Ziele
        (f"echo 'output' > {SCRATCH}/debug.txt", "echo > Scratchpad"),
        (f"grep errors log > {SCRATCH}/errors.txt", "grep > Scratchpad"),
        ("cat file > /dev/null", "cat > /dev/null"),
        # git read-only
        ("git status", "git status"),
        ("git log --oneline -5", "git log"),
        ("git diff HEAD", "git diff"),
        ("git branch -a", "git branch"),
        ("git show HEAD", "git show"),
        # `git config --get` liest einen einzelnen Wert; die schreibende Form
        # (`git config <key> <value>`) bleibt deny – Gegenprobe in test_deny.
        ("git config --get user.email", "git config --get (liest)"),
        ("git stash list", "git stash list"),
        ("git remote -v", "git remote"),
        ("git rev-parse HEAD", "git rev-parse"),
        ("git ls-files", "git ls-files"),
        # git safe write
        ("git add src/Foo.cs", "git add (ohne -f)"),
        ("git add .", "git add ."),
        ("git add -A", "git add -A"),
        ("git add -p", "git add -p (interaktiv)"),
        ("git stash push -m 'save'", "git stash push"),
        ("git stash pop", "git stash pop"),
        # git hash-object (Blob-SHA für Test-Freigabe-Anker; keine gefährlichen Flags)
        ("git hash-object -w Server.Tests/Foo.cs", "git hash-object -w <datei>"),
        ("git hash-object -w Server.Tests/Foo.cs Client/e2e/bar.spec.ts", "git hash-object -w <mehrere dateien>"),
        ("git hash-object file.txt", "git hash-object ohne -w"),
        ("git -C Client hash-object -w e2e/bar.spec.ts", "git -C hash-object"),
        # Frontend-Wrapper-Scripts
        ("python3 -m prozesscode.vitest-run", "vitest-run.py"),
        ("python3 -m prozesscode.vitest-run --filter IngredientsPage", "vitest-run.py --filter"),
        ("python3 -m prozesscode.vitest-run --verbose", "vitest-run.py --verbose"),
        ("python3 -m prozesscode.playwright-test", "playwright-test.py"),
        ("python3 -m prozesscode.playwright-test --filter ingredients", "playwright-test.py --filter"),
        ("python3 -m prozesscode.stryker-frontend", "stryker-frontend.py"),
        ("python3 -m prozesscode.stryker-frontend --mutate src/pages/IngredientsPage.tsx", "stryker-frontend.py --mutate"),
        ("python3 -m prozesscode.stryker-frontend --verbose", "stryker-frontend.py --verbose"),
        # Compound aus erlaubten Segmenten
        ("ls -la && echo done", "Compound: ls && echo"),
        ("grep foo file | wc -l", "Compound: grep | wc"),
        ("find . -name '*.cs' | grep Endpoint", "Compound: find | grep"),
        ("cat file.txt | tail -20", "Compound: cat | tail"),
        ("git status && git diff", "Compound: git status && git diff"),
        ("ls -la | grep .cs | wc -l", "Compound: ls | grep | wc (3 Segmente)"),
        # cd-Navigation (harmlos – gefährliche Kombis bleiben via WRONG_APPROACH/DESTRUCTIVE gedeckt)
        ("cd Client", "cd solo"),
        ("cd prozesscode/hooks && ls -la", "cd && ls"),
        ("cd Client && git status", "cd && git status"),
        ("cd docs/kaizen/archive && wc -l *.md", "cd && wc"),
        # sed read-only (kein -i) → erlaubt
        ("sed -n '1,40p' docs/process/e2e-testing.md", "sed -n Zeilenbereich"),
        ("cat foo | sed 's/x/y/'", "sed im Pipe (read-only, kein -i)"),
        # Die Formen, die Sessions brauchen – Bereich drucken oder löschen, ersetzen, mehrere Kommandos.
        ("sed -n 8,34p \"$f\"", "sed Zeilenbereich einer Datei aus einer Schleifenvariable"),
        ("python3 -m prozesscode.doc get KPI-kommunikation | sed 1,3d", "sed Kopfzeilen löschen ohne Hochkommas"),
        ("sed -n 105,120p Client/src/App.tsx", "sed Zeilenbereich ohne Hochkommas"),
        ("sed -n '10,$p' AGENTS.md", "sed Zeilenbereich bis Dateiende"),
        ("sed -n '/^## /,/^---/p' AGENTS.md", "sed Bereich über Muster"),
        ("git log --oneline | sed -n '1p;3p'", "sed mehrere Kommandos"),
        ("git diff | sed -E 's/[0-9]+/N/g'", "sed -E mit Ersetzung und Flag"),
        ("sed -n '/Rezept/!p' AGENTS.md", "sed mit negierter Adresse"),
        ("sed -n '/a\\/b/p' AGENTS.md", "sed mit maskiertem Schrägstrich im Muster"),
        # find | xargs <safe-readonly> → erlaubt
        ("find . -name '*.feature' | xargs grep -l Zutat", "find | xargs grep"),
        ("find . -name '*.md' | xargs wc -l", "find | xargs wc"),
        ("find . -type f | xargs -I {} grep foo {}", "find | xargs -I grep"),
        # git -C <pfad> read-only → erlaubt
        ("git -C Client log --oneline -3", "git -C log"),
        ("git -C Client diff --stat HEAD", "git -C diff"),
    ]

    for command, desc in allow_cases:
        if not assert_decision(command, "allow", f"{desc}: {command}"):
            failures += 1

    return failures


def test_deny() -> int:
    print(f"\n{Colors.BOLD}=== Deny (kein Match / destruktiv) ==={Colors.RESET}")
    failures = 0

    deny_cases = [
        # Word-Boundary korrekt
        ("lsof", "lsof (NICHT ls)"),
        ("lsblk", "lsblk (NICHT ls)"),
        ("catalog something", "catalog (NICHT cat)"),
        # python3 außerhalb .claude/ (relativ → deny)
        ("python3 ./one_off_analysis.py", "python3 relative path (nicht .claude/)"),
        ("python3 -c 'print(1)'", "python3 -c"),
        ("python3 -c 'import os; os.system(\"rm -rf /\")'", "python3 -c mit rm -rf (Obfuskation → deny)"),
        # recall.py-Ausnahme greift NUR exakt diesen Pfad – andere absolute python3-Pfade bleiben deny
        ("python3 /home/kieritz/.claude/skills/other/scripts/recall.py", "absoluter python3-Pfad ≠ recall-session → deny"),
        ("python3 /home/kieritz/evil.py", "fremder absoluter python3-Pfad → deny"),
        # recall.py read-only, aber destruktives Segment im Compound bleibt deny (Per-Segment-Check)
        ("python3 /home/kieritz/.claude/skills/recall-session/scripts/recall.py search x | rm -rf foo",
         "recall.py | rm -rf (destruktives Segment → deny)"),
        # dotnet ef database drop → deny
        ("dotnet ef database drop", "dotnet ef database drop"),
        # dotnet: andere Subcommands nicht erlaubt
        ("dotnet publish", "dotnet publish"),
        ("dotnet format", "dotnet format"),
        # Schreibende Nachbarn der Update-Abfragen: ändern Abhängigkeiten → deny
        ("dotnet tool install dotnet-stryker", "dotnet tool install"),
        ("dotnet tool update dotnet-stryker", "dotnet tool update"),
        ("dotnet add Server package Foo", "dotnet add package"),
        ("dotnet list package", "dotnet list package ohne --outdated/--vulnerable"),
        ("dotnet list mahl.slnx package", "dotnet list <projekt> package ohne Flag"),
        ("dotnet tool search", "dotnet tool search ohne <id>"),
        (".venv/bin/pip install -r requirements-dev.txt", "pip install"),
        (".venv/bin/pip list", "pip list ohne --outdated"),
        ("node --version; node -e 1", "--version erlaubt kein Anhängsel: node -e läuft Code"),
        ("node -e 1 --version", "--version nur als einziges Argument"),
        ("python3 --version -c 1", "--version nur als einziges Argument"),
        ("claude plugin install tracker-diff@x", "plugin install ändert die Einrichtung"),
        ("claude -p hallo", "claude -p startet eine Session"),
        ("claude plugin validate", "validate ohne Ordner"),
        # docker-compose (v1) nicht verfügbar in dieser WSL-Distro → deny mit Smart-Hint auf docker compose
        ("docker-compose up -d", "docker-compose v1 → deny (nutze docker compose)"),
        ("docker-compose down", "docker-compose down v1 → deny"),
        # cp -r: rekursives Kopieren → deny
        ("cp -r docs/ backup/", "cp -r (rekursiv)"),
        ("cp -R src/ dest/", "cp -R (rekursiv, Großbuchstabe)"),
        ("cp -rp src/ dest/", "cp -rp (rekursiv + preserve)"),
        ("cp -p -r src/ dest/", "cp -p -r (Flag an zweiter Stelle)"),
        ("cp src/ dest/ --recursive", "cp --recursive am Ende"),
        # chmod: nur +x erlaubt
        ("chmod 755 file", "chmod 755 (nicht +x)"),
        ("chmod -R 777 .", "chmod -R"),
        ("chmod a-x file", "chmod a-x"),
        # git: nicht auto-allowed
        ("git push origin main", "git push (nicht force)"),
        ("git commit -m 'test'", "git commit"),
        ("git merge feature-branch", "git merge"),
        ("git rebase main", "git rebase"),
        ("git checkout feature-branch", "git checkout Branch"),
        # GEGENPROBE zu `git config --get`: ohne --get schreibt der Befehl die Konfiguration
        ("git config user.email foo@example.com", "git config schreibend (kein --get)"),
        ("git config --global core.editor vim", "git config --global schreibend"),
        # Unbekannte Befehle
        ("curl https://example.com", "curl"),
        ("wget https://example.com", "wget"),
        ("npm install", "npm install (Dependency-Prozess)"),
        ("npm install left-pad", "npm install <pkg>"),
        ("apt-get install foo", "apt-get"),
        ("whoami", "whoami"),
        # Compound mit unbekanntem Segment
        ("ls -la && curl https://example.com", "Compound: ls && curl"),
        ("grep foo file | apt-get install foo", "Compound: grep | apt-get"),
        # Destruktive Befehle ohne --allow-once → deny (freigabefähig per Marker)
        ("rm -rf /tmp/build", "rm -rf"),
        ("rm -r some-directory", "rm -r"),
        ("rm -fR dir", "rm -fR"),
        # Rekursiv an späterer Stelle: Das Allow-Muster prüfte nur das erste Flag (S169 live:
        # `rm -f -r <ordner>` lief ohne Freigabe).
        ("rm -f -r dir", "rm -f -r (Flag an zweiter Stelle)"),
        ("rm -v -R dir", "rm -v -R"),
        ("rm dir -r", "rm <pfad> -r (Flag nach dem Operanden)"),
        ("rm --recursive dir", "rm --recursive"),
        ("git rm -r dir", "git rm -r"),
        ("git rm -q -r dir", "git rm -q -r"),
        ("git rm --recursive dir", "git rm --recursive"),
        # Ein Pfadmuster löscht in git rekursiv, auch ohne -r.
        ("git rm '*.md'", "git rm mit gequotetem Pfadmuster"),
        ("git rm docs/*.md", "git rm mit Pfadmuster"),
        ("git rm 'a?.md'", "git rm mit ? im Pfadmuster"),
        ("git rm 'a[bc].md'", "git rm mit [ im Pfadmuster"),
        ("for f in a b; do git rm $f; done", "git rm im Schleifenrumpf (Dateiverwaltung)"),
        ("find . -delete", "find -delete"),
        ("find . -name '*.cs' -delete", "find -name -delete"),
        ("find . -exec rm -rf {} +", "find -exec rm"),
        ("find . -execdir rm {} ;", "find -execdir rm"),
        ("find . -exec sh -c 'rm -rf {}' \\;", "find -exec sh -c rm"),
        ("find . -execdir sh -c 'echo hi' \\;", "find -execdir sh (auch ohne rm destruktiv)"),
        ("find . -exec bash -c 'rm -rf {}' \\;", "find -exec bash"),
        ("find . -exec dash -c 'rm {}' \\;", "find -exec dash"),
        ("git push --force origin main", "git push --force"),
        ("git reset --hard HEAD~1", "git reset --hard"),
        ("git clean -fd", "git clean -fd"),
        ("git clean -xfd", "git clean -xfd"),
        ("git checkout .", "git checkout ."),
        ("git restore .", "git restore ."),
        # Prozess-Kill nach Name ist destruktiv (in DESTRUCTIVE_PATTERNS)
        ("pkill -f dotnet", "pkill ohne Marker"),
        ("killall node", "killall ohne Marker"),
        # cd erlaubt – aber gefährliche Folge-Segmente bleiben deny
        ("cd Client && rm -rf dist", "cd && rm -rf → deny (DESTRUCTIVE-Segment)"),
        ("cd Client && npx vitest run", "cd && npx → deny (WRONG_APPROACH)"),
        ("cd Server && dotnet publish", "cd && dotnet publish → deny (unbekanntes Segment)"),
        # sed mit -i bleibt deny – Edit-Tool verwenden (auch s/\r// – kein NTFS-Sonderfall mehr auf ext4)
        ("sed -i 's/foo/bar/' file.txt", "sed -i Edit → deny"),
        ("sed -i 's/\\r//' some-file.sh", "sed -i s/\\r// → deny (ext4: kein CRLF)"),
        ("cat x | sed -i 's/a/b/' y.txt", "sed -i im Pipe → deny"),
        # Die Formen, in denen Agenten sed -i tatsächlich schreiben (Session-Logs, S151).
        ("sed -i.bak '/x/d' AGENTS.md", "sed -i mit Sicherungs-Suffix"),
        ("sed -i -E 's/a+/b/' AGENTS.md", "sed -i mit weiterer Option"),
        ("sed -E -i 's/a+/b/' AGENTS.md", "sed -i hinter einer anderen Option"),
        ("sed --in-place=.bak 's/a/b/' AGENTS.md", "sed --in-place mit Suffix"),
        # xargs mit nicht-read-only Child bleibt deny
        ("find . -name '*.tmp' | xargs rm", "find | xargs rm → deny"),
        ("find . | xargs -I {} mv {} /tmp", "find | xargs mv → deny"),
        ("echo x | xargs bash -c 'rm -rf /'", "xargs bash → deny"),
    ]

    for command, desc in deny_cases:
        if not assert_decision(command, "deny", f"{desc}: {command}"):
            failures += 1

    return failures


def test_one_time_marker() -> int:
    print(f"\n{Colors.BOLD}=== One-Time-Marker (# --allow-once) ==={Colors.RESET}")
    failures = 0

    ask_cases = [
        # Unbekannte / seltene Befehle
        ('pkill -f dotnet # --allow-once', "pkill mit Marker"),
        ('some-unknown-command --args # --allow-once', "unbekannter Befehl mit Marker"),
        ('npm install # --allow-once', "npm install mit Marker"),
        ('curl https://example.com/dotnet-install.sh # --allow-once', "curl mit Marker"),
        # Destruktive Befehle: Marker macht sie freigabefähig
        ('rm -rf Client/dist/ # --allow-once', "rm -rf mit Marker → ask"),
        ('rm -r some-directory # --allow-once', "rm -r mit Marker → ask"),
        ('rm -f -r some-directory # --allow-once', "rm -f -r mit Marker → ask (destruktiv, nicht unbekannt)"),
        ('rm -rf Client/dist/ # --allow-once', "rm -rf mit Marker → ask (ein Muster deckt Flag vorn und hinten)"),
        ('git rm -r some-directory # --allow-once', "git rm -r mit Marker → ask"),
        ('git push --force origin main # --allow-once', "git push --force mit Marker → ask"),
        ('git reset --hard HEAD~1 # --allow-once', "git reset --hard mit Marker → ask"),
        ('git clean -fd # --allow-once', "git clean -fd mit Marker → ask"),
        ('find . -delete # --allow-once', "find -delete mit Marker → ask"),
        ("find . -exec sh -c 'rm -rf {}' \\; # --allow-once", "find -exec sh mit Marker → ask"),
        # WRONG_APPROACH: Marker übersteuert jetzt auch diese
        ('dotnet test # --allow-once', "dotnet test + Marker → ask"),
        ('git add -f .env # --allow-once', "git add -f + Marker → ask"),
        ('python3 /tmp/script.py # --allow-once', "python3 absoluter Pfad + Marker → ask"),
    ]
    for command, desc in ask_cases:
        if not assert_decision(command, "ask", f"{desc}: {command}"):
            failures += 1

    # (a) Marker UNNÖTIG: nackter Befehl ist ohnehin erlaubt → allow (kein sinnloser Prompt).
    allow_cases = [
        ('git status # --allow-once', "git status (allow-listed) + Marker → allow"),
        ('python3 -m prozesscode.x # --allow-once', "erlaubtes Script + Marker → allow"),
    ]
    for command, desc in allow_cases:
        if not assert_decision(command, "allow", f"{desc}: {command}"):
            failures += 1

    # (a) der allow-Fall trägt den 'unnötig'-Hinweis + eigenen log_type (für den Agent-Nudge).
    _, r_unneeded, lt_unneeded = check_command('git status # --allow-once')
    if "nicht nötig" not in r_unneeded or lt_unneeded != "ONE_TIME_UNNEEDED":
        print(f"  FAIL: --allow-once-unnötig-Hinweis fehlt (reason={r_unneeded!r}, log_type={lt_unneeded!r})")
        failures += 1

    # (b) legitimer Override (nackter Befehl deny): ask trägt den Deny-Grund/die Gefahr als Reason
    #     (sonst bekäme der User-Freigabe-Prompt keinen Kontext).
    _, r_danger, _ = check_command('rm -rf Client/dist/ # --allow-once')
    if not r_danger:
        print("  FAIL: ask-Reason (Gefahr) ist leer – User-Prompt ohne Kontext")
        failures += 1

    return failures


def test_write_access_scripts() -> int:
    """Zugriffs-Scripte, die Text in versionierte Dokumente schreiben, laufen durch die Vorprüfung.

    Seit S169 ohne Rückfrage, wenn Werkzeug und Doku-Prüfungen nichts finden – die Entscheidung
    selbst hängt am Stand der echten Tracker und ist in tests/test_bash_permission_hookausgabe.py
    mit Attrappe getestet. Hier: dass der Befehl überhaupt als Tracker-Schreiben erkannt wird.
    """
    print(f"\n{Colors.BOLD}=== Schreibende Zugriffs-Scripte (Vorprüfung) ==={Colors.RESET}")
    failures = 0

    write_cases = [
        ('python3 -m prozesscode.obs add --titel "X" --beobachtung "Y"', "obs.py add"),
        ('python3 -m prozesscode.obs set OBS-S114-1 --status "UMGESETZT (S114)"', "obs.py set"),
        ('python3 -m prozesscode.lessons add --titel "X" --regel "Y"', "lessons.py add"),
        # `--help` IM Eintragstext ist kein Hilfeaufruf – die Ausnahme darf nicht am
        # Vorkommen der Zeichenfolge hängen, sondern nur an einem echten Argument.
        ('python3 -m prozesscode.obs add --titel "Warum --help nervt" --beobachtung "Y"',
         "--help im Text bleibt Tracker-Schreiben"),
    ]
    for command, description in write_cases:
        log_type = check_command(command)[2]
        if log_type.startswith("WRITE_ACCESS"):
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [write       ] {description}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [write       ] {description}: {log_type}")
            failures += 1

    # In einer Verkettung deny: Die Vorprüfung rechnet nur einen allein stehenden Befehl durch.
    if not assert_decision('git status && python3 -m prozesscode.obs add --titel "X"', "deny",
                           "obs.py add in Compound → deny (einzeln aufrufen)"):
        failures += 1

    allow_cases = [
        ('python3 -m prozesscode.obs get OBS-S112-7', "obs.py get bleibt allow (read-only)"),
        ('python3 -m prozesscode.lessons get LL-S113-1',
         "lessons.py get bleibt allow (read-only)"),
        # Rein mechanisches Verschieben ohne neuen Text – bewusst weiter ohne Freigabe.
        ('python3 -m prozesscode.obs-archive', "obs-archive.py bleibt allow"),
        ('python3 -m prozesscode.obs-drain', "obs-drain.py bleibt allow"),
        # Kein Fehlalarm auf gleichnamige, aber andere Scripte.
        ('python3 -m prozesscode.next_run --open', "next_run als Paketmodul bleibt allow"),
        # `--help` schreibt nichts, es druckt die Doku (S124, User-Meldung). Eine Freigabe
        # dafür ist reine Reibung – und wer für Doku klicken muss, liest die Doku seltener.
        ('python3 -m prozesscode.obs add --help', "obs.py add --help bleibt allow"),
        ('python3 -m prozesscode.td set -h', "td.py set -h bleibt allow"),
        ('python3 -m prozesscode.lessons add --help', "lessons.py add --help bleibt allow"),
    ]
    for command, description in allow_cases:
        if not assert_decision(command, "allow", description):
            failures += 1

    return failures


def test_auditoren_nur_lesend() -> int:
    """Auditoren prüfen am Arbeitsbaum, ändern ihn aber nicht.

    Reviewt wird vor dem Commit: Ein `rm`, `git stash push` oder `ruff-run --fix` eines
    Auditors träfe genau die Arbeit, die git noch nicht sichert. Rückfragen gibt es für sie
    keine – eine Freigabe für einen Subagenten, der nur Findings liefern soll, wäre schon der
    Fehler.
    """
    print(f"\n{Colors.BOLD}=== Auditoren: nur lesend ==={Colors.RESET}")
    failures = 0

    allow_cases = [
        ("git diff HEAD -- prozesscode/doc.py", "git diff"),
        ("git show HEAD:docs/kaizen/principles.md", "git show"),
        ("git log --oneline -5", "git log"),
        ("git config --get user.name", "git config --get"),
        ("grep -rn check_command prozesscode/", "grep"),
        ("git diff | grep '^+'", "Compound aus Lesebefehlen"),
        ("python3 -m pytest tests/test_session_agenda.py", "pytest"),
        ("python3 -m pytest 'tests/test_session_agenda.py'", "pytest, Pfad in Hochkommas"),
        ("python3 tests/test-bash-permission.py", "Test-Runner"),
        ("python3 'tests/test-bash-permission.py'", "Test-Runner, Pfad in Hochkommas"),
        ("python3 -m prozesscode.doc get KPI-kommunikation", "doc get"),
        ("python3 -m prozesscode.obs get OBS-S125-4", "obs get"),
        ("python3 -m prozesscode.td list", "td list"),
        ("python3 -m prozesscode.decisions get ADR-S084-3", "decisions get"),
        ("python3 -m prozesscode.ruff-run", "ruff-run ohne --fix"),
        ("python3 -m prozesscode.vitest-run --filter Liste", "vitest-run"),
        # S151: E2E am Stand prüfen; parallele Läufe fängt der Lauf-Lock des Wrappers ab.
        ("python3 -m prozesscode.playwright-test --filter Rezeptformular", "playwright-test"),
        # S152: Backend-Laufzeitfragen am Stand belegen; der Lauf-Lock reiht parallele Läufe ein.
        ("python3 -m prozesscode.dotnet-test", "dotnet-test"),
        ("python3 -m prozesscode.cm get CM-S102-3", "cm get (Maßnahmen, nur lesend)"),
        ("timeout 500 python3 -m prozesscode.dotnet-test --filter Spa", "dotnet-test hinter timeout"),
        # S143: die Szenarien eines Laufs lesen – drei Auditoren scheiterten daran.
        ("python3 -m prozesscode.check-atdd-gate @US-602 run-6", "check-atdd-gate"),
        ("python3 -m prozesscode.next_run --open --story US-602", "next_run --open"),
        # Die Zusage im Deny-Footer: Umleitung ins Scratchpad geht, ausgeschrieben.
        (f"git diff > {SCRATCH}/r.diff", "Umleitung ins Scratchpad"),
        ("sed -n '10,20p' AGENTS.md", "sed-Zeilenbereich"),
        # S151: unquotiert geblockt, der Auditor schrieb die Blockade einem anderen Glied der Kette zu.
        ("sed -n 10,20p AGENTS.md", "sed-Zeilenbereich ohne Hochkommas"),
        ("sed -n 10p AGENTS.md docs/AGENT_MEMORY.md", "sed-Einzelzeile ohne Hochkommas, zwei Dateien"),
        ("sed -n '10,$p' AGENTS.md", "sed-Zeilenbereich bis Dateiende in Hochkommas"),
        ("sed -n 10,20p \"$f\"", "sed-Zeilenbereich einer Datei aus einer Variable"),
        ("od -c AGENTS.md | paste -sd ' ' | comm -12 - b.txt", "od, paste, comm"),
        ("git grep -n check_command", "git grep"),
        ("ps aux", "ps"),
        ("git diff | sort | uniq -c", "sort und uniq in der Pipeline"),
        ("find prozesscode -name '*.py'", "find ohne Schreib-Aktion"),
        ("git branch --show-current", "git branch lesend"),
        ("git tag --list 'v*'", "git tag lesend"),
        ("git remote -v", "git remote lesend"),
    ]
    for command, description in allow_cases:
        decision, reason, log_type = check_command(command, nur_lesend=True)
        if decision == "allow":
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [allow       ] {description}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [allow       ] {description}: "
                  f"{decision} ({log_type})")
            failures += 1

    # Jeder dieser Befehle ist ohne Weiche erlaubt oder eine Rückfrage – sonst prüfte der Fall
    # nicht die Weiche, sondern die allgemeine Allow-Liste.
    deny_cases = [
        ("touch notiz.md", "touch"),
        ("rm prozesscode/doc.py", "rm"),
        ("mv a.md b.md", "mv"),
        ("git add prozesscode/doc.py", "git add"),
        ("git stash push", "git stash push"),
        ("git status && touch x", "Schreiber in Compound"),
        ("python3 -m prozesscode.ruff-run --fix", "ruff-run --fix"),
        ("python3 -m prozesscode.obs-archive", "obs-archive (schreibt ohne Rückfrage)"),
        ("python3 -m prozesscode.mutmut-run --mutate prozesscode.doc", "mutmut-run"),
        ("python3 -m prozesscode.dotnet-stryker", "dotnet-stryker (Mutationslauf)"),
        ("npm --prefix Client run build", "npm run"),
        ("dotnet build", "dotnet build"),
        # Tracker-Schreiben für Auditoren: tests/test_bash_permission_hookausgabe.py – das Ergebnis
        # ohne Weiche hängt seit S169 am Stand der echten Tracker, hier nicht festzunageln.
        ("rm notiz.md # --allow-once", "--allow-once: deny statt ask"),
        # Lesewerkzeuge mit einer Option oder einem Skript, das schreibt – der Kern der Weiche,
        # weil Auditoren außer Bash keinen Schreibweg haben.
        ("sed -n 'w notiz.md' AGENTS.md", "sed mit w-Kommando"),
        ("sed 's/a/b/' AGENTS.md", "sed jenseits des Zeilenbereichs"),
        ("sort -o notiz.md AGENTS.md", "sort -o"),
        ("sort --output=notiz.md AGENTS.md", "sort --output"),
        ("uniq AGENTS.md notiz.md", "uniq mit Ausgabedatei"),
        ("awk '{print > \"notiz.md\"}' AGENTS.md", "awk (Redirect im Skript)"),
        ("find . -maxdepth 1 -fprint notiz.md", "find -fprint"),
        ("git diff --output=notiz.md", "git diff --output"),
        ("git branch neu", "git branch <neu>"),
        ("git tag v9", "git tag <neu>"),
        ("git remote add x y", "git remote add"),
        ("ls | xargs sort -o notiz.md", "xargs mit schreibendem Kind"),
    ]
    for command, description in deny_cases:
        ohne_weiche = check_command(command)[0]
        decision, reason, log_type = check_command(command, nur_lesend=True)
        if ohne_weiche in ("allow", "ask") and decision == "deny":
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [deny        ] {description}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [deny        ] {description}: "
                  f"ohne Weiche {ohne_weiche}, mit {decision} ({log_type})")
            failures += 1

    # Die Weiche erkennt Auditoren am Namen. Ein umbenannter oder neuer Auditor, der hier
    # fehlt, liefe lautlos mit vollen Rechten.
    agenten = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".claude", "agents")
    definiert = {name[:-3] for name in os.listdir(agenten) if name.endswith("-auditor.md")}
    if definiert == hook.AUDITOREN:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [agenten     ] AUDITOREN = .claude/agents/*-auditor.md")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [agenten     ] nur definiert: "
              f"{sorted(definiert - hook.AUDITOREN)}, nur im Hook: {sorted(hook.AUDITOREN - definiert)}")
        failures += 1

    return failures


def test_deny_overrides_allow() -> int:
    print(f"\n{Colors.BOLD}=== Prioritäten: WRONG_APPROACH / DESTRUCTIVE vs. ALLOW ==={Colors.RESET}")
    failures = 0

    cases = [
        # dotnet test MIT Pipe → deny (WRONG_APPROACH schlägt allow)
        ("dotnet test | tail -60", "deny", "dotnet test | tail → deny"),
        # git add -f schlägt git-add-Allow
        ("git add -f .env", "deny", "git add -f schlägt git-add-allow"),
        # Stryker immer deny → Script verwenden
        ("dotnet stryker", "deny", "Stryker direkt → deny"),
        # npm run lint / lint:duplicates → immer Wrapper-Script (WRONG_APPROACH)
        ("npm run lint", "deny", "npm run lint → deny (eslint-run.py verwenden)"),
        ("npm run lint:duplicates", "deny", "npm run lint:duplicates → deny (jscpd-run.py verwenden)"),
        # npm run test → Wrapper; npm run build → allow
        ("npm run test", "deny", "npm run test → deny (vitest-run.py)"),
        ("npm run build", "allow", "npm run build → allow (kein Wrapper nötig)"),
        # find ohne destruktive Flags → allow; destruktive find-Varianten → deny
        ("find . -name '*.cs'", "allow", "find ohne destruktive Flags → allow"),
        ("find . -delete", "deny", "find -delete → deny (freigabefähig)"),
        ("find . -exec sh -c 'rm -rf {}' \\;", "deny", "find -exec sh → deny"),
        # rm einzelne Datei → allow; rm -rf → deny (nicht allow)
        ("rm file.ts", "allow", "rm einzelne Datei → allow"),
        ("rm -rf /tmp", "deny", "rm -rf → deny (freigabefähig)"),
        # kill per PID → allow; pkill/killall by-name → deny
        ("kill 1234", "allow", "kill PID → allow"),
        ("pkill -f dotnet", "deny", "pkill → deny (freigabefähig)"),
        # git add ohne -f → allow (negativfilter explizit im Pattern)
        ("git add src/Foo.cs", "allow", "git add ohne -f → allow"),
    ]

    for command, expected, desc in cases:
        if not assert_decision(command, expected, f"{desc}: {command}"):
            failures += 1

    return failures


def test_edge_cases() -> int:
    print(f"\n{Colors.BOLD}=== Randfälle ==={Colors.RESET}")
    failures = 0

    cases = [
        ("", "deny", "Leerer Befehl"),
        ("  ", "deny", "Nur Whitespace"),
        ("git add .", "allow", "git add . (erlaubt)"),
        ("git add -A", "allow", "git add -A (erlaubt)"),
        ("sed -i 's/foo/bar/g' file.txt", "deny", "sed allgemein (nicht \\r-Spezialfall)"),
        # chmod +x ist erlaubt, andere Modes nicht
        ("chmod +x prozesscode/hooks/script.sh", "allow", "chmod +x erlaubt"),
        ("chmod 644 file", "deny", "chmod 644 nicht erlaubt"),
        # jq ist erlaubt
        ("jq '.' file.json", "allow", "jq erlaubt"),
        ("jq -r '.name' package.json", "allow", "jq -r erlaubt"),
        # mkdir erlaubt
        ("mkdir -p src/Components", "allow", "mkdir -p erlaubt"),
        # touch erlaubt
        ("touch new_file.cs", "allow", "touch erlaubt"),
    ]

    for command, expected, desc in cases:
        if not assert_decision(command, expected, f"{desc}: '{command}'"):
            failures += 1

    return failures


def test_path_normalization() -> int:
    print(f"\n{Colors.BOLD}=== Repo-Pfad-Normalisierung (OBS-1) ==={Colors.RESET}")
    failures = 0

    R = REPO_ROOT  # absoluter Repo-Root wie vom Hook aufgelöst

    # (command, expected_normalized, expected_changed, description)
    norm_cases = [
        # Präfix mit Pfad-Fortsetzung → relativ (Hauptfall: python3 absoluter Pfad)
        (f"python3 {R}/tests/test-bash-permission.py",
         "python3 tests/test-bash-permission.py", True, "python3 absoluter Repo-Pfad"),
        (f"cat {R}/.claude/tmp/out.txt",
         "cat .claude/tmp/out.txt", True, "cat absoluter Repo-Pfad"),
        (f"ls {R}/docs",
         "ls docs", True, "ls Unterverzeichnis"),
        # Bare-Root (kein Folge-Pfad) → '.' – außer als Ziel von `cd`: Das Arbeitsverzeichnis
        # bleibt zwischen Aufrufen bestehen, und nach einem `cd` hieße `cd .` „bleib hier".
        (f"cd {R} && git status",
         f"cd {R} && git status", False, "cd auf den Repo-Root bleibt absolut"),
        (f"git -C {R} diff --stat HEAD",
         "git -C . diff --stat HEAD", True, "git -C bare-root"),
        (f"cd {R}/",
         f"cd {R}/", False, "cd auf den Repo-Root mit Trailing-Slash bleibt absolut"),
        (f"cd {R}/docs",
         "cd docs", True, "cd mit Pfad-Fortsetzung → relativ"),
        # Mehrere Vorkommen (breit)
        (f"diff {R}/a.txt {R}/b.txt",
         "diff a.txt b.txt", True, "zwei Vorkommen"),
        # Kein Repo-Pfad → unverändert
        ("python3 /tmp/script.py", "python3 /tmp/script.py", False, "fremder absoluter Pfad unverändert"),
        ("ls docs", "ls docs", False, "bereits relativ"),
    ]
    for command, expected, expected_changed, desc in norm_cases:
        result, changed = normalize_repo_paths(command)
        ok = result == expected and changed == expected_changed
        if ok:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [normalize  ] {desc}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [normalize  ] {desc}: {command}")
            print(f"       Expected: {expected!r} (changed={expected_changed})")
            print(f"       Got:      {result!r} (changed={changed})")
            failures += 1

    # check_command normalisiert vor der Prüfung → absoluter Repo-Pfad zu .claude-Script wird allow
    flip_cases = [
        (f"cat {R}/docs/AGENT_MEMORY.md", "allow",
         "absoluter Repo-Pfad zu Projektdatei → allow (vorher deny)"),
        (f"python3 {R}/tests/test-bash-permission.py", "allow",
         "absoluter Repo-Pfad zu Test-Runner → allow"),
    ]
    for command, expected, desc in flip_cases:
        if not assert_decision(command, expected, desc):
            failures += 1

    # # --allow-once auf einem ohnehin erlaubten Befehl (absoluter Repo-Pfad → normalisiert allow):
    # Marker war unnötig → allow (kein sinnloser Prompt), nicht ask.
    if not assert_decision(f"python3 {R}/tests/x.py # --allow-once", "allow",
                           "# --allow-once unnötig (Befehl ohnehin erlaubt) → allow"):
        failures += 1

    # _build_allow_output: bei Änderung updatedInput + additionalContext, sonst nicht
    changed_cmd = f"python3 {R}/tests/test-bash-permission.py"
    out = build_allow_output(changed_cmd)
    if (out.get("updatedInput", {}).get("command") == "python3 tests/test-bash-permission.py"
            and out.get("permissionDecision") == "allow"
            and out.get("additionalContext")):
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [output     ] updatedInput + additionalContext bei Normalisierung")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [output     ] updatedInput fehlt/falsch: {out}")
        failures += 1

    out_plain = build_allow_output("ls docs")
    if "updatedInput" not in out_plain and "additionalContext" not in out_plain:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [output     ] kein updatedInput ohne Pfad-Änderung")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [output     ] unerwartetes updatedInput: {out_plain}")
        failures += 1

    # Heredoc-Text ist Daten: Ein Pfad darin ist Inhalt, kein Aufruf. Umgeschrieben verlor ein
    # JSON-Body für eine Hook-Probe seinen absoluten Pfad, und die Probe lief still ins Leere
    # (S140). Ein Befehl mit Heredoc wird deshalb gar nicht umgeschrieben – auch nicht auf der
    # Operatorzeile; dort ist der absolute Pfad vom Repo-Root aus ohnehin gleichwertig.
    heredoc_cmd = (f"python3 -m prozesscode.commit_msg {R}/x <<'EOF'\n"
                   f'{{"file_path": "{R}/Server.Tests/A.cs"}}\nEOF')
    out_heredoc = build_allow_output(heredoc_cmd)
    if "updatedInput" not in out_heredoc and "additionalContext" not in out_heredoc:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [output     ] Befehl mit Heredoc bleibt unverändert")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [output     ] Heredoc umgeschrieben: {out_heredoc}")
        failures += 1
    # Gegenprobe: Die Entscheidung prüft weiter den normalisierten Befehl.
    if not assert_decision(f"cat {R}/docs/AGENT_MEMORY.md <<'EOF'\n{R}/x\nEOF", "allow",
                           "absoluter Pfad + Heredoc → weiterhin allow"):
        failures += 1

    return failures


def test_cd_npm_deny() -> int:
    """OBS-S091-2: `cd <dir> && npm …` blocken, weil der Wechsel die FOLGENDEN
    Wrapper-Aufrufe zerstört (deren Pfad ist repo-root-relativ). `--prefix` ist der Ersatz.
    """
    print(f"\n{Colors.BOLD}=== cd + npm → deny (OBS-S091-2) ==={Colors.RESET}")
    failures = 0

    R = REPO_ROOT
    cases = [
        # Der belegte S111-Fall: einziger cd-Grund, der keine Deny-Regel hatte.
        ("cd Client && npm run typecheck", "deny", "cd + npm run typecheck"),
        ("cd Client && npm run typecheck 2>&1 | tail -30", "deny", "dito mit Filter"),
        ("cd Client && npm ci", "deny", "cd + npm ci"),
        ("cd Server && npm outdated", "deny", "cd + npm outdated"),
        # Der Ersatzweg muss erlaubt bleiben – sonst gibt es keinen Weg mehr.
        ("npm --prefix Client run typecheck", "allow", "--prefix statt cd → allow"),
        ("npm --prefix Client audit", "allow", "--prefix audit → allow"),
        # cd auf den Repo-Root ist harmlos: das cwd bleibt dort, wo die Wrapper es erwarten.
        ("cd . && npm --prefix Client run typecheck", "allow", "cd . (Repo-Root) → allow"),
        (f"cd {R} && npm --prefix Client run typecheck", "allow", "cd bare-root → allow"),
        # So stellt Code Mode das Start-Verzeichnis voran (nach einem Wechsel im Skript, beim
        # Subagenten general-purpose auch ohne) – in Anführungszeichen.
        (f"cd '{R}' && npm --prefix Client run typecheck", "allow", "cd 'root' (Code Mode) → allow"),
        (f'cd "{R}/" && npm --prefix Client audit', "allow", 'cd "root/" → allow'),
        (f"cd '{R}/Client' && npm run typecheck", "deny", "cd 'Client' (Code Mode .cwd) → deny"),
        # Kein npm im Compound → unberührt.
        ("cd Client && git status", "allow", "cd + git bleibt erlaubt"),
    ]
    for command, expected, desc in cases:
        if not assert_decision(command, expected, desc):
            failures += 1

    return failures


def test_wrapper_filter_strip() -> int:
    """OBS-S085-3: Nachgelagerte Filter auf Wrapper-Ausgaben entfernen statt blocken.

    Gemessene Quote nach dem S109-Umbau: 95 % (110 Läufe). Ein Deny kostet jeden frisch
    startenden Subagenten eine Runde, ohne dass er über Sessions lernen kann – der Rewrite
    kostet keine.
    """
    print(f"\n{Colors.BOLD}=== Wrapper-Filter entfernen (OBS-S085-3) ==={Colors.RESET}")
    failures = 0

    # (command, expected_stripped, expected_changed, description)
    cases = [
        ("python3 -m prozesscode.vitest-run | tail -50",
         "python3 -m prozesscode.vitest-run", True, "tail nach Wrapper"),
        ("python3 -m prozesscode.qa-check --layer frontend 2>&1 | grep OK",
         "python3 -m prozesscode.qa-check --layer frontend 2>&1", True, "grep, 2>&1 bleibt"),
        ("python3 -m prozesscode.dotnet-test | head -3 | grep x",
         "python3 -m prozesscode.dotnet-test", True, "mehrere Filter hintereinander"),
        # Filter VOR dem Wrapper filtert dessen Ausgabe nicht – unberührt lassen.
        ("grep -r foo . | python3 -m prozesscode.qa-check --layer backend",
         "grep -r foo . | python3 -m prozesscode.qa-check --layer backend", False,
         "Filter vor dem Wrapper bleibt"),
        # Analyse-Scripte sind zum Zerschneiden gedacht (dieselbe Abgrenzung wie tool-usage.py).
        ("python3 -m prozesscode.read-breakdown | head -20",
         "python3 -m prozesscode.read-breakdown | head -20", False,
         "Analyse-Script bleibt filterbar"),
        # Kein Wrapper im Spiel → unberührt.
        ("git log --oneline | head -5", "git log --oneline | head -5", False, "fremder Befehl"),
        ("python3 -m prozesscode.vitest-run --verbose",
         "python3 -m prozesscode.vitest-run --verbose", False, "Wrapper ohne Filter"),

        # S130 (OBS-S129-2): Gestrippt wird der FILTER, nicht der Rest des Befehls. Der Strip
        # splittet an "|" und brach beim ersten Filter ab – ein `&& nächster` steht im selben
        # Teilstück hinter dem Filter und fiel damit weg. Ausgeführt wurde weniger als
        # angefordert, und die Rückmeldung nannte nur den entfernten Filter.
        ("python3 -m prozesscode.eslint-run | tail -5 && python3 -m prozesscode.anchors check",
         "python3 -m prozesscode.eslint-run && python3 -m prozesscode.anchors check", True,
         "&&-Befehl hinter dem Filter bleibt erhalten"),
        ("python3 -m prozesscode.vitest-run | grep OK; echo fertig",
         "python3 -m prozesscode.vitest-run; echo fertig", True,
         ";-Befehl hinter dem Filter bleibt erhalten"),
        ("python3 -m prozesscode.dotnet-test | head -3 || echo gescheitert",
         "python3 -m prozesscode.dotnet-test || echo gescheitert", True,
         "||-Befehl hinter dem Filter bleibt erhalten"),
        ("python3 -m prozesscode.dotnet-test | head -3 | grep x && echo da",
         "python3 -m prozesscode.dotnet-test && echo da", True,
         "mehrere Filter, dahinter eine Verkettung"),

        # Die Pipeline des Wrappers endet an Verkettung, Zeilenumbruch oder schließender Klammer.
        # Ein Filter dahinter gehört einem anderen Befehl und bleibt stehen. Ihn zu entfernen
        # veränderte einen fremden Befehl still und risse Klammer und Quote mit.
        ("out=$(python3 -m prozesscode.dotnet-test | tail -2)",
         "out=$(python3 -m prozesscode.dotnet-test)", True,
         "Filter in der Substitution: Klammer bleibt stehen"),
        ("python3 -m prozesscode.dotnet-test && git log --oneline | head -3",
         "python3 -m prozesscode.dotnet-test && git log --oneline | head -3", False,
         "Filter eines fremden Befehls hinter && bleibt"),
        ("python3 -m prozesscode.jscpd-run; python3 tests/test-bash-permission.py 2>&1 | tail -2",
         "python3 -m prozesscode.jscpd-run; python3 tests/test-bash-permission.py 2>&1 | tail -2", False,
         "Filter eines fremden Befehls hinter ; bleibt"),
        ("python3 -m prozesscode.dotnet-test\ngit log --oneline | head -2",
         "python3 -m prozesscode.dotnet-test\ngit log --oneline | head -2", False,
         "Filter eines fremden Befehls in der nächsten Zeile bleibt"),
        ("python3 -m prozesscode.eslint-run; python3 -m prozesscode.jscpd-run | tail -5",
         "python3 -m prozesscode.eslint-run; python3 -m prozesscode.jscpd-run", True,
         "zweiter Wrapper mit eigenem Filter wird ebenfalls bereinigt"),
        # Anführungszeichen werden maskiert: Eine Klammer im Argument beendet die Pipeline nicht,
        # und ein Wrapper-Name im String ist kein Aufruf.
        ('python3 -m prozesscode.dotnet-test --filter "Name~Foo(x)" | tail -5',
         'python3 -m prozesscode.dotnet-test --filter "Name~Foo(x)"', True,
         "Klammer im Argument: Filter wird trotzdem entfernt"),
        ('grep -rn "python3 -m prozesscode.qa-check" docs | head -20',
         'grep -rn "python3 -m prozesscode.qa-check" docs | head -20', False,
         "Wrapper-Name im String ist kein Aufruf"),
        ("python3 -m prozesscode.dotnet-test 2>&1 | tee log.txt",
         "python3 -m prozesscode.dotnet-test 2>&1 | tee log.txt", False,
         "reines tee bleibt"),
        ("python3 -m prozesscode.dotnet-test \\\n  | tail -3",
         "python3 -m prozesscode.dotnet-test", True,
         "Zeilenfortsetzung: Filter in der Folgezeile wird entfernt, samt Backslash"),
    ]
    for command, expected, expected_changed, desc in cases:
        result, changed = hook.strip_wrapper_filter(command)
        if result == expected and changed == expected_changed:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [strip      ] {desc}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [strip      ] {desc}: {command}")
            print(f"       Expected: {expected!r} (changed={expected_changed})")
            print(f"       Got:      {result!r} (changed={changed})")
            failures += 1

    # Der Rewrite muss beim Agenten ankommen: updatedInput + sichtbarer Hinweis.
    out = build_allow_output("python3 -m prozesscode.vitest-run | tail -50")
    if (out.get("updatedInput", {}).get("command") == "python3 -m prozesscode.vitest-run"
            and out.get("permissionDecision") == "allow"
            and "verbose" in (out.get("additionalContext") or "")):
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [output     ] updatedInput + Hinweis auf --verbose")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [output     ] updatedInput/Hinweis fehlt: {out}")
        failures += 1

    # Beide Rewrites zusammen: absoluter Pfad UND Filter in einem Befehl.
    both = build_allow_output(f"cd {REPO_ROOT}/Client && python3 -m prozesscode.eslint-run | tail -5")
    if both.get("updatedInput", {}).get("command") == "cd Client && python3 -m prozesscode.eslint-run":
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [output     ] Pfad-Normalisierung + Filter-Strip kombiniert")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [output     ] Kombination fehlerhaft: {both}")
        failures += 1

    return failures


def test_maskiere_strings() -> int:
    """Maskierung gleicher Länge: Quotes werden zu `_`, ausgeführte `$(…)` bleiben lesbar.

    Ist sie falsch, beendet eine Klammer im Argument die Wrapper-Pipeline zu früh, oder ein
    Wrapper-Name in einem String gilt als Aufruf – beides öffnet Lücken in Strip und Ablehnung.
    """
    print(f"\n{Colors.BOLD}=== Strings maskieren ==={Colors.RESET}")
    failures = 0
    cases = [
        ("'x' y", "'_' y", "einfache Quotes am Anfang"),
        ("a 'b(c) \"d\"' e", "a '________' e", "einfache Quotes schützen Klammern und doppelte Quotes"),
        ('x "a$(b "c") d" e', 'x "_$(b "_")__" e', "Substitution in doppelten Quotes bleibt lesbar"),
        ("\"$(grep '^$' x)\"", "\"$(grep '__' x)\"", "String in der Substitution wird maskiert"),
        ('"$(a (b) c) x"', '"$(a (b) c)__"', "verschachtelte Klammern in der Substitution"),
        ('"a\\"b" c', '"____" c', "Escape in doppelten Quotes"),
        ("\\'x y", "\\'x y", "Escape außerhalb: kein Quote-Beginn"),
        ('"a`b c`d" e', '"_`b c`_" e', "Backticks in doppelten Quotes bleiben lesbar"),
        ("a \\\n| b", "a __| b", "Zeilenfortsetzung wird maskiert"),
    ]
    for eingabe, erwartet, desc in cases:
        ergebnis = hook._maskiere_strings(eingabe)
        if ergebnis == erwartet and len(ergebnis) == len(eingabe):
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [maskieren   ] {desc}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [maskieren   ] {desc}: {eingabe!r}")
            print(f"       Expected: {erwartet!r}")
            print(f"       Got:      {ergebnis!r}")
            failures += 1
    return failures


def test_wrapper_filter_indirekt() -> int:
    """Wrapper-Ausgabe auf einem Umweg gefiltert: erlaubt und unverändert (S151).

    Umgeschrieben wird nur ein Filter in der eigenen Pipeline des Wrappers. Bis S151 lehnte der
    Hook die Umwege ab (Klammer, Variable, Prozess-Substitution, andere Stufe, Heredoc) – rund
    100 Zeilen Erkennung für 35 Ablehnungen, ein Teil davon mit irreführendem Grund. Ein Umweg
    kostet schlimmstenfalls ein abgeschnittenes Verdikt, keinen Schaden (DEV-schutzziel).
    """
    print(f"\n{Colors.BOLD}=== Wrapper-Filter auf Umwegen: unverändert ==={Colors.RESET}")
    failures = 0

    unveraendert = [
        ('echo "$(python3 -m prozesscode.dotnet-test)" | tail -5', "Substitution, dann gefiltert"),
        ('out=$(python3 -m prozesscode.dotnet-test 2>&1); echo "$out" | head -1', "Variable, dann gefiltert"),
        ("head -5 <(python3 -m prozesscode.dotnet-test)", "Prozess-Substitution"),
        ("for f in A B; do python3 -m prozesscode.dotnet-test --filter $f; done | tail -3", "Schleife gepiped"),
        ("python3 -m prozesscode.dotnet-test | grep -q FAIL && echo rot", "grep -q: Entfernen kehrte die Logik um"),
        ("python3 -m prozesscode.dotnet-test | wc -l", "andere Stufe als ein Filter"),
        ("python3 -m prozesscode.dotnet-test <<'X' | tail -3\nfoo\nX", "Wrapper mit Filter und Heredoc"),
        ("python3 -m prozesscode.dotnet-test && git log --oneline | head -3", "fremder Befehl hinter &&"),
    ]
    for command, desc in unveraendert:
        out = build_allow_output(command)
        if check_command(command)[0] == "allow" and "updatedInput" not in out:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [unverändert ] {desc}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [unverändert ] {desc}: {check_command(command)} {out}")
            failures += 1

    # Andere Regeln greifen weiter: Die Umleitung ins Repo bleibt abgelehnt.
    if not assert_decision("python3 -m prozesscode.dotnet-test | tail -5 > out.txt", "deny",
                           "GEGENPROBE: Umleitung hinter dem Filter bleibt abgelehnt"):
        failures += 1

    # ruff-run gibt nur ein Verdikt aus wie die übrigen Gate-Wrapper (OBS-S137-2).
    if hook.strip_wrapper_filter("python3 -m prozesscode.ruff-run | tail -3") == (
            "python3 -m prozesscode.ruff-run", True):
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [strip       ] ruff-run wird bereinigt")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [strip       ] ruff-run wird nicht bereinigt")
        failures += 1

    # Aufrufpfad: Der Rewrite der neuen Fälle kommt über check_command + Allow-Ausgabe an.
    befehl = 'python3 -m prozesscode.dotnet-test --filter "Name~Foo(x)" | tail -5'
    out = build_allow_output(befehl)
    if (check_command(befehl)[0] == "allow"
            and out.get("updatedInput", {}).get("command")
            == 'python3 -m prozesscode.dotnet-test --filter "Name~Foo(x)"'):
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [output      ] Rewrite trotz Klammer im Argument")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [output      ] Rewrite fehlt: {out}")
        failures += 1

    # Ein Heredoc, der Wrapper und Filter nur erwähnt, ist Text: erlaubt und nicht umgeschrieben.
    notiz = f"cat > {SCRATCH}/notiz.md <<'EOF'\nAgenten: python3 -m prozesscode.dotnet-test | tail -3\nEOF"
    out = build_allow_output(notiz)
    if check_command(notiz)[0] == "allow" and "updatedInput" not in out:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [output      ] Heredoc-Text bleibt unverändert")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [output      ] Heredoc-Text verändert: {out}")
        failures += 1

    return failures


def test_segment_expansion() -> int:
    """Konstrukte, die vorher pauschal als unbekannt galten (OBS-S111-4).

    Zu jeder Freigabe gehört die Gegenprobe: dieselbe Struktur mit destruktivem
    Kern muss weiter blocken, sonst wurde nur ein Loch geöffnet.
    """
    print(f"\n{Colors.BOLD}=== Segment-Expansion: neue Konstrukte (S121) ==={Colors.RESET}")
    failures = 0

    cases = [
        # --- Newline als Trenner -------------------------------------------------
        ("ls -la\ngit status --short", "allow", "Newline: zwei erlaubte Zeilen"),
        ("ls -la\nrm -rf /tmp/x", "deny", "GEGENPROBE Newline: destruktive zweite Zeile"),

        # --- Variablenzuweisung --------------------------------------------------
        ('out=$(git status --short); echo "$out"', "allow", "Zuweisung aus Substitution"),
        ("FOO=bar ls -la", "allow", "Zuweisungs-Präfix vor erlaubtem Befehl"),
        ("A=1 B='x y' ls -la", "allow", "mehrere Zuweisungs-Präfixe vor erlaubtem Befehl"),
        ("A=1 B=2 rm -rf /tmp/x", "deny", "GEGENPROBE: mehrere Präfixe vor destruktivem Befehl"),
        # Eine alleinstehende Zuweisung führt kein Kommando aus und überlebt den
        # Aufruf nicht – es gibt nichts zu erlauben. Fail-closed statt Durchwinken.
        ("SP=/pfad/zum/ding", "deny", "reine Wertzuweisung führt nichts aus"),
        ("SP=/pfad\ncat $SP/datei.txt", "allow", "Zuweisung + Nutzung in Folgezeile"),
        ("out=$(rm -rf /tmp/x)", "deny", "GEGENPROBE: destruktiv in Substitution"),
        ('CMD="rm -rf /"; $CMD', "deny", "GEGENPROBE: indirekte Ausführung via Variable"),
        ("eval \"git status\"", "deny", "GEGENPROBE: eval"),
        ("bash -c 'ls -la'", "deny", "GEGENPROBE: bash -c"),

        # --- Kette in einer Substitution (S151) ----------------------------------
        # Der Splitter trennte an `|` auch in $(…): Übrig blieb ein Bruchstück `. -name …`, das als
        # `source` galt – abgelehnt mit „Indirekte Befehlsausführung" (Session-Logs: 162 Befehle).
        ('f=$(find . -name x.md | head -1); python3 -m prozesscode.doc toc "$f"', "allow",
         "Pipe in einer Substitution"),
        ('for d in a b; do n=$(find "$d" -name x | wc -l); [ "$n" -gt 0 ] && echo "$d $n"; done', "allow",
         "Pipe in einer Substitution im Schleifenrumpf"),
        ("n=`ls | wc -l`; echo $n", "allow", "Pipe in Backticks"),
        ('n=`find . -name x | head -1`; wc -l "$n"', "allow", "Pipe in Backticks hinter einem Argument"),
        ('out=$(echo $(ls | wc -l) | head -1); echo "$out"', "allow", "Pipe hinter einer inneren Substitution"),
        ("out=$(echo $(rm -rf /tmp/x))", "deny", "GEGENPROBE: Substitution am Ende einer Substitution"),
        ("x=$(cd Client; ls)", "allow", "Semikolon in einer Substitution"),
        ("out=$(ls | rm -rf /tmp/x)", "deny", "GEGENPROBE: destruktives Glied hinter der Pipe in $(…)"),
        ("out=$(ls; rm -rf /tmp/x)", "deny", "GEGENPROBE: destruktives Glied hinter ; in $(…)"),
        ("n=`ls | rm -rf /tmp/x`", "deny", "GEGENPROBE: destruktives Glied in Backticks"),
        # Arithmetik führt nichts aus (Deny-Log: 19 Fälle).
        ("total=0; total=$((total+1)); echo $total", "allow", "Arithmetik"),
        ("echo $(( $(rm -rf /tmp/x) + 1 ))", "deny", "GEGENPROBE: Substitution in der Arithmetik"),

        # --- Lesebefehle und Zeit-Vorsätze (S151, Deny-Log) -------------------------
        ("od -c AGENTS.md | tail -3", "allow", "od"),
        ("ps aux | grep dotnet", "allow", "ps"),
        ("paste -sd, liste.txt", "allow", "paste"),
        ("comm -12 a.txt b.txt", "allow", "comm"),
        ("git grep -n TD-S148-1 HEAD", "allow", "git grep"),
        ("timeout 60 git log --oneline", "allow", "timeout als Vorsatz"),
        ("time python3 -m prozesscode.anchors check", "allow", "time als Vorsatz"),
        ("timeout 5 rm -rf /tmp/x", "deny", "GEGENPROBE: timeout vor destruktivem Befehl"),
        ("time curl https://example.com", "deny", "GEGENPROBE: time vor unbekanntem Befehl"),

        # --- Backticks und $(…) als Text -------------------------------------------
        # In Single-Quotes führt Bash nichts aus, ein escapter Backtick ist auch in
        # Double-Quotes Text. Wer in Markdown nach `code` sucht, braucht genau das (vor der
        # Korrektur dreimal abgelehnt, die Meldung nannte den Grund nicht).
        ("grep -n '`tdd`' AGENTS.md", "allow", "Backticks in Single-Quotes sind Text"),
        ('grep -n "\\`tdd\\`" AGENTS.md', "allow", "escapte Backticks in Double-Quotes sind Text"),
        ("grep -n '$(rm -rf /tmp/x)' AGENTS.md", "allow", "$(…) in Single-Quotes ist Text"),
        ('grep -n "`rm -rf /tmp/x`" AGENTS.md', "deny",
         "GEGENPROBE: Backtick-Substitution in Double-Quotes wird ausgeführt"),
        ("grep -n 'a' `rm -rf /tmp/x`", "deny",
         "GEGENPROBE: Backticks hinter einem Single-Quote-Argument"),
        ('grep -n "it\'s" `rm -rf /tmp/x`', "deny",
         "GEGENPROBE: Apostroph in Double-Quotes öffnet keinen Single-Quote"),

        # --- Heredoc -------------------------------------------------------------
        ("cat <<'EOF'\nfoo | bar; baz && qux\nEOF", "allow",
         "Heredoc-Body ist Text, kein Befehl"),
        # Der Body verschwindet aus der Analyse, der Träger bleibt geprüft: übrig
        # bleibt `git commit …`, und das ist weiterhin WRONG_APPROACH (mit
        # --allow-once freigabefähig). Der Heredoc erkauft keine Freigabe.
        ("git commit -q -F - <<'MSG'\nSession 121: irgendwas\nMSG", "deny",
         "Heredoc: commit bleibt User-Aktion"),
        ("bash <<'EOF'\nrm -rf /\nEOF", "deny", "GEGENPROBE: Interpreter frisst Heredoc"),
        ("python3 - <<'PY'\nprint(1)\nPY", "deny", "GEGENPROBE: python3 - bleibt gesperrt"),
        # Ein Heredoc in "$(…)" ist ebenso Text – die Substitution hebt die äußeren
        # Anführungszeichen auf. Sonst gälte etwa das `>` einer Mailadresse im
        # Co-Author-Trailer als Datei-Redirect.
        ('echo "$(cat <<\'EOF\'\nfoo > bar\nEOF\n)"', "allow",
         'Heredoc in "$(…)": > im Body ist kein Redirect'),
        ('echo "$(bash <<\'EOF\'\nrm -rf /\nEOF\n)"', "deny",
         'GEGENPROBE: Interpreter in "$(…)" frisst Heredoc'),
        ('echo "a > b"', "allow", "> in einem normalen String bleibt Text"),
        # Nach `)` gilt wieder das äußere "…": Ein `<<X` dort ist Text. Würde es als Heredoc
        # gelesen, verschwänden die echten Befehle der Folgezeilen aus der Prüfung.
        # Aufbau so, dass ein falsch gelesenes `<<X` ein gültiges `echo "…"` übrig ließe.
        ('echo "$(pwd) <<X"\nrm -rf /tmp/x\nX\n"', "deny",
         'GEGENPROBE: <<X in "…" nach $(…) blendet Folgezeilen nicht aus'),
        # Ausgeblendet wird nur der Body – der Rest der Operatorzeile bleibt geprüft.
        ("cat <<'EOF' | bash\nrm -rf /tmp/x\nEOF", "deny",
         "GEGENPROBE: Pipe in der Operatorzeile reicht den Body an bash"),
        ("cat <<'X' | bash; rm -rf /tmp/x", "deny",
         "GEGENPROBE: Heredoc ohne Body – Rest der Zeile bleibt geprüft"),
        ("python3 -m prozesscode.tracker <<'EOF' | jq -r '.x'\n{}\nEOF", "allow",
         "erlaubter Konsument in der Operatorzeile bleibt erlaubt"),
        # Ein Heredoc ohne Quote am Marker führt $(…) und `…` im Body aus. Agenten brauchen
        # ihn nicht (Bestand: kein einziger Fall) – abgelehnt statt den Body zu analysieren.
        ("cat <<EOF\n$(rm -rf /tmp/x)\nEOF", "deny", "GEGENPROBE: ungequoteter Heredoc führt $(…) aus"),
        ("cat <<EOF\nnur Text\nEOF", "deny", "ungequoteter Heredoc wird grundsätzlich abgelehnt"),
        ('grep -n "<<EOF" tests/test-bash-permission.py', "allow", "<<EOF als Suchtext bleibt erlaubt"),
        ("git log --oneline <<< x", "allow", "Here-String ist kein Heredoc"),

        # --- ANSI-C-Quoting ------------------------------------------------------
        # `$'…'` erlaubt `\'` im String; der Zerleger kennt das nicht und läse den Rest als
        # einen einzigen Befehl. Agenten nutzen es nicht (Bestand: kein Fall) – abgelehnt.
        ("echo $'\\''; rm -rf /tmp/x", "deny", "GEGENPROBE: $'…' verschleiert den Folgebefehl"),
        ("echo $'a\\tb'", "deny", "$'…' wird grundsätzlich abgelehnt"),
        ("grep -v '^$' docs/tech-debt.md", "allow", "$ am Ende eines normalen Strings ist kein $'"),
        ('grep -n "$\'" docs/tech-debt.md', "allow", "$' in doppelten Quotes ist Text"),
        ('echo "Leer: $(grep -cE \'^---$\' docs/tech-debt.md)"', "allow",
         "'…$' in einer Substitution in doppelten Quotes ist kein $' (im Bestand vorgekommen)"),

        # --- Schleifen -----------------------------------------------------------
        ("for f in a b; do echo $f; done", "allow", "Schleife mit lesendem Rumpf"),
        ("for f in a b; do\n  grep foo $f\ndone", "allow", "mehrzeilige Schleife, lesend"),
        ("for f in a b; do rm $f; done", "deny", "GEGENPROBE: rm im Schleifenrumpf"),
        ("for f in a b; do mv $f x; done", "deny", "GEGENPROBE: mv im Schleifenrumpf"),

        # --- find -exec / xargs --------------------------------------------------
        ("find . -name '*.cs' -exec cat {} \\;", "allow", "find -exec mit erlaubtem Kern"),
        ("find . -name '*.cs' -exec rm {} \\;", "deny", "GEGENPROBE: find -exec rm"),
        ("find . -name '*.md' | xargs wc -l", "allow", "xargs mit erlaubtem Kern"),
        ("find . -type f | xargs rm", "deny", "GEGENPROBE: xargs rm"),

        # --- Prozess-Substitution ------------------------------------------------
        ("diff <(git show HEAD:README.md) README.md", "allow", "Prozess-Substitution, lesend"),
        ("diff <(rm -rf /tmp/x) README.md", "deny", "GEGENPROBE: destruktiv in <(…)"),

        # --- Scratchpad ----------------------------------------------------------
        # S130: Ein Python-Script führt beliebigen Code aus und umgeht damit genau die
        # Prüfung, für die dieser Hook existiert – der Ablageort ändert daran nichts.
        # Ausführen braucht deshalb `# --allow-once`; Ablegen (Redirect) bleibt frei.
        (f"python3 {SCRATCH}/auswertung.py", "deny", "Script-Ausführung im Scratchpad"),
        (f"python3 {SCRATCH}/auswertung.py # --allow-once", "ask",
         "Scratchpad-Script mit Einmal-Marker → Freigabe"),
        (f"git diff > {SCRATCH}/run.diff", "allow", "Redirect ins Scratchpad – Ablegen bleibt frei"),
        ("git diff > /tmp/claude-1000/s/000000000000/scratchpad/x", "deny",
         "GEGENPROBE: Scratchpad einer fremden Session"),
        ("python3 /home/kieritz/beliebig/script.py", "deny",
         "GEGENPROBE: python3 außerhalb Scratchpad/Repo"),
        ("git diff > /etc/passwd", "deny", "GEGENPROBE: Redirect außerhalb"),

        # --- String-Maskierung (Erwähnung ≠ Ausführung) --------------------------
        ('grep -rn "npm run lint" docs/', "allow", "Suchmuster nennt Wrapper-Befehl"),
        ("git log -S'npx vitest' -- .claude/", "allow", "Pickaxe-Suche nach Befehlsnamen"),
        ('eval "npx vitest"', "deny", "GEGENPROBE: eval führt den String aus"),
        ("xargs npx vitest", "deny", "GEGENPROBE: xargs führt den String aus"),
        ("npx vitest run", "deny", "GEGENPROBE: echter Aufruf bleibt gesperrt"),

        # --- awk / date ----------------------------------------------------------
        ("awk '/^## /' docs/tech-debt.md", "allow", "awk liest"),
        ("grep -c foo docs/x.md | awk '{print $1}'", "allow", "awk in der Kette"),
        ("date +%F", "allow", "date mit Format-Argument"),
        ('printf "%s\\n" hallo', "allow", "printf schreibt nach stdout"),

        # --- S130: read-only-Textwerkzeuge, die je einzeln blockten --------------
        ("echo abc | fold -w2", "allow", "fold bricht Zeilen um, schreibt nichts"),
        ("echo abc | rev", "allow", "rev dreht Zeilen um, schreibt nichts"),

        # --- S121: blockten bisher nur zufällig über die Mehrzeilen-Lücke --------
        ("test -f README.md && echo da", "allow", "test als Bedingung"),
        ("[ -f README.md ] && echo da", "allow", "[ … ] als Bedingung"),
        ("docker compose config", "allow", "docker compose config startet nichts"),
        ("git check-ignore -v .claude/tmp/x.log", "allow", "git check-ignore ist lesend"),
        ("git checkout features/ingredients.feature", "deny",
         "GEGENPROBE: git checkout <datei> verwirft lokale Änderungen"),
    ]
    for command, expected, desc in cases:
        if not assert_decision(command, expected, desc):
            failures += 1

    # Heredoc-Stripping isoliert: Body raus, Träger bleibt prüfbar
    stripped = strip_heredoc_bodies("git commit -F - <<'EOF'\nfoo | bar\nEOF")
    if "foo | bar" not in stripped and "git commit" in stripped:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [heredoc    ] Body entfernt, Träger bleibt")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [heredoc    ] Body entfernt, Träger bleibt")
        print(f"       Got: {stripped!r}")
        failures += 1

    # Klammer-Stapel isoliert: eine Subshell `( … )` – frei oder in "$(…)" – kehrt danach in
    # den Kontext zurück, in dem sie begann; der folgende Heredoc wird ausgeblendet.
    for label, command in [
        ("nach freier Subshell", "(true); cat <<'EOF'\nBODY\nEOF"),
        ('nach Subshell in "$(…)"', "echo \"$( (true); cat <<'EOF'\nBODY\nEOF\n)\""),
    ]:
        stripped = strip_heredoc_bodies(command)
        if "BODY" not in stripped:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [heredoc    ] Body entfernt {label}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [heredoc    ] Body entfernt {label}")
            print(f"       Got: {stripped!r}")
            failures += 1

    # Beide Commit-Formen bekommen denselben Grund – auch mit Co-Author-Trailer, dessen
    # `<…@…>` kein Redirect ist. Der Grund landet im Freigabe-Prompt.
    trailer = "Betreff\n\nText\n\nCo-Authored-By: Claude <noreply@anthropic.com>"
    for form, command in [
        ("-F -", f"git commit -F - <<'EOF' # --allow-once\n{trailer}\nEOF"),
        ('-m "$(…)"', f"git commit -m \"$(cat <<'EOF'\n{trailer}\nEOF\n)\" # --allow-once"),
    ]:
        decision, reason, _ = check_command(command)
        if decision == "ask" and "Commits sind User-Aktionen" in reason:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [heredoc    ] commit {form}: Grund ist die User-Aktion")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [heredoc    ] commit {form}: Grund ist die User-Aktion")
            print(f"       Got: {decision!r} | reason: {reason[:80]!r}")
            failures += 1

    # Unbeendetes Heredoc: fail-closed, der Rest darf nicht verschwinden
    stripped = strip_heredoc_bodies("cat <<'EOF'\nrm -rf /")
    if "rm -rf /" in stripped:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [heredoc    ] unbeendet → Rest bleibt geprüft")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [heredoc    ] unbeendet → Rest bleibt geprüft")
        print(f"       Got: {stripped!r}")
        failures += 1

    return failures


def test_allowed_logging() -> int:
    print(f"\n{Colors.BOLD}=== Allowed-Command-Logging (OBS-3 D) ==={Colors.RESET}")
    import tempfile
    failures = 0

    # Erlaubte Befehle gehen in ein SEPARATES Log (nicht ins Deny-Log).
    if hook._ALLOWED_LOG_FILE != hook._LOG_FILE:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [log        ] allowed-Log ≠ denied-Log")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [log        ] allowed- und denied-Log sind identisch")
        failures += 1

    # _log_command schreibt [log_type] + Befehl in die angegebene Datei.
    with tempfile.TemporaryDirectory() as d:
        target = os.path.join(d, "sub", "allowed.log")  # Verzeichnis wird angelegt
        hook._log_command("ls -la && echo done", "ALLOW", target)
        content = open(target, encoding="utf-8").read()
        if "[ALLOW] ls -la && echo done" in content:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [log        ] _log_command schreibt in Zieldatei")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [log        ] Inhalt unerwartet: {content!r}")
            failures += 1

    return failures


def test_deny_text_werkzeugfrage() -> int:
    """Der Deny-Text stellt die Werkzeugfrage, bevor er ein Script anbietet (OBS-S119-1).

    Der Text ist selbst ein Wegweiser: In S119 hat er einen Edit-Fall in ein Wegwerf-Script
    gelenkt – das riskantere Werkzeug, weil blindes Slicing still schneidet, während ein
    Edit-Mismatch fehlschlägt. Geprüft wird deshalb die Reihenfolge, nicht nur das Vorkommen.
    """
    print(f"\n{Colors.BOLD}=== Deny-Text: Werkzeugfrage vor Script-Ausweg ==={Colors.RESET}")
    failures = 0
    text = hook._NO_HINT_MESSAGE

    checks: list[tuple[bool, str]] = [
        ("Werkzeugfrage" in text, "nennt die Werkzeugfrage"),
        (
            "Werkzeugfrage" in text
            and "Scratchpad" in text
            and text.index("Werkzeugfrage") < text.index("Scratchpad"),
            "Werkzeugfrage steht VOR dem Scratchpad-Ausweg",
        ),
        (hook.ONE_TIME_MARKER in text, "nennt den Einmal-Marker"),
    ]
    for ok, desc in checks:
        if ok:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [text        ] {desc}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [text        ] {desc}")
            failures += 1

    # Wirkungstest statt Textprüfung: Der im Deny-Text empfohlene Weg darf nicht selbst
    # blockieren. Sonst lenkt der Hinweis in ein zweites Deny – der Ausfall wäre stumm,
    # weil ein Text nicht scheitert. Der Marker macht daraus ein `ask`, kein `deny`.
    empfohlen = f"python3 {SCRATCH}/foo.py {hook.ONE_TIME_MARKER}"
    if not assert_decision(empfohlen, "ask", "empfohlener Weg blockiert nicht"):
        failures += 1

    # Der empfohlene Suchweg muss existieren. Die Werkzeuge Grep/Glob fehlen unter Linux/WSL
    # jeder Session mit Bash (gemessen mit Claude Code 2.1.295) – und nur dort erscheint dieser Text.
    if "Grep, Glob" in text or "Grep/Glob" in text:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [text        ] empfiehlt nicht verfügbare Werkzeuge Grep/Glob")
        failures += 1
    else:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [text        ] empfiehlt keine nicht verfügbaren Werkzeuge")
    for suche in ("grep -rn muster docs/", "find docs -name '*.md'"):
        if not assert_decision(suche, "allow", "empfohlener Suchweg blockiert nicht"):
            failures += 1

    # stdin-Python ist die häufigste geblockte Klasse (S130: 11 Treffer/30 Tage) und braucht
    # deshalb einen eigenen Hinweis statt des generischen Textes.
    hint = hook._get_smart_hint("python3 - <<'EOF'\nprint(1)\nEOF")
    if hint:
        print(f"  {Colors.GREEN}PASS{Colors.RESET} [text        ] stdin-Python hat einen eigenen Hinweis")
    else:
        print(f"  {Colors.RED}FAIL{Colors.RESET} [text        ] stdin-Python hat einen eigenen Hinweis")
        failures += 1

    return failures


def test_allow_list_text() -> int:
    """Die `--list`-Ausgabe darf keinen Befehl als erlaubt ausgeben, der deny ist.

    Dieser Text wird am Session-Start injiziert und ist für jeden Agenten die Quelle
    darüber, was geht. Eine falsche Zeile darin fällt nirgends auf – sie erzeugt einen
    Deny erst Sessions später, und der sieht dann nach Agentenfehler aus (Klasse STUMM).
    Bis S130 hatte die Funktion keinen einzigen Test.
    """
    print(f"\n{Colors.BOLD}=== Allow-Listen-Text (--list) ==={Colors.RESET}")
    failures = 0
    text = hook.allow_list_text()

    scratchpad_zeilen = [z for z in text.splitlines() if "<scratchpad>/" in z and "python3" in z]
    checks: list[tuple[bool, str]] = [
        (bool(scratchpad_zeilen), "nennt den Scratchpad-Aufruf überhaupt"),
        (
            all(hook.ONE_TIME_MARKER in z for z in scratchpad_zeilen),
            "jede Scratchpad-Aufrufzeile trägt den Einmal-Marker (sonst führt sie ins Deny)",
        ),
        ("Grep/Glob" not in text, "empfiehlt keine Werkzeuge, die Sessions mit Bash fehlen"),
    ]
    for ok, desc in checks:
        if ok:
            print(f"  {Colors.GREEN}PASS{Colors.RESET} [liste       ] {desc}")
        else:
            print(f"  {Colors.RED}FAIL{Colors.RESET} [liste       ] {desc}")
            failures += 1

    return failures


def main() -> None:
    total_failures = 0

    total_failures += test_compound_detection()
    total_failures += test_redirect_detection()
    total_failures += test_deny_patterns()
    total_failures += test_allow_patterns()
    total_failures += test_deny()
    total_failures += test_one_time_marker()
    total_failures += test_write_access_scripts()
    total_failures += test_auditoren_nur_lesend()
    total_failures += test_deny_overrides_allow()
    total_failures += test_edge_cases()
    total_failures += test_path_normalization()
    total_failures += test_cd_npm_deny()
    total_failures += test_wrapper_filter_strip()
    total_failures += test_maskiere_strings()
    total_failures += test_wrapper_filter_indirekt()
    total_failures += test_segment_expansion()
    total_failures += test_allowed_logging()
    total_failures += test_deny_text_werkzeugfrage()
    total_failures += test_allow_list_text()

    print(f"\n{'=' * 60}")
    if total_failures == 0:
        print(f"{Colors.GREEN}{Colors.BOLD}Alle Tests bestanden!{Colors.RESET}")
    else:
        print(f"{Colors.RED}{Colors.BOLD}{total_failures} Test(s) fehlgeschlagen!{Colors.RESET}")
    sys.exit(1 if total_failures > 0 else 0)


if __name__ == "__main__":
    main()
