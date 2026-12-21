import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Container from '@mui/material/Container'
import List from '@mui/material/List'
import ListItem from '@mui/material/ListItem'
import ListItemButton from '@mui/material/ListItemButton'
import Stack from '@mui/material/Stack'
import type { SxProps, Theme } from '@mui/material/styles'
import Typography from '@mui/material/Typography'
import type { ReactNode } from 'react'
import { Link as RouterLink } from 'react-router'
import type { IngredientId } from '../domain/ingredient'
import { formatQuantity } from '../domain/recipe'
import { splitByCheckedAt } from '../domain/shoppingList'
import type { Tap } from '../domain/shoppingList'
import { useShoppingList, useTapShoppingListItem } from '../hooks/useShoppingList'
import { plannedRecipesPath } from '../routes'
import type { ShoppingListItem } from '../services/shoppingListApi'

// ADR-S067-1: Kachel mit zwei Zeilen, Name und darunter die Menge mit Einheit; ohne Menge nur der Name.
// Beide Zeilen sind eigene Block-Elemente (Typography rendert ein <p>).
// Lange Namen brechen um (overflowWrap, Silbentrennung über <html lang="de">), statt die Spalte zu weiten.
function TileText({ item }: Readonly<{ item: ShoppingListItem }>) {
  return (
    <>
      <Typography>{item.name}</Typography>
      {item.quantity !== null && <Typography variant="body2" color="text.secondary">{formatQuantity(item.quantity, item.unit)}</Typography>}
    </>
  )
}

// Stryker disable next-line ObjectLiteral,StringLiteral: Layout-Werte der Kachel, in jsdom nicht beobachtbar (ADR-S136-2)
const tileSx = { display: 'block', border: 1, borderColor: 'divider', borderRadius: 1, overflowWrap: 'anywhere', hyphens: 'auto' } as const

// Farben der abgehakten Kachel: text.secondary auf action.hover (rund 5,3:1), wie die Menge; text.disabled reichte
// nicht für 4,5:1. Gedämpft, obwohl antippbar: so legt es der Feature-Kopf fest (Vorbild Bring!); den Rückweg zeigen
// der Bereich „Abgehakt“ und der Ripple, ein Icon hätte die UI-Entscheidung ohne Icon gebrochen.
// Stryker disable next-line ObjectLiteral,StringLiteral: Layout- und Farbwerte der Kachel, in jsdom nicht beobachtbar (ADR-S136-2)
const checkedTileSx = { ...tileSx, bgcolor: 'action.hover', color: 'text.secondary' } as const

// Beide Kacheln tragen denselben Button, damit offene und abgehakte Kachel gleich groß bleiben. borderRadius: Der
// Ripple des Buttons folgt den abgerundeten Ecken der Kachel. height: Das Raster streckt die Kachel auf die Höhe der
// Zeile – der Button füllt sie, sonst bliebe unter einer kürzeren Kachel eine tote Fläche.
// Stryker disable next-line ObjectLiteral,StringLiteral: Layout-Werte des Buttons, in jsdom nicht beobachtbar (ADR-S136-2)
const tileButtonSx = { display: 'block', height: '100%', p: 1, borderRadius: 'inherit' } as const

// Die Überschriften benennen die Listen (aria-labelledby); je Id eine Quelle für Überschrift und Liste.
const SHOPPING_LIST_HEADING_ID = 'shopping-list-heading'
const CHECKED_HEADING_ID = 'checked-heading'

type OnTap = (ingredientId: IngredientId, action: Tap['action']) => void

// Kachel: antippbar, die ganze Fläche ist der Button. Offen hakt ein Tipp ab; abgehakt ist sie gedämpft – der Bereich
// „Abgehakt“ trägt den Zustand, die Farbe nur zusätzlich (Feature-Kopf) –, und ein Tipp holt sie zurück.
// action und sx kommen getrennt, obwohl sie zusammengehören: sx aus action abzuleiten wäre ein bedingter Wert, der nach
// ADR-S136-2 testpflichtig bliebe – die Farbe ist in jsdom nicht beobachtbar.
function Tile({ item, onTap, action, sx }: Readonly<{ item: ShoppingListItem; onTap: OnTap; action: Tap['action']; sx: SxProps<Theme> }>) {
  return (
    <ListItem disablePadding sx={sx}>
      <ListItemButton onClick={() => { onTap(item.ingredientId, action) }} sx={tileButtonSx}>
        <TileText item={item} />
      </ListItemButton>
    </ListItem>
  )
}

// Offene Kacheln, darunter – nur wenn etwas abgehakt ist – der Bereich „Abgehakt“.
// Wechselt eine Kachel den Bereich, hängt React ihren Button neu ein, und der Tastatur-Fokus geht verloren: Wer per
// Tastatur bedient, setzt nach jedem Tipp neu an. Bewusst so – der Nutzungskontext ist Touch im Laden, und eine
// Fokus-Führung fordert kein Szenario.
function TileAreas({ items, onTap }: Readonly<{ items: readonly ShoppingListItem[]; onTap: OnTap }>) {
  const { open, checked } = splitByCheckedAt(items)
  return (
    <Stack spacing={2}>
      <TileList labelledBy={SHOPPING_LIST_HEADING_ID}>
        {open.map((item) => <Tile key={item.ingredientId} item={item} onTap={onTap} action="check" sx={tileSx} />)}
      </TileList>
      {open.length === 0 && <Typography>Alles abgehakt <span aria-hidden="true">🎉</span></Typography>}
      {checked.length > 0 && (
        <Box>
          <Typography variant="h6" component="h2" id={CHECKED_HEADING_ID} gutterBottom>Abgehakt</Typography>
          <TileList labelledBy={CHECKED_HEADING_ID}>
            {checked.map((item) => <Tile key={item.ingredientId} item={item} onTap={onTap} action="uncheck" sx={checkedTileSx} />)}
          </TileList>
        </Box>
      )}
    </Stack>
  )
}

// Solange die Antwort fehlt (Laden oder Fehler), steht unter der Überschrift nichts: kein Leerzustand, kein Spinner.
function ShoppingListContent({ items }: Readonly<{ items: readonly ShoppingListItem[] | undefined }>) {
  const tap = useTapShoppingListItem()
  if (items === undefined) return null
  if (items.length === 0) {
    return (
      <Stack spacing={2}>
        <Typography>Die Einkaufsliste ist leer.</Typography>
        <Box>
          <Button component={RouterLink} to={plannedRecipesPath} variant="contained">Zu den vorgemerkten Rezepten</Button>
        </Box>
      </Stack>
    )
  }
  return <TileAreas items={items} onTap={tap} />
}

// minmax(0, 1fr): Die Spalten dürfen schmaler als ihr Inhalt werden, sonst sprengt ein langer Name das Raster.
function TileList({ labelledBy, children }: Readonly<{ labelledBy: string; children: ReactNode }>) {
  return (
    // Stryker disable next-line ObjectLiteral,StringLiteral: Layout-Werte (3 Kacheln je Zeile, Abstand), in jsdom nicht beobachtbar (ADR-S136-2)
    <List aria-labelledby={labelledBy} disablePadding sx={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 1 }}>
      {children}
    </List>
  )
}

export default function ShoppingListPage() {
  const items = useShoppingList()

  return (
    <Container component="main" maxWidth="sm">
      <Typography variant="h5" component="h1" id={SHOPPING_LIST_HEADING_ID} gutterBottom>Einkaufsliste</Typography>
      <ShoppingListContent items={items} />
    </Container>
  )
}
