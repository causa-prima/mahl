// Tor: `opened` löst auf, sobald `open` gerufen wird (kein Promise.withResolvers: lib ES2022). Das Lauschen
// beginnt beim Anlegen – `open` vor dem Warten geht nicht verloren.
export const gate = () => {
  const target = new EventTarget()
  return {
    opened: new Promise<void>((resolve) => { target.addEventListener('open', () => { resolve() }, { once: true }) }),
    open: () => { target.dispatchEvent(new Event('open')) },
  }
}
