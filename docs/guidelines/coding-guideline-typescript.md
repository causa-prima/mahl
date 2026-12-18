# Guideline für das Generieren von TypeScript/React-Code

<!--
wann-lesen: Bevor du TypeScript/React-Produktionscode oder Tests schreibst (nach docs/guidelines/coding-guideline-general.md)
kritische-regeln:
  - Alle Domain-Konzepte als Branded Types ausdrücken (string/number/uuid nie direkt verwenden)
  - Zustände als Discriminated Union mit status-Feld modellieren, nie als boolean-Flags
  - Validierungsfehler ausschließlich via neverthrow Result<T, E> behandeln
  - API-Calls in src/services/, Domänen-Logik in src/domain/ ablegen
  - Ausschließlich unknown + Type Guard oder konkreten Typ verwenden (kein any)
-->

<a id="CGT-inhalt"></a>
## Inhalt

| Abschnitt | Inhalt | Wann lesen |
|-----------|--------|------------|
| [Verbotene Muster](#CGT-verbotene-muster) | Verbotene Muster auf einen Blick (Tabelle) | Als schnelle Referenz ohne vollständiges Lesen |
| [Immutability](#CGT-immutability) | readonly, as const, kein direktes Mutieren, Spreading statt push/assign | Beim Erstellen von State oder Datenstrukturen |
| [Branded Types](#CGT-branded-types) | Branded Type Pattern, nominale Brand-Vergabe an der API-Grenze (keine Regelprüfung) | Beim Modellieren von IDs oder Domain-Konzepten |
| [Discriminated Unions](#CGT-discriminated-unions) | RequestState-Pattern, exhaustive switch, keine Boolean-Flags | Beim Modellieren von Lade-/Fehler-/Erfolgszuständen |
| [Railway-Oriented Programming](#CGT-rop) | neverthrow ok/err/Result/ResultAsync, .andThen()/.match() | Beim Schreiben von Validierungs- oder API-Verkettungen |
| [React Query](#CGT-react-query) | useResultMutation/useResultQuery, MutationState, QueryCache-Setup | Bei jedem Datenzugriff aus einer Komponente |
| [Validierung](#CGT-validierung) | Backend setzt Domänenregeln durch; Ausnahme für offline-schreibfähige Bereiche | Bevor eine Eingabe oder Zustandsänderung geprüft wird |
| [Pure Functions & Separation](#CGT-pure-functions) | src/domain/ für Logik, src/services/ für API, Komponenten nur UI; Refs in Hooks (react-hooks/refs) | Beim Anlegen neuer Dateien oder Funktionen; wenn ein Hook Refs hält oder zurückgibt |
| [Test-Architektur](#CGT-test-architektur) | Teststrategie und HTTP-Mocking (MSW), DOM-Matcher | Bevor du entscheidest, auf welcher Ebene ein Verhalten getestet wird |
| [Test-Code](#CGT-test-code) | Was gilt, was ist gelockert (_unsafeUnwrap, as, try/catch in Tests OK) | Beim Schreiben von Frontend-Tests |

> **Voraussetzung:** Lies zuerst `docs/guidelines/coding-guideline-general.md` (KISS, Naming, Komplexität, übergreifende Paradigmen). Diese Datei beschreibt nur die TypeScript/React-spezifische Umsetzung.
> **UX/Interaction Design:** Bei jeder React-Komponente zusätzlich `docs/guidelines/coding-guideline-ux.md` lesen (Feedback, Fehlermeldungen, Terminologie, leere Zustände, destructive Actions).

<a id="CGT-verbotene-muster"></a>
## Verbotene Muster (Kurzreferenz)

| Verboten | Stattdessen |
|---|---|
| `let` für Objekte/Arrays die mutiert werden | `const` + neues Objekt |
| Rohe `string`/`number` für IDs in Domain-Code | Branded Types |
| `boolean`-Flags für Zustände (isLoading, hasError) | Discriminated Union `status` |
| `try/catch` für Validierungsfehler | `neverthrow` Result |
| `throw` für Domain-Fehler im Service-Layer | `return err(...)` / `ResultAsync` |
| `useQuery`/`useMutation` direkt | `useResultQuery` / `useResultMutation` |
| Direkter `state.status`-Zugriff in Komponenten | `matchState()` / `matchKind()` |
| API-Calls in Komponenten | `src/services/` |
| Domänen-Logik in Komponenten | `src/domain/` |
| `any` | `unknown` + Type Guard oder konkreter Typ |

---

<a id="CGT-immutability"></a>
## Immutability

- Objekte und Arrays immer als `readonly` / `as const` definieren.
- State-Updates immer als neue Objekte/Arrays zurückgeben (React erzwingt das ohnehin).
- Für komplexe State-Mutations: **Immer** `immer` (produce) oder strukturiertes Spreading nutzen.

```typescript
// Schlecht
item.name = 'Tomaten';
list.push(item);

// Gut
const updatedItem = { ...item, name: 'Tomaten' };
const updatedList = [...list, newItem];
```

**Bekannte Falle – verschachtelte readonly-Arrays.** `functional/prefer-immutable-types` stützt
sich auf `is-immutable-type`, und das unterscheidet verschachtelte `readonly X[]` nicht nach ihrem
Elementtyp: Alle teilen sich einen Cache-Eintrag. Mit dem prozessweiten Cache hing das Ergebnis
deshalb von der Reihenfolge ab, in der ESLint die Dateien prüft. Die Regel meldete sporadisch
„ReadonlyShallow“ an durchgehend `readonly` Code. Dieser Cache ist abgeschaltet
(Begründung in `Client/eslint.config.js`), die Ergebnisse sind damit stabil. Es bleibt die Umkehrung:
Hat ein benannter Typ mehrere readonly-Arrays, kann die Regel ein Array mit veränderlichem Element
übersehen. Beim Entwerfen solcher Typen deshalb das Element selbst durchgehend `readonly` schreiben,
statt sich auf die Regel zu verlassen.

---

<a id="CGT-branded-types"></a>
## Branded Types – kein "Primitive Obsession"

Alle `string`/`number`/`uuid`-Werte in Domänen-Modellen als Branded Types kapseln:

```typescript
// Value Object via Branded Type
type RecipeId = string & { readonly __brand: 'RecipeId' };
type IngredientName = string & { readonly __brand: 'IngredientName' };

// Brand-Vergabe beim Übergang API-Response -> Domänentyp. Prüft KEINE Regeln (ADR-S112-4).
const asRecipeId = (value: string): RecipeId => value as RecipeId;
```

**Der Brand ist nominal, die Factory validiert nicht (ADR-S112-4).** Sie vergibt den Brand und prüft keine Regeln – wo Regeln durchgesetzt werden, regelt der [Validierungs-Abschnitt](#CGT-validierung), nicht dieser hier. Zweck des Brands ist allein Typ-Unterscheidbarkeit: Er verhindert, dass gleichartige Strings in einer Signatur vertauscht werden (`restoreIngredient(id, name, baseUnit)`).

**Fehlertyp:** Prüft eine Factory ausnahmsweise doch Regeln (siehe [Validierungs-Abschnitt](#CGT-validierung)), gibt sie immer `Result<T, ValidationError>` zurück – **kein `Result<T, string>`**.
`ValidationError` ist in `src/types/validationError.ts` definiert:

```typescript
/** Validierungsfehler aus Domain-Factory-Functions und Service-Layer. */
export type ValidationError = { readonly message: string }
```

**Neuer Brand → in `Client/eslint.config.js` unter `settings.immutability.overrides` eintragen**
(Grund dort).

**Faustregel:** Wenn ein String-Parameter mehrere verschiedene Konzepte darstellen könnte (z.B. `id` für Rezept, Zutat und Vormerkung), braucht jedes Konzept einen eigenen Branded Type.

**Dependency Rule:** Factory Functions nehmen Domain-Typen oder Primitives (`string`, `number`) entgegen – niemals API-Response-Typen (DTOs) oder direkte Zugriffe auf `fetch`-Ergebnisse. Das Mapping API-Response → Primitives findet im Service-Layer (`src/services/`) statt.

---

<a id="CGT-discriminated-unions"></a>
## "Make Illegal States Unrepresentable" – Discriminated Unions

TypeScript ist hier stärker als C#. Nutze Discriminated Unions um unmögliche Zustände im Typsystem auszuschließen:

```typescript
// Schlecht: Boolean-Flag erlaubt inkonsistente Zustände
type Request = {
  isLoading: boolean;
  data: Recipe | null;   // Was bedeutet isLoading=false, data=null?
  error: string | null;
};

// Gut: Jeder Zustand ist eindeutig
type RequestState<T> =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error'; message: string };

// Exhaustive Pattern Matching
function render(state: RequestState<Recipe>) {
  switch (state.status) {
    case 'idle':    return <Placeholder />;
    case 'loading': return <Spinner />;
    case 'success': return <RecipeCard recipe={state.data} />;
    case 'error':   return <ErrorMessage message={state.message} />;
    // TypeScript prüft, ob alle Fälle abgedeckt sind
  }
}
```

---

<a id="CGT-rop"></a>
## Railway-Oriented Programming – `neverthrow`

Verwende die Bibliothek **`neverthrow`** für Fehlerbehandlung ohne Exceptions. Kein `try/catch` für Domänen- oder Validierungsfehler.

```typescript
import { ResultAsync } from 'neverthrow';
import type { ApiError } from '../types/apiError';

// Service gibt ResultAsync zurück statt zu werfen – Fehlertyp ist ein benannter Typ, nie string
export function createIngredient(ingredient: NewIngredient): ResultAsync<CreateIngredientResult, ApiError> {
  return ResultAsync.fromPromise(fetch('/api/ingredients', { /* … */ }), toUnexpectedError)
    .andThen((response) => toCreateIngredientResult(response, ingredient)); // Verkettung, analog .Bind() in C#
}

// Auswertung, analog .Match() in C# – beide Zweige sind Pflicht.
// In Komponenten läuft das über useResultMutation (siehe React Query unten), nicht direkt.
createIngredient({ name: asIngredientName(nameInput), baseUnit: asUnit(unitInput) }).match(
  (result) => { /* Erfolg */ },
  (error) => { /* error.kind: 'FieldErrors' | 'Unexpected' … */ },
);
```

Validiert wird dabei nicht – das Backend setzt die Regeln durch ([Validierung](#CGT-validierung)). Eine
Factory mit `Result<T, ValidationError>` gibt es nur in der dort beschriebenen Offline-Ausnahme.

**Exceptions** sind nur für echte technische Ausnahmezustände (Netzwerk-Ausfall, unerwarteter Server-Fehler mit 5xx) erlaubt – nicht für Validierungsfehler.

---

<a id="CGT-react-query"></a>
## React Query – useResultMutation / useResultQuery

React Query ausschließlich über zwei generische Wrapper nutzen (einmalig definiert in `src/hooks/`):

### Typen

```typescript
// src/types/mutationState.ts
export type MutationState<T, E> =
  | { status: 'idle' }
  | { status: 'pending' }
  | { status: 'success'; data: T }
  | { status: 'error'; error: E }
```

<a id="CGT-wrapper-mutation"></a>
### Wrapper: Mutation (POST/PUT/DELETE)

```typescript
// src/hooks/useResultMutation.ts
export function useResultMutation<TData, TError, TVariables>(
    fn: (variables: TVariables) => ResultAsync<TData, TError>
): [(variables: TVariables) => void, MutationState<TData, TError>] {

    const mutation = useMutation<Result<TData, TError>, Error, TVariables>({
        mutationFn: (vars) => fn(vars),  // Result<T,E> ist der Rückgabewert – kein throw für Domain-Fehler
        throwOnError: true,              // nur echte Ausnahmen (Netzwerk/5xx) → QueryCache.onError → Toast
    });

    const state: MutationState<TData, TError> = (() => {
        switch (mutation.status) {
            case 'idle':    return { status: 'idle' };
            case 'pending': return { status: 'pending' };
            case 'error':   return { status: 'idle' }; // Toast zentral angezeigt
            case 'success': return mutation.data.match(
                (value) => ({ status: 'success', data:  value } as const),
                (error) => ({ status: 'error',   error: error } as const),
            );
            default: {
                const _exhaustive: never = mutation.status;
                throw new Error(`Unhandled mutation status: ${_exhaustive}`);
            }
        }
    })();

    return [mutation.mutate, state];
}
```

**Warum kein `throw` für Domain-Fehler:** Ein `Err(domainError)` ist ein erwarteter Wert, keine Ausnahme. React Query bekommt ihn als normales resolved-Ergebnis; der Wrapper liest `mutation.data.isErr()` und baut daraus den `error`-State. Nur Netzwerkfehler/5xx werfen tatsächlich und landen im globalen Handler.

<a id="CGT-wrapper-query"></a>
### Wrapper: Query (GET)

```typescript
// src/hooks/useResultQuery.ts
export function useResultQuery<TData, TError>(
    key: readonly unknown[],
    fn: () => ResultAsync<TData, TError>
): MutationState<TData, TError> {  // gleicher State-Typ, kein mutate

    const query = useQuery<Result<TData, TError>, Error>({
        queryKey: key,
        queryFn: () => fn(),
        throwOnError: true,
    });

    switch (query.status) {
        case 'pending': return { status: 'pending' };
        case 'error':   return { status: 'idle' }; // Toast zentral angezeigt
        case 'success': return query.data.match(
            (value) => ({ status: 'success', data:  value } as const),
            (error) => ({ status: 'error',   error: error } as const),
        );
        default: {
            const _exhaustive: never = query.status;
            throw new Error(`Unhandled query status: ${_exhaustive}`);
        }
    }
}
```

<a id="CGT-match-helpers"></a>
### match()-Helpers

```typescript
// src/utils/match.ts

// Äußerer Zustand (idle / pending / success / error)
export function matchState<T, E, R>(
    state: MutationState<T, E>,
    cases: {
        idle:    ()           => R;
        pending: ()           => R;
        success: (data:  T)   => R;
        error:   (error: E)   => R;
    }
): R { /* switch auf state.status */ }

// Discriminated-Union-Fehler / Success-Sum-Types
export function matchKind<T extends { kind: string }, R>(
    value: T,
    cases: { [K in T['kind']]: (v: Extract<T, { kind: K }>) => R }
): R { return (cases as any)[value.kind](value); }
```

### Custom Hook: eine Zeile

```typescript
// src/hooks/ingredients/useSaveIngredient.ts
export const useSaveIngredient = () => useResultMutation(saveIngredient);
```

<a id="CGT-komponenten-beispiel"></a>
### Komponente: vollständiges Beispiel

```tsx
function CreateIngredientForm() {
    const [save, state] = useSaveIngredient();

    return matchState(state, {
        idle:    ()  => <button onClick={() => save({ name: '...' })}>Speichern</button>,
        pending: ()  => <Spinner />,
        success: (s) => <p>"{s.data.name}" gespeichert.</p>,
        error:   (s) => matchKind(s.error, {
            ActiveConflict:   (e) => <p>Bereits aktiv: {e.existing.name}</p>,
            ValidationErrors: (e) => <ul>{e.errors.map(m => <li>{m}</li>)}</ul>,
        }),
    });
}
```

**Pflicht:** Komponenten verwenden ausschließlich `matchState()`/`matchKind()` – kein direkter `state.status`-Zugriff (Review-Kriterium: direkter Zugriff = CRITICAL Finding).

**Erfolg als Render-Zustand vs. Seiteneffekt:** Der `success`-Zweig von `matchState` ist für **Render**-Erfolg (eine Erfolgsmeldung/-ansicht zeigen). Erfolg, der ein **Seiteneffekt** ist (Dialog schließen, Query invalidieren, navigieren), läuft über den **`onSuccess`-Callback** von `useResultMutation` – nicht über `matchState`, das sonst einen `useEffect` zum Auslösen des Effekts bräuchte. Beides koexistiert: `onSuccess` für den Effekt, `matchState`/`matchKind` für das, was gerendert wird (inkl. `error`-Zweig). Der `onSuccess`-Callback feuert ausschließlich im `Ok`-Pfad (der `Err`-Wert reist durch React Querys Success-Pfad und wird als beobachtbarer Fehlerzustand zurückgegeben).

<a id="CGT-querycache-setup"></a>
### QueryCache-Setup (App-Root, einmalig)

```typescript
// src/main.tsx
const queryClient = new QueryClient({
    queryCache:    new QueryCache({    onError: (e) => toast.error('Ein Fehler ist aufgetreten') }),
    mutationCache: new MutationCache({ onError: (e) => toast.error('Ein Fehler ist aufgetreten') }),
});
```

---

<a id="CGT-validierung"></a>
## Validierung – wo Regeln durchgesetzt werden

**Das Backend setzt Domänenregeln durch.** Das Frontend baut keine zweite Durchsetzung daneben: Es schickt die Zustandsänderung, wertet die Antwort aus und zeigt die Fehler feldbezogen an. Gemeint sind **Domänenregeln** (Pflichtfeld, Längen, Eindeutigkeit) – nicht die semantische Auszeichnung von Feldern: `required` an einem Eingabefeld gehört zur Barrierefreiheit und bleibt. Im bestehenden Code sichtbar an `formNoValidate` am Absende-Button (`IngredientsPage.tsx`), damit der Browser-Check die Server-Meldungen nicht verdeckt.

**Warum:** Eine Regel an zwei Stellen driftet. E2E schützt davor nur begrenzt – lockert das Backend eine Grenze (Max-Länge 30 → 40), während das Frontend weiter auf 30 prüft, erreicht der Request den Server nie; auffallen würde das nur einem Szenario, das genau das Band 31–40 ausübt.

**Eine Entscheidung des Clients über seinen eigenen Ablauf ist keine Durchsetzung** – etwa ob „Abbrechen" nachfragt, weil ein Feld nicht leer ist (`isBlank` in `src/domain/text.ts`). Sie lehnt keine Eingabe ab, sie wählt nur den nächsten Schritt in der UI. Muss sie dabei dieselbe Definition anwenden wie der Server (ADR-S135-1: „leer" nach der Normalisierung), liegt sie als reine Funktion in `src/domain/` und verweist auf die ADR, die die Definition festlegt.

<a id="CGT-offline-validierung"></a>
### Ausnahme: offline-schreibfähige Bereiche

Wo Zustandsänderungen entgegengenommen werden, **ohne dass das Backend erreichbar sein muss**, gibt es keinen Server, der ablehnen könnte. Eine erst beim Sync abgelehnte Änderung trifft den Nutzer Stunden später, wenn er sie nicht mehr korrigieren kann. Dort validiert das Frontend selbst.

Zwei Problemklassen, die **nicht** vermischt werden dürfen:

| Klasse | Beispiel | Zuständig |
|--------|----------|-----------|
| Nebenläufigkeits-Konflikt | Jemand löscht online, was hier offline geändert wird | ADR-S000-13 (Last-Write-Wins mit Nutzer-Transparenz) – **keine** Validierungsfrage |
| Invarianten-/Validierungsverstoß | Zwei Einträge gleichen Namens, Ad-hoc-Eintrag ohne Namen | lokal abfangen, soweit möglich |

**Grundlage der lokalen Prüfung** ist ein lokaler Cache der **aktiven** Daten (nichts soft-deleted). Reicht der Platz nicht, wird nur der benötigte Ausschnitt gehalten; reicht auch das nicht, ist die Regel lokal nicht prüfbar und es bleibt bei einer Sync-Fehlerbehandlung.

**Vollständigkeit ist nicht das Ziel.** Der lokal duplizierte Regelsatz darf Abkürzungen nehmen und komplexe Sonderfälle auslassen, solange diese keine erwartbaren Standardfälle sind.

> **Richtwerte – vorläufig, mit US-306 festzulegen, keine beschlossenen Grenzen:** Cache-Größe in der Größenordnung 100 MB; duplizierter Regelcode unter ~200 LOC. Beide Zahlen sind ungeprüfte Anhaltspunkte und ausdrücklich nicht als Gate zu zitieren.

---

<a id="CGT-pure-functions"></a>
## Pure Functions & Separation of Concerns

- **API-Calls** gehören in dedizierte Service-Dateien (`src/services/`), nicht in Komponenten.
- **Domänen-Logik** (Berechnungen, Transformationen) gehört in `src/domain/`, nicht in Komponenten.
  Regelprüfung gehört nicht dazu – die setzt das Backend durch, außer in der
  [Offline-Ausnahme](#CGT-offline-validierung). Eine Entscheidung des Clients über seinen eigenen Ablauf
  (etwa „ist ein Feld leer?") ist keine Regelprüfung und gehört dazu ([Validierung](#CGT-validierung)).
- **Komponenten** sind rein presentational: empfangen Props, rendern UI, delegieren Events.

```typescript
// src/domain/recipe.ts – Pure Domain Functions
export function calculateTotalCalories(
  ingredients: ReadonlyArray<RecipeIngredient>
): Calories { ... }

// src/services/recipesApi.ts – API-Calls
export function fetchRecipes(): ResultAsync<readonly Recipe[], ApiError> { ... }

// src/components/RecipeForm.tsx – nur UI
function RecipeForm({ onSubmit }: Props) {
  // Eingaben als Brand weiterreichen, prüfen tut der Server
  const submit = () => { onSubmit({ title: asRecipeTitle(titleInput) }) };
  // ...
}
```

<a id="CGT-refs-in-hooks"></a>
### Refs in Hooks: was der React-Compiler-Lint zulässt

`react-hooks/refs` meldet „Cannot access refs during render“ in zwei Fällen, die im Code nicht nach
Render-Zugriff aussehen. Erstens lehnt er Closures über `ref.current[i]` ab, die in einem `.map` je
Element entstehen, auch wenn sie über eine Hilfsfunktion gebaut werden. Ausweg ist, nur die Kandidaten
zu bilden, die gebraucht werden: Für den Fokus etwa genügt das erste Feld mit Meldung, nicht eine
Closure je Feld. Zweitens akzeptiert er ein Hook-Rückgabeobjekt, das Refs trägt, nur memoisiert
(`useMemo`). Beispiel für beides: `src/hooks/useRecipeFieldMessages.ts`.

---

<a id="CGT-test-architektur"></a>
## Test-Architektur – Teststrategie und HTTP-Mocking

<a id="CGT-testbare-oberflaeche"></a>
### Testbare Oberfläche: Komponenten, nicht Service-Funktionen

Die testbare Oberfläche im Frontend ist die **gerenderte Komponente** – analog zum Backend, das nur über HTTP-Endpoints getestet wird. Service-Funktionen (`fetchIngredients`, etc.) sind Implementierungsdetails und werden durch die Komponente abgedeckt, **nicht direkt getestet**.

```
✓  IngredientsPage rendert → useQuery → fetchIngredients → fetch('/api/ingredients') → MSW
✗  fetchIngredients direkt importieren und mit fetch-Mock testen
```

Konsequenz: Kein separater `*.test.ts` für Service-Dateien. Wenn Stryker NoCoverage für eine Service-Funktion meldet, ist das Signal, dass der Komponenten-Test noch keinen echten HTTP-Call auslöst – nicht, dass ein neuer Unit-Test fehlt.

**Ausnahme – nicht-UI-beobachtbare Transport-/Protokoll-Mechanik (ADR-S041-5-Addendum, ADR-S084-3):** Verhält sich eine Service-Schicht auf der gerenderten Komponente **nachweislich identisch** (z.B. HTTP-Conditional-Requests: 200 und 304 erzeugen denselben gerenderten Output), ist sie über die Komponente nicht killbar. Dann wird sie auf der obersten beobachtbaren Schicht getestet – der Service-Client-/HTTP-Boundary via MSW (gesendete Header, 304-Verarbeitung). Ein separater Service-`*.test.ts` ist hier korrekt, sofern er weiterhin nur den HTTP-Kontrakt prüft (kein `vi.mock`). Beispiel: `conditionalGet.test.ts`.

<a id="CGT-msw"></a>
### HTTP-Mocking: ausschließlich MSW

**Einzige erlaubte Mocking-Strategie für HTTP-Calls: MSW (`msw/node`).**

```typescript
// ✓ Korrekt – testet HTTP-Kontrakt, unabhängig von der Implementierung
server.use(http.get('/api/ingredients', () => HttpResponse.json([])))

// ✗ Verboten – koppelt Test an Implementierungsdetail
vi.mock('../services/ingredientsApi')
vi.stubGlobal('fetch', vi.fn().mockResolvedValue(...))
```

`vi.mock` auf Service-Modulen ist ein Antipattern: Es testet ob `fetchIngredients` aufgerufen wird, nicht ob `GET /api/ingredients` korrekt funktioniert. Beim Wechsel von `fetch` auf `axios` bricht der Test obwohl das Verhalten identisch ist.

**Setup:** `src/mocks/server.ts` + `src/test/setup.ts` (MSW-Server wird global für alle Tests gestartet, mit `onUnhandledRequest: 'error'`).

<a id="CGT-vi-mock"></a>
### vi.mock – wann erlaubt?

`vi.mock` ist für HTTP-kommunizierende Module verboten. Für reine Utility-Funktionen (kein HTTP, keine Side Effects) ist es unnötig – pure Functions können direkt aufgerufen werden.

<a id="CGT-dom-matcher"></a>
### DOM-Matcher & Nutzerinteraktion

- **jest-dom-Matcher statt Casts:** `expect(el).toHaveValue('')`, `.toBeInTheDocument()`, `.toBeDisabled()` etc. – nicht `(el as HTMLInputElement).value`. Liefert bei Fehlschlag das Element samt Ist-Wert statt eines nackten Primitiv-Diffs. Registriert global via `import '@testing-library/jest-dom/vitest'` in `src/test/setup.ts`; die Typen hängen an `tsconfig.app.json` → `types` (nötig, weil `src/test` aus dem TS-Programm excluded ist und die Augmentation sonst nicht greift).
- **`user-event` für Eingaben (Pflicht):** `await user.type(field, 'Tomate')` statt `fireEvent.change(...)` – simuliert echte Event-Sequenzen (zeichenweise) und deckt Bugs in Eingabe-Handlern auf, die `fireEvent` durch Direkt-Setzen des Werts durchwinkt.
- **Klicks: `fireEvent.click` ist der Default.** Es erzeugt schnelle, deterministische Assertion-Kills im Mutation-Test. `user.click` durchläuft die volle Pointer-Sequenz und hängt bei Mutanten, die ein Modal offen lassen, bis in Strykers Timeout (gemessen: ~2× Laufzeit, Kills via Timeout statt Assertion) – ohne dort Mehrwert, wenn der Test das Schließen ohnehin per Assertion prüft.
  - **Wann `user.click` gezielt einsetzen:** nur wenn der *Prüfgegenstand* ist, dass eine Interaktion **nicht** möglich sein darf, weil ein Vorfahr `pointer-events: none` trägt (z.B. blockierter Modal-Hintergrund). Verifiziert (jsdom): das ist der **einzige** Fall, in dem `user.click` einen Regress fängt, den `fireEvent.click` maskiert.
  - **Kein Differentiator:** `disabled` (beide feuern onClick nicht → mit `toBeDisabled()` prüfen, nicht per Klick) und **geometrische Überdeckung** (Toast/Spinner/Overlay liegt sichtbar über dem Button – jsdom rechnet kein Layout, fängt **keiner**). Solche Verdeckungen gehören in den **Playwright-E2E** (echter Browser mit Layout/Hit-Testing).
- **Zustandsübergänge explizit per Assertion absichern (Pflicht-Komplement zum `fireEvent.click`-Default):** Hängt eine Folge-Interaktion davon ab, dass ein vorheriger UI-Übergang abgeschlossen ist (Dialog/Overlay geschlossen, Element entfernt oder aktiviert), prüfe diesen Übergang **selbst per Assertion** – `fireEvent.click` verlässt sich nicht darauf und würde einen Regress, der den Übergang unterlässt, sonst maskieren. Beispiel: nach dem Schließen eines Dialogs **vor** der nächsten Aktion `await waitFor(() => { expect(screen.queryByRole('dialog')).not.toBeInTheDocument() })` (bzw. `queryByLabelText('…')` für ein konkretes Feld). Das ersetzt die Actionability-Prüfung, die `user.click` automatisch mitbrächte, durch eine explizite, schnelle und deterministische Assertion.
- **Fehlerzustand eines Feldes über `aria-invalid` prüfen, nicht mit `toBeInvalid()`.** jest-dom wertet `toBeInvalid()`/`toBeValid()` aus `aria-invalid` **oder** der nativen Constraint-Validierung (`checkValidity()`). Ein leeres `required`-Feld ist damit immer „invalid" – die Assertion bleibt grün, auch wenn der Fehlerzustand fehlt. Stattdessen `expect(field).toHaveAttribute('aria-invalid', 'true')` bzw. `'false'`.
- **Hintergrund-Elemente bei offenem Dialog: versteckte explizit einschließen.** Ein MUI-`Dialog` im `open`-Zustand setzt `aria-hidden` auf den restlichen DOM-Baum; rollenbasierte Queries (`getByRole`/`queryByRole`) ignorieren versteckte Elemente per Default und finden Hintergrund-Inhalt dann **scheinbar grundlos** nicht. Müssen bei offenem Dialog/Overlay Hintergrund-Elemente über ihre Rolle abgefragt werden, `{ hidden: true }` setzen, z.B. `screen.getByRole('listitem', { hidden: true })`. (Pendant für E2E: `docs/process/e2e-testing.md`.)
- **Negativ-/„passiert-nicht"-Assertions faithful absichern (Vakuitäts-Falle).** Ein Test, der prüft, dass etwas **nicht** passiert (Dialog schließt *nicht*, Aktion bleibt gesperrt), kann **grün sein, obwohl der Guard fehlt/kaputt ist** – ein vakuöser Pass, der falsche Sicherheit gibt (Negativ-Assertionen passen bereits, wenn gar nichts verdrahtet ist). Zwei Auslöser + Gegenmittel: (1) **Kein echtes RED bei retroaktivem/emergentem Verhalten** – existiert der Guard beim Testschreiben schon (nachträgliches Spezifizieren vorhandenen Verhaltens), gibt es keine RED-Phase, die die Vakuität aufdeckt → den Guard **temporär entfernen** und bestätigen, dass der Test **rot** wird (Faithfulness-Check), dann wiederherstellen. (2) **RED-first nur mit Prüfung des richtigen Grundes** – ist ein neuer Test beim ersten Lauf grün, obwohl er rot sein müsste, ist er vakuös (nicht „schon implementiert"). MUI-Dialog-Gotchas, die konkret Vakuität erzeugen: **Escape** aus einem Element *im* Modal feuern (fällt der Fokus vom deaktivierten Button auf `<body>`, erreicht Escape den MUI-Handler nie → Test grün ohne Guard); **Backdrop-Klick** braucht `fireEvent.mouseDown(container)` *vor* `fireEvent.click` (MUI erkennt Backdrop zweistufig – `click` allein lässt die interne Ref leer); eine **„noch offen"-Assertion** braucht ein **Settle-Fenster > MUI-Exit-Transition (~225 ms)** davor, sonst sieht sie den Dialog während einer *echten* Schließ-Transition fälschlich noch im DOM.

---

<a id="CGT-test-code"></a>
## Test-Code – Pragmatische Regeln

Diese Richtlinie gilt für Test-Code mit den folgenden Abschwächungen:

**Anwenden:**
- Branded Types auch in Tests verwenden (sofern verfügbar) – keine nackten Strings für IDs
- Testdaten, die mehrere Tests teilen (Modul- oder `describe`-Ebene), durchgehend unveränderlich typisieren (`as const`, `readonly`, Builder mit readonly-Rückgabetyp): Ein Test, der sie verändert, verändert sie für alle folgenden. Auf Modulebene meldet `functional/prefer-immutable-types` einen veränderlichen Typ, mit Lücken – `describe`-Ebene, per Spread aus `readonly`-Feldern kopierte Objekte (die Regel hält sie für unveränderlich, TypeScript nicht), verschachtelte readonly-Arrays ([Immutability](#CGT-immutability), „Bekannte Falle"). Begründung und Konfiguration: Test-Override in `Client/eslint.config.js`.
- Discriminated Unions für erwartete Zustände (z.B. `expect(result.status).toBe('success')`)

**Explizit lockern:**
- Factory Functions dürfen in Tests mit `.unwrap()` oder `._unsafeUnwrap()` aufgerufen werden, wenn der Wert bekannt gültig ist
- `as` Type Assertions sind in Tests für bekannte Mock-Daten erlaubt
- `try/catch` ist in Tests erlaubt – Vitest/Jest-Assertions werfen Exceptions, das ist gewollt
- `let` und Mutation sind im Test und in Setup-Funktionen erlaubt (`functional/no-let`, `functional/immutable-data` für Testdateien und die Testhelfer unter `src/test/` aus): MSW-Handler-Zustand, Capture-Objekte, Deferreds

```typescript
// Test-Beispiel – Brands auch in Testdaten; die Vergabe ist nominal, nichts zu entpacken
const name = asIngredientName('Tomaten');
// Nur eine validierende Factory (Offline-Ausnahme) liefert ein Result – dort ist
// ._unsafeUnwrap() in Tests OK, weil der Wert bekannt gültig ist
```

<a id="CGT-given-when-then"></a>
### Given/When/Then-Struktur in Tests (Pflicht)

Jeder neue Test muss durch `// Given`, `// When`, `// Then`-Kommentare gegliedert sein. Die Kommentare helfen beim Review, jede Assertion dem passenden Akzeptanzkriterium des Gherkin-Szenarios zuzuordnen.

```typescript
it('zeigt Zutaten-Liste an', async () => {
  // Given
  server.use(http.get('/api/ingredients', () => HttpResponse.json([
    { id: '1', name: 'Tomaten', baseUnit: 'kg' },
  ])));

  // When
  render(<IngredientsPage />);

  // Then
  expect(await screen.findByText('Tomaten')).toBeInTheDocument();
});
```

<a id="CGT-full-state-assertions"></a>
### Full-State-Assertions

Bei `toEqual`- und `toMatchObject`-Aufrufen müssen alle verglichenen Properties durch ein Akzeptanzkriterium des Szenarios gedeckt sein.

- `toMatchObject` (Teilabgleich) ist erlaubt, muss aber mit einem Kommentar begründet werden, warum Properties weggelassen wurden.
- Unchecked Properties ohne Begründung sind ein Gold-Plating-Signal: Sie deuten auf Produktionscode hin, der nicht durch ein Szenario gefordert ist.

```typescript
// ✓ Korrekt – alle Properties durch AKs gedeckt
expect(result).toEqual({ id: '1', name: 'Tomaten', baseUnit: 'kg' });

// ✓ Erlaubt mit Begründung
expect(result).toMatchObject({ name: 'Tomaten' });
// id und baseUnit werden in separaten Assertions geprüft

// ✗ Ohne Begründung – Gold-Plating-Signal
expect(result).toMatchObject({ name: 'Tomaten' });
```

<a id="CGT-stryker-survivor-default"></a>
### Stryker-Survivor: `= []` Default-Wert in useQuery

Ein `?? []`-Default (z.B. `data ?? []`) erzeugt einen Stryker-Survivor, weil MSW in Tests immer Daten liefert und der Default nie aktiv ist. Dieser Survivor darf supprimiert werden, solange kein Szenario den Ladezustand fordert (ADR-S136-2); die Begründung nennt die ADR:

**Syntax (StrykerJS):** Das Direktiv muss `next-line` (mit Bindestrich) heißen und in **einer** Kommentarzeile stehen, **unmittelbar** über der betroffenen Zeile (Regex: `Stryker (disable|restore)(?: (next-line))? <Mutatoren>(?::<Reason>)?`). Mehrzeilige Begründung also **über** das Direktiv setzen, nicht dazwischen:

```typescript
// data ist während Tests nie undefined (MSW liefert immer); Default [] nie aktiv.
// Entfällt wenn Loading-State-Szenario implementiert ist.
// Stryker disable next-line ArrayDeclaration: Default [] nie aktiv (s. o.; ADR-S136-2)
const items = data ?? [];
```

<a id="CGT-stryker-survivor-classname"></a>
### Stryker-Survivor: CSS-className-Strings

String-Literale in `className`-Props erzeugen Stryker-StringLiteral-Mutanten, die kein Test killt, weil Tests nicht auf CSS-Klassen assertieren. Diese dürfen supprimiert werden (ADR-S136-2); die Begründung nennt die ADR:

```typescript
// Stryker disable next-line StringLiteral: CSS-only, kein Verhalten (ADR-S136-2)
<div className="flex gap-4">
```

**Ausnahme:** Bedingte Klassen (`condition ? 'a' : 'b'`) müssen durch einen Test gedeckt sein – die Bedingung hat Verhalten und ist kein reines CSS-Detail.

**Suppression in JSX:** Ein `// Stryker disable next-line …` in einem JSX-Kommentar (`{/* … */}`) wirkt nicht – der Mutant überlebt trotzdem. Das betroffene Element in eine Variable auslagern und den Kommentar über deren Zeile setzen (Beispiel: `messageElement` in `CreateRecipePage.tsx`, ADR-S144-3).

