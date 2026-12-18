import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'
import functional from 'eslint-plugin-functional'
import { defineConfig, globalIgnores } from 'eslint/config'

// Schaltet den prozessweiten Cache von is-immutable-type ab (functional/prefer-immutable-types). eslint-plugin-
// functional 10.0.1 nutzt ihn immer, außer bei NODE_ENV=test, und liest die Variable bei jeder Prüfung – das Setzen
// hier wirkt also für jeden Aufrufweg, der diese Datei lädt. Der Cache-Schlüssel (getRecursionIdentity) ist für alle
// readonly-Arrays derselbe; weil ESLint die Dateien in der Reihenfolge prüft, in der ihr Lesen fertig wird, meldete
// die Regel sporadisch ReadonlyShallow an durchgehend readonly Code. Ohne den globalen Cache ist das Ergebnis stabil;
// innerhalb eines Typs mit zwei readonly-Arrays kann die Regel weiterhin einen Verstoß übersehen (TD in
// docs/tech-debt.md, „prefer-immutable-types übersieht …“). Nebenwirkung: typescript-estree zeigt dann Warnungen zu
// veralteten AST-Eigenschaften an; Laufzeit ~4 s mehr je vollem Lauf.
process.env.NODE_ENV = 'test'

// Meldung des Snackbar-Import-Guards (Block unten) – eine Quelle für alle gesperrten Importformen.
const SNACKBAR_GUARD_MESSAGE =
  'Snackbar nur unter src/components/ importieren. Für „Rückgängig"-Toasts die geteilte Komponente src/components/UndoToast.tsx nutzen (ADR-S112-5).'

// Test-Override „Veränderlicher Zustand in Tests" (unten): Variablen auf Modulebene durchgehend unveränderlich.
const TEST_MODULE_VARIABLES = { enforcement: 'ReadonlyDeep', ignoreInFunctions: true, ignoreInferredTypes: false }

