// Macht Tracker-IDs, Stories und Verweise auf Doku-Abschnitte klickbar – in Antworten und im Pane.
// Ein Klick zeigt den ganzen Eintrag im Pane.
//
// Zeichnet eine Antwort nur dann selbst, wenn sie ein solches Ziel enthält – alle anderen bleiben
// bei der Darstellung von Claude Code. Der Klick braucht das Vollbild-Terminal: Nur dort meldet
// die Oberfläche Klicks auf Links an den Mod (`onLinkPress`).
import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Eintrag } from '../types'

const PANE = 'tracker-eintrag'
const eintrag = atom({ plugin: 'tracker-klick', key: 'eintrag' } as const, { art: 'leer' } as Eintrag)
// Die im Pane verlassenen Einträge, für „Zurück".
const verlauf = atom({ plugin: 'tracker-klick', key: 'verlauf' } as const, [] as string[])

// Markdown zeichnet nur http(s)- und file-Adressen als Link. `.invalid` ist für solche Platzhalter
// reserviert: Ein Strg-Klick öffnet den Browser, landet aber sicher auf keiner fremden Seite.
const BASIS = 'https://tracker.invalid/'

const ID = '(?:(?:OBS|LL|CM|TD|OQ)-S\\d{3}-\\d+|ADR-S\\d{3}-\\d+(?:-(?:DEP|SUP))?|US-\\d{3})'
const ANKER = '[A-Z0-9]{2,4}-[a-z][a-z0-9-]*'
// Reihenfolge = Vorrang: ID mit ergänztem Titel (Inline-Code aus zeige-tracker-titel), übriger
// Inline-Code (bleibt), vorhandener Markdown-Link (führt er auf einen Doku-Anker, zeigt ihn der
// Pane; `]` allein: der Linktext begann in der Zeile davor), nackte ID.
const STELLE = new RegExp(
  '(`+) ?(' + ID + ') «.+?» ?\\1(?!`)' + '|(`+)[^`].*?\\3(?!`)' + '|(\\[[^\\]]*\\]|\\])\\(([^)]*)\\)'
  + '|\\b(' + ID + ')\\b', 'g')
const DOKU = new RegExp('^(?!https?:)[^#]*#(' + ANKER + ')$')
const ZAUN = /^\s*(```|~~~)/

// Der Linktext bleibt Inline-Code: So behält die ID die Farbe, die sie ohne den Mod hätte.
const link = (code: string, id: string): string => `[${code}](${BASIS}${id})`

/** Macht IDs und Verweise auf Doku-Abschnitte zu Links; `ziele` sind die IDs und Anker darin.
 * `selbst` ist der Eintrag, dessen Text das ist: Er verlinkt nicht auf sich. */
export function verlinke(text: string, selbst?: string): { text: string, ziele: string[] } {
  const ziele = new Set<string>()
  let zaun: string | null = null
  const zeilen = text.split('\n').map(zeile => {
    const z = ZAUN.exec(zeile)?.[1]
    if (z !== undefined && (zaun === null || zaun === z)) {
      zaun = zaun === null ? z : null
      return zeile
    }
    if (zaun !== null) return zeile
    return zeile.replace(STELLE, (alles, _z1, idMitTitel, _z2, linktext, adresse, nackt) => {
      const anker = adresse === undefined ? undefined : DOKU.exec(adresse)?.[1]
      const ziel = idMitTitel ?? nackt ?? anker
      if (ziel === undefined || ziel === selbst) return alles
      ziele.add(ziel)
      if (anker !== undefined) return `${linktext}(${BASIS}${anker})`
      return link(idMitTitel === undefined ? `\`${ziel}\`` : alles, ziel)
    })
  })
  return { text: zeilen.join('\n'), ziele: [...ziele] }
}

