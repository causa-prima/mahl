import type { On } from 'claude-code'
import { expect, mock, test } from 'claude-code/testing'
import type { Engine, MockClock } from 'claude-code/testing'

const UEBERBLICK = {
  aufgabe: 'Retro-Auslöser: 15/15 Defekte, 3/15 Sessions  [RETRO FÄLLIG]',
  weg: 'Session mit Skill `kaizen` beginnen.',
  phase: 'SKELETON 🔄',
  story: 'US-602 (Rezept-Erfassung)',
  lauf: '`run-9` „Anlegen·Validierung Titel und Anweisung" (Full-Stack)',
  befunde: [] as string[],
  vorlagen: [] as string[],
  danach: ['Nächster Lauf: fällig'],
  stand: ['Retro-Auslöser: 11/15 Defekte', 'OBS-Drain: Backlog 29 drainbar'],
}
const BAND = {
  plugin: 'naechste-aufgabe',
  component: 'AbovePrompt',
  props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 20, bodyColumns: 120,
           scroll: { offset: 0, bodyRows: 20 }, view: {} },
} as const
const START = { cwd: '/repo', surface: 'terminal', isInteractive: true } as const

type Lauf = { argv?: readonly string[], cwd?: string }

// Steht für die Engine: die Agenda antwortet mit `stdout` (oder scheitert mit `exitCode`).
// Gibt die Uhr zurück – der Agenda-Lauf startet über `$.clock.after`, erst `settle` lässt ihn laufen.
// `settingsHooks` steht für die SessionStart-Hooks aus `.claude/settings.json`, die unter
// `classic.SessionStart` laufen – einer davon baut die Agenda.
function engine(on: On, laeufe: Lauf[], stdout: string, exitCode = 0,
                settingsHooks: () => Promise<void> = async () => {}): MockClock {
  const uhr = mock.clock(on)
  on('session.start', (_$, e) => ({ cwd: e.cwd }))
  on('session.root', async () => ({ value: '/repo' }))
  on('process.run', async (_$, e) => {
    laeufe.push({ argv: e.argv, cwd: e.init?.cwd })
    return { value: { exitCode, stdout, stderr: exitCode === 0 ? '' : 'Traceback: kaputt',
                      isStdoutTruncated: false, isStderrTruncated: false } }
  })
  on('prompt.submit', (_$, e) => ({ text: e.text }))
  on('classic.SessionStart', async () => { await settingsHooks(); return {} })
  // Was die Engine selbst über dem Prompt zeichnet – sichtbar, wenn die Mod das Band abgibt.
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)
    return <Text>{ENGINE_BAND}</Text>
  })
  return uhr
}
const ENGINE_BAND = 'Band der Engine'

async function texte($: Engine, surface: 'terminal' | 'desktop') {
  const band = await $.ui.mount({ ...BAND, surface })
  const gefunden = await band.findAll({ type: 'Text' })
  await band.unmount()
  return gefunden.map(t => t.text)
}

test('zeigt nach dem Start Aufgabe mit Weg, Story und Lauf und die übrigen Punkte', async ($, on) => {
  const laeufe: Lauf[] = []
  const uhr = engine(on, laeufe, JSON.stringify(UEBERBLICK))

  await $.session.start(START)
  await uhr.settle()

  expect(laeufe).toEqual([{ argv: ['python3', '-m', 'prozesscode.session-agenda', '--ueberblick'],
                            cwd: '/repo' }])
  for (const surface of ['terminal', 'desktop'] as const) {
    const t = (await texte($, surface)).join('\n')
    expect(t).toContain('Als Nächstes:')
    expect(t).toContain('Retro-Auslöser: 15/15 Defekte, 3/15 Sessions  [RETRO FÄLLIG] → Session mit Skill `kaizen` beginnen.')
    expect(t).toContain('Story US-602 (Rezept-Erfassung) · nächster Lauf `run-9` „Anlegen·Validierung Titel und Anweisung" (Full-Stack)')
    // Die Einzeiler, nicht die Modulnamen – `ordinale` sagt dem User nichts.
    expect(t).toContain('Danach fällig: Nächster Lauf: fällig')
    expect(t).toContain('Stand: Retro-Auslöser: 11/15 Defekte · OBS-Drain: Backlog 29 drainbar')
    expect(t).not.toContain('Befund')
  }
})