export default defineConfig([
  globalIgnores(['dist', '.stryker-tmp']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      js.configs.recommended,
      tseslint.configs.strictTypeChecked,
      reactHooks.configs.flat['recommended-latest'],
      reactRefresh.configs.vite,
      functional.configs.recommended,
    ],
    languageOptions: {
      ecmaVersion: 2020,
      globals: globals.browser,
      parserOptions: {
        projectService: {
          allowDefaultProject: ['src/test/*.{ts,tsx}'],
          // src/test ist aus tsconfig.app.json ausgeschlossen und läuft über das Default-Projekt. Ohne diese
          // Angabe nimmt es tsconfig.json, das nur Referenzen trägt – also TypeScripts Standardoptionen (kein
          // jsx, keine Bundler-Auflösung). Dann gilt ein Import aus src (z.B. appRoutes) beim Lint der
          // einzelnen Datei als error-typed, und der Edit-Hook meldet no-unsafe-argument.
          defaultProject: 'tsconfig.app.json',
        },
        tsconfigRootDir: import.meta.dirname,
      },
    },
    // Workaround, Stand eslint-plugin-functional 10.0.0 / is-immutable-type 5.0.4 (beim Update prüfen):
    // prefer-immutable-types hält Branded Types (`string & { readonly __brand }`, CGT-branded-types) für nur
    // flach readonly, weil is-immutable-type die String-Methoden mitzählt. Der Override greift nur über den
    // Alias-Namen – einer auf einen generischen `Brand<T, N>` griff im Versuch nicht. Neuer Brand → hier
    // eintragen; fehlt er, meldet die Regel jedes Objekt, das ihn als Feld trägt. Namen im Client eindeutig
    // halten: Ein anderer Typ gleichen Namens gälte sonst still als unveränderlich.
    settings: {
      immutability: {
        overrides: [
          { type: /^(IngredientId|IngredientName|Unit|ETag|RecipeId|RecipeTitle|IngredientsText|StepInstruction)$/, to: 'Immutable' },
        ],
      },
    },
    rules: {
      'prefer-const': 'error',
      'no-var': 'error',
      'no-param-reassign': 'error',

      // Exhaustive switch/if on discriminated unions – pflicht für Sum-Type-Pattern
      '@typescript-eslint/switch-exhaustiveness-check': 'error',
      // Readonly class properties where possible
      '@typescript-eslint/prefer-readonly': 'error',

      // --- Code-Qualitäts-Metriken (OBS-S085-7) ---
      // complexity + max-depth: error, gilt auch für Tests – hohe Komplexität/Schachtelung
      // im Test ist selbst ein Smell (verschleierte Logik gehört nicht in den Test).
      'complexity': ['error', 10],
      'max-depth': ['error', 4],
      // max-params: warn statt error – Konstruktoren/Domänenobjekte sind nicht sauber per
      // Glob ausschließbar; der harte Param-Deckel liegt im C#-Layer (SonarAnalyzer/.editorconfig).
      'max-params': ['warn', 4],
      // max-lines-per-function: warn (Lint-Deckel). Die Guideline strebt ~20 Zeilen an
      // (Aspiration); Lint ≥ Guideline. Für Tests aus (Override unten) – tabellengetriebene
      // Tests/viele Assertions blähen die Zeilenzahl ohne echten Komplexitäts-Smell.
      'max-lines-per-function': ['warn', { 'max': 50, 'skipBlankLines': true, 'skipComments': true }],
      'max-lines': ['warn', 500],

      // --- functional/recommended Overrides ---

      // Technischer React-Zwang: Hooks und Rendering sind inherent side-effectful.
      // useEffect, dispatch, createRoot().render() etc. sind Expression Statements by design.
      'functional/no-expression-statements': 'off',

      // Technischer React-Zwang: Event-Handler geben void zurück. Das ist kein Smell,
      // sondern der React-Vertrag für onClick/onChange etc.
      'functional/no-return-void': 'off',

      // Technischer React-Zwang: Komponenten-Props mischen inhärent Daten (boolean, string)
      // und Callbacks (() => void). Das ist der React-Vertrag für Props-Typen.
      // functional/no-mixed-types wäre hier strukturell nicht befolgbar ohne die
      // Component-API aufzusplitten, was gegen KISS verstößt.
      'functional/no-mixed-types': 'off',

      // Technischer React-Zwang: Parameterlose Komponenten und Hooks sind valide Patterns.
      // `const Spinner = () => <div />` soll erlaubt sein.
      'functional/functional-parameters': 'off',

      // throw ist in exhaustive-switch-Handlern (default: never) und für echte technische
      // Ausnahmezustände (5xx, Netzwerk) erlaubt. functional/no-throw-statements ist zu
      // aggressiv: es würde auch `throw new Error(...)` in default-never-Zweigen blockieren,
      // die für strukturelle Vollständigkeit nötig sind. Enforcement via Review-Checkliste.
      'functional/no-throw-statements': 'off',
    },
  },

  // --- Zeilen-Metriken aus für Tests (OBS-S085-7, erweitert um max-lines) ---
  // complexity (10) und max-depth (4) gelten weiter auch für Tests und fangen echte Smells
  // (verschleierte Logik im Test) ab; nur die verrauschten ZEILEN-Metriken sind hier aus:
  // max-lines-per-function (tabellengetriebene Tests/viele Assertions) UND max-lines auf
  // Datei-Ebene. Test-Dateien wachsen strukturell linear mit der Szenario-Zahl (jede Story
  // fügt Tests derselben Fläche hinzu) – Dateilänge ist hier kein Komplexitäts-Smell, den
  // ein Deckel sinnvoll begrenzt, sondern führte nur zu mechanischem Aufteilen ohne Nutzen.
  {
    files: ['**/*.{test,spec}.{ts,tsx}'],
    rules: {
      'max-lines-per-function': 'off',
      'max-lines': 'off',
    },
  },

  // --- Veränderlicher Zustand in Tests: erlaubt im Test, verboten auf Modulebene ---
  // Ein Test-Setup ist absichtlich veränderlich: MSW-Handler schalten per `let` um, Capture-Objekte
  // halten Requests für den Then-Block, Deferreds geben Antworten frei. immutable-data und no-let
  // brachten hier nur stereotype Suppressionen und Umwege (vi.fn als Liste). Was in Tests
  // wirklich schadet, sind geteilte Daten auf Modulebene, die ein Test für alle folgenden verändert –
  // dafür verlangt prefer-immutable-types dort einen durchgehend unveränderlichen Typ, auch wenn er
  // abgeleitet ist; danach blockt der Compiler jede Mutation. Lücken: Daten auf describe-Ebene (der
  // Rumpf gilt der Regel als Funktion); per Spread aus readonly-Feldern kopierte Objekte (die Regel hält
  // sie für unveränderlich, TypeScript nicht – Builder deshalb mit readonly-Rückgabetyp); TD
  // „prefer-immutable-types übersieht …" (docs/tech-debt.md). Guideline: CGT-test-code.
  // Die Optionen außer `variables` wiederholen die aus functional.configs.recommended (Stand 10.0.1);
  // eine Regel-Angabe ersetzt die Optionen, statt sie zu ergänzen.
  // Testhelfer unter src/test/ sind Test-Setup und gelten wie Testdateien; ohne Unterordner, wie
  // allowDefaultProject oben. src/mocks/ bleibt draußen: Der MSW-Server dort ist eine geteilte, veränderliche
  // Instanz auf Modulebene, die die Variablen-Regel unten nicht zulässt.
  {
    files: ['**/*.{test,spec}.{ts,tsx}', 'src/test/*.{ts,tsx}'],
    rules: {
      'functional/immutable-data': 'off',
      'functional/no-let': 'off',
      'functional/prefer-immutable-types': ['error', {
        enforcement: 'None',
        variables: TEST_MODULE_VARIABLES,
        overrides: [
          { specifiers: [{ from: 'lib' }, { from: 'package' }], options: { ignoreInferredTypes: true, parameters: { enforcement: 'ReadonlyShallow' }, variables: TEST_MODULE_VARIABLES } },
          { specifiers: { from: 'file' }, options: { ignoreInferredTypes: true, parameters: { enforcement: 'ReadonlyDeep' }, variables: TEST_MODULE_VARIABLES } },
        ],
      }],
    },
  },

  // --- ROP: neverthrow-Shortcuts verboten (außer in Tests) ---
  // .isOk() / .isErr() sind partielle Checks – stattdessen .match(ok, err) verwenden.
  // ._unsafeUnwrap() ist ein expliziter Laufzeit-Fehler-Auslöser – nur in Tests erlaubt.
  {
    files: ['src/**/*.{ts,tsx}'],
    ignores: ['src/**/*.test.{ts,tsx}', 'src/**/*.spec.{ts,tsx}'],
    rules: {
      'no-restricted-syntax': [
        'error',
        {
          selector: "MemberExpression[property.name='isOk']",
          message: "isOk() nicht verwenden. Stattdessen .match(ok => ..., err => ...) (neverthrow) nutzen. Siehe docs/guidelines/coding-guideline-typescript.md#CGT-rop.",
        },
        {
          selector: "MemberExpression[property.name='isErr']",
          message: "isErr() nicht verwenden. Stattdessen .match(ok => ..., err => ...) (neverthrow) nutzen. Siehe docs/guidelines/coding-guideline-typescript.md#CGT-rop.",
        },
        {
          selector: "MemberExpression[property.name='_unsafeUnwrap']",
          message: "_unsafeUnwrap() ist nur in Tests erlaubt. Im Produktionscode .match(ok => ..., err => ...) verwenden.",
        },
      ],
    },
  },

  // --- fetch() verboten außerhalb von src/services/ ---
  // API-Calls gehören ausschließlich in src/services/, nicht in Komponenten, Pages oder Hooks.
  {
    files: ['src/**/*.{ts,tsx}'],
    ignores: ['src/services/**/*.{ts,tsx}'],
    rules: {
      'no-restricted-syntax': [
        'error',
        {
          selector: "CallExpression[callee.name='fetch']",
          message: "fetch() nicht direkt verwenden. API-Calls gehören ausschließlich in src/services/.",
        },
      ],
    },
  },

  // --- React Query: Wrapper-Pflicht ---
  // useQuery/useMutation nie direkt verwenden – stattdessen useResultQuery/useResultMutation.
  // Ausnahme: die Wrapper-Dateien selbst dürfen direkt importieren.
  {
    files: ['src/**/*.{ts,tsx}'],
    ignores: [
      'src/hooks/useResultQuery.ts',
      'src/hooks/useResultMutation.ts',
    ],
    rules: {
      '@typescript-eslint/no-restricted-imports': [
        'error',
        {
          paths: [
            {
              name: '@tanstack/react-query',
              importNames: ['useQuery', 'useMutation'],
              message: "useQuery/useMutation nicht direkt verwenden. Stattdessen useResultQuery/useResultMutation aus src/hooks/ nutzen. Siehe docs/guidelines/coding-guideline-typescript.md#CGT-react-query.",
            },
          ],
        },
      ],
    },
  },

  // --- Import-Guard Snackbar (ADR-S112-5, Schicht „Umgehungsschutz") ---
  // Toasts leben in src/components/ (UndoToast u. a.): Auto-Hide-Neustart, Clickaway-Schutz und
  // Kontrastfarbe sind dort einmal gelöst. Eine Seite, die selbst eine Snackbar baut, würde das
  // Querschnittsverhalten daneben neu erfinden. Eigene Regel (base `no-restricted-imports`), damit
  // sie sich nicht mit der React-Query-Regel oben um die Optionen eines Regelnamens streitet.
  {
    files: ['src/**/*.{ts,tsx}'],
    ignores: ['src/components/**'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          paths: [
            { name: '@mui/material/Snackbar', message: SNACKBAR_GUARD_MESSAGE },
            { name: '@mui/material/SnackbarContent', message: SNACKBAR_GUARD_MESSAGE },
            {
              name: '@mui/material',
              importNames: ['Snackbar', 'SnackbarCloseReason', 'SnackbarContent'],
              message: SNACKBAR_GUARD_MESSAGE,
            },
          ],
          // Tiefimporte unterhalb der Module (z. B. @mui/material/Snackbar/useSnackbar)
          patterns: [
            { group: ['@mui/material/Snackbar/*', '@mui/material/SnackbarContent/*'], message: SNACKBAR_GUARD_MESSAGE },
          ],
        },
      ],
    },
  },
])