// Fundorte und Titel kennt das Werkzeug im Repo, nicht der Mod.
async function lies($: EngineInterface, id: string): Promise<Eintrag> {
  try {
    const lauf = await $.process.run(['python3', '-m', 'prozesscode.eintrag-anzeige', id],
                                     { cwd: await $.session.root(), timeoutMs: 20000 })
    return lauf.exitCode === 0
      ? { art: 'da', id, text: lauf.stdout.trim() }
      : { art: 'kaputt', id, grund: (lauf.stderr || lauf.stdout).trim().slice(-300) }
  } catch (fehler) {
    return { art: 'kaputt', id, grund: String(fehler) }
  }
}

async function zeige($: EngineInterface, id: string): Promise<void> {
  await update($, eintrag, () => ({ art: 'laedt', id }) as Eintrag)
  await $.ui.open({ id: PANE, title: id, closeOnEscape: true })
  const neu = await lies($, id)
  // Ein zweiter Klick währenddessen gewinnt.
  await update($, eintrag, alt => (alt.art === 'laedt' && alt.id === id ? neu : alt))
  // Nur Komfort: Bleibt der Pane stehen, ist der Eintrag trotzdem da.
  await $.ui.scroll({ in: PANE, to: 'start' }).catch(() => undefined)
}

const zielVon = (href: string): string => href.slice(BASIS.length)
const adressen = (ziele: string[]): string[] => ziele.slice(0, 256).map(z => BASIS + z)

async function ausAntwort($: EngineInterface, id: string): Promise<void> {
  await update($, verlauf, () => [])
  await zeige($, id)
}

async function ausPane($: EngineInterface, id: string): Promise<void> {
  const jetzt = await read($, eintrag)
  if (jetzt.art !== 'leer') await update($, verlauf, v => [...v, jetzt.id])
  await zeige($, id)
}

async function zurueck($: EngineInterface): Promise<void> {
  const id = (await read($, verlauf)).at(-1)
  if (id === undefined) return
  await update($, verlauf, v => v.slice(0, -1))
  await zeige($, id)
}

export const register: Register = on => {
  on('ui.render', { component: 'AssistantMessage' }, async ($, e, next) => {
    if (e.surface !== 'terminal' || e.props.isSummary) return next(e)
    const { text, ziele } = verlinke(e.props.text)
    if (ziele.length === 0) return next(e)
    const { Box, Text, Markdown } = $.ui.resolve(e)
    return (
      <Box flexDirection="row">
        <Box width={2} flexShrink={0}><Text>{e.props.isFirstOfReply ? '●' : ' '}</Text></Box>
        <Box flexDirection="column" flexGrow={1} flexShrink={1}>
          <Markdown
            key="antwort"
            text={text}
            pressableLinks={adressen(ziele)}
            onLinkPress={ziel => ausAntwort($, zielVon(ziel.href))}
          />
        </Box>
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Text, Markdown } = $.ui.resolve(e)
    const s = await read($, eintrag)
    if (s.art === 'leer') return <Text dimColor>Eine Tracker-ID in einer Antwort anklicken.</Text>
    const vorige = (await read($, verlauf)).at(-1)
    const inhalt = s.art === 'da' ? verlinke(s.text, s.id) : null
    return (
      <Box flexDirection="column">
        {vorige === undefined ? null : <Button key="zurueck" label={`← Zurück zu ${vorige}`} onPress={() => zurueck($)} />}
        <Box flexDirection="column" overflowY="scroll">
          {s.art === 'laedt' ? <Text dimColor>{`${s.id} wird gelesen …`}</Text> : null}
          {s.art === 'kaputt' ? <Text color="warning">{`Nicht lesbar: ${s.grund}`}</Text> : null}
          {inhalt === null ? null : (
            <Markdown
              key="inhalt"
              text={inhalt.text}
              pressableLinks={adressen(inhalt.ziele)}
              onLinkPress={ziel => ausPane($, zielVon(ziel.href))}
            />
          )}
        </Box>
      </Box>
    )
  })
}