test('Befund und Vorlage stehen vor dem Fälligen, der Stand zuletzt', async ($, on) => {
  const befund = 'Gliederungsnummern: 1 Fundstelle(n)'
  const vorlage = 'Technische Schuld: 1 fällig geworden'
  const uhr = engine(on, [], JSON.stringify({ ...UEBERBLICK, befunde: [befund], vorlagen: [vorlage] }))
  await $.session.start(START)
  await uhr.settle()

  const t = await texte($, 'terminal')
  const zeile = (teil: string) => t.findIndex(z => z.includes(teil))
  expect(t[zeile(befund)]).toBe(`Befund – Prüfung umgangen oder aus: ${befund}`)
  expect(t[zeile(vorlage)]).toBe(`Zu entscheiden: ${vorlage}`)
  expect(zeile(befund)).toBeLessThan(zeile(vorlage))
  expect(zeile(vorlage)).toBeLessThan(zeile('Danach fällig:'))
  expect(zeile('Danach fällig:')).toBeLessThan(zeile('Stand:'))
})

test('verschwindet mit dem ersten Prompt', async ($, on) => {
  const uhr = engine(on, [], JSON.stringify(UEBERBLICK))
  await $.session.start(START)
  await uhr.settle()

  expect(await texte($, 'terminal')).not.toEqual([ENGINE_BAND])  // Gegenprobe: vorher zeigt die Mod
  await $.prompt.submit({ text: 'mach weiter', wait: false, origin: { kind: 'composer' } })

  expect(await texte($, 'terminal')).toEqual([ENGINE_BAND])
})

test('erscheint nach /clear wieder – dort feuert nur der Settings-Hook SessionStart', async ($, on) => {
  const laeufe: Lauf[] = []
  const uhr = engine(on, laeufe, JSON.stringify(UEBERBLICK))
  await $.session.start(START)
  await uhr.settle()
  await $.prompt.submit({ text: 'mach weiter', wait: false, origin: { kind: 'composer' } })
  await $.prompt.submit({ text: '/clear', wait: false, origin: { kind: 'composer' } })
  expect(await texte($, 'terminal')).toEqual([ENGINE_BAND])  // Gegenprobe: vor dem Hook ist es aus

  await $.classic.SessionStart({ source: 'clear' })
  await uhr.settle()

  expect(laeufe).toHaveLength(2)
  expect((await texte($, 'terminal')).join('\n')).toContain('Als Nächstes:')
})

test('nach /clear wartet das Band nicht auf die Settings-Hooks', async ($, on) => {
  // Mit `await next(e)` vor dem Zeigen käme das Band erst nach den Settings-Hooks, und dann
  // begänne erst das Lesen der Agenda.
  let freigeben = () => {}
  const laufen = new Promise<void>(r => { freigeben = r })
  const uhr = engine(on, [], JSON.stringify(UEBERBLICK), 0, () => laufen)
  await $.session.start(START)
  await uhr.settle()
  await $.prompt.submit({ text: 'mach weiter', wait: false, origin: { kind: 'composer' } })

  const sessionStart = $.classic.SessionStart({ source: 'clear' })
  await uhr.settle()

  expect((await texte($, 'terminal')).join('\n')).toContain('Als Nächstes:')
  freigeben()
  await sessionStart
})

test('nach einer Zusammenfassung bleibt es aus – die Session läuft weiter', async ($, on) => {
  const laeufe: Lauf[] = []
  const uhr = engine(on, laeufe, JSON.stringify(UEBERBLICK))
  await $.session.start(START)
  await uhr.settle()
  await $.prompt.submit({ text: 'mach weiter', wait: false, origin: { kind: 'composer' } })

  await $.classic.SessionStart({ source: 'compact' })
  await uhr.settle()

  expect(laeufe).toHaveLength(1)
  expect(await texte($, 'terminal')).toEqual([ENGINE_BAND])
})

test('ohne erzwungene Aufgabe sagt es das, statt leer zu bleiben', async ($, on) => {
  const uhr = engine(on, [], JSON.stringify({ ...UEBERBLICK, aufgabe: null, weg: null, danach: [], stand: [] }))
  await $.session.start(START)
  await uhr.settle()

  const t = (await texte($, 'terminal')).join('\n')
  expect(t).toContain('keine Aufgabe erzwungen')
  expect(t).not.toContain('Danach fällig')
  expect(t).not.toContain('Stand:')
})

test('scheitert die Agenda, nennt das Band Grund und Befehl zum Nachsehen', async ($, on) => {
  const uhr = engine(on, [], '', 1)
  await $.session.start(START)
  await uhr.settle()

  const t = (await texte($, 'terminal')).join('\n')
  expect(t).toContain('Session-Agenda nicht lesbar – Exit 1: Traceback: kaputt')
  expect(t).toContain('python3 -m prozesscode.session-agenda --ueberblick')
})

test('ohne Person am Prompt (claude -p) liest es die Agenda gar nicht', async ($, on) => {
  const laeufe: Lauf[] = []
  const uhr = engine(on, laeufe, JSON.stringify(UEBERBLICK))
  await $.session.start({ ...START, isInteractive: false })
  await uhr.settle()

  expect(laeufe).toEqual([])
  expect(await texte($, 'terminal')).toEqual([ENGINE_BAND])
})
