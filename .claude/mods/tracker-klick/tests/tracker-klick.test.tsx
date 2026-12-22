import type { On } from 'claude-code'
import { expect, test } from 'claude-code/testing'

const ANTWORT = { plugin: 'tracker-klick', surface: 'terminal', component: 'AssistantMessage' } as const
const PANE = {
  plugin: 'tracker-klick', surface: 'terminal', component: 'Pane', requestId: 'tracker-eintrag',
  props: { title: 'x', isFocused: false, bodyColumns: 60, placement: 'dock',
           scroll: { offset: 0, bodyRows: 20 }, view: {} },
} as const
const URL = 'https://tracker.invalid/'

// Steht für die Engine: zeichnet eine Antwort selbst als „engine", führt Befehle aus, öffnet Panes.
function engine(on: On, befehle: (readonly string[])[], panes: string[], exitCode = 0) {
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)
    return <Text>engine</Text>
  })
  on('ui.open', (_$, e) => { panes.push(e.id); return { value: { isPlaced: true } } })
  on('session.root', async () => ({ value: '/repo' }))
  on('process.run', async (_$, e) => {
    befehle.push(e.argv)
    return { value: { exitCode, stdout: exitCode === 0 ? `${e.argv.at(-1)} Volltext, siehe US-303` : '',
                      stderr: exitCode === 0 ? '' : 'Nicht gefunden: X',
                      isStdoutTruncated: false, isStderrTruncated: false } }
  })
}

test('Klick auf eine nackte ID öffnet den Pane mit dem Volltext', async ($, on) => {
  const befehle: (readonly string[])[] = []
  const panes: string[] = []
  engine(on, befehle, panes)
  const antwort = await $.ui.mount({ ...ANTWORT, props: { text: 'Siehe CM-S116-1.', isFirstOfReply: true } })

  await antwort.press({ key: 'antwort', link: { href: `${URL}CM-S116-1` } })

  expect(panes).toEqual(['tracker-eintrag'])
  expect(befehle).toEqual([['python3', '-m', 'prozesscode.eintrag-anzeige', 'CM-S116-1']])
  const pane = await $.ui.mount(PANE)
  expect((await pane.find({ type: 'Markdown' }))?.text).toBe(`CM-S116-1 Volltext, siehe [\`US-303\`](${URL}US-303)`)
  await pane.unmount()
  await antwort.unmount()
})

test('eine ID mit ergänztem Titel wird samt Titel zum Link, Code bleibt Code', async ($, on) => {
  engine(on, [], [])
  const text = 'A `LL-S166-5 «Vier [x] Tests»` und `git show LL-S166-5`\n```\nTD-S089-1\n```\nOQ-S094-1'
  const antwort = await $.ui.mount({ ...ANTWORT, props: { text, isFirstOfReply: false } })

  expect((await antwort.find({ type: 'Markdown' }))?.text).toBe(
    `A [\`LL-S166-5 «Vier [x] Tests»\`](${URL}LL-S166-5) und \`git show LL-S166-5\`\n`
    + `\`\`\`\nTD-S089-1\n\`\`\`\n[\`OQ-S094-1\`](${URL}OQ-S094-1)`)
  await antwort.unmount()
})

test('eine Antwort ohne ID zeichnet weiter die Engine', async ($, on) => {
  engine(on, [], [])
  const antwort = await $.ui.mount({ ...ANTWORT, props: { text: 'Fertig.', isFirstOfReply: true } })

  expect((await antwort.find({ type: 'Text' }))?.text).toBe('engine')
  await antwort.unmount()
})

test('ein nicht lesbarer Eintrag sagt, warum', async ($, on) => {
  engine(on, [], [], 1)
  const antwort = await $.ui.mount({ ...ANTWORT, props: { text: 'OBS-S160-1', isFirstOfReply: true } })

  await antwort.press({ key: 'antwort', link: { href: `${URL}OBS-S160-1` } })

  const pane = await $.ui.mount(PANE)
  expect((await pane.find({ type: 'Text', text: /Nicht lesbar/ }))?.text).toBe('Nicht lesbar: Nicht gefunden: X')
  await pane.unmount()
  await antwort.unmount()
})

test('ein Verweis auf einen Doku-Abschnitt wird klickbar, andere Links bleiben', async ($, on) => {
  engine(on, [], [])
  const text = 'Siehe [„Regeln"](principles.md#KPI-kommunikation), [Web](https://a.de/x#AB-c), [Datei](x.md)\n'
    + 'und [ein\nUmbruch](../a/b.md#DEV-werkzeuge), ADR-S041-1-SUP'
  const antwort = await $.ui.mount({ ...ANTWORT, props: { text, isFirstOfReply: true } })

  expect((await antwort.find({ type: 'Markdown' }))?.text).toBe(
    `Siehe [„Regeln"](${URL}KPI-kommunikation), [Web](https://a.de/x#AB-c), [Datei](x.md)\n`
    + `und [ein\nUmbruch](${URL}DEV-werkzeuge), [\`ADR-S041-1-SUP\`](${URL}ADR-S041-1-SUP)`)
  await antwort.unmount()
})

test('ein Klick im Pane wechselt den Eintrag, „Zurück" führt zum vorigen', async ($, on) => {
  const befehle: (readonly string[])[] = []
  engine(on, befehle, [])
  const antwort = await $.ui.mount({ ...ANTWORT, props: { text: 'CM-S116-1', isFirstOfReply: true } })
  await antwort.press({ key: 'antwort', link: { href: `${URL}CM-S116-1` } })
  const pane = await $.ui.mount(PANE)
  expect(await pane.find({ type: 'Button' })).toBe(undefined)

  await pane.press({ key: 'inhalt', link: { href: `${URL}US-303` } })
  expect((await pane.find({ type: 'Markdown' }))?.text).toBe('US-303 Volltext, siehe US-303')

  await pane.press({ key: 'zurueck' })
  expect((await pane.find({ type: 'Markdown' }))?.text).toContain('CM-S116-1 Volltext')
  expect(await pane.find({ type: 'Button' })).toBe(undefined)
  expect(befehle.map(b => b.at(-1))).toEqual(['CM-S116-1', 'US-303', 'CM-S116-1'])
  await pane.unmount()
  await antwort.unmount()
})
