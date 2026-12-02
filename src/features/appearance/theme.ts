export const themeOptions = [
  { id: 'dark', label: 'Dark', description: 'The original MotoScan dark palette.' },
  { id: 'light', label: 'Light', description: 'A bright, high contrast workspace.' },
  { id: 'dark-liquid', label: 'Dark liquid', description: 'Dark glass surfaces with soft color.' },
  { id: 'light-liquid', label: 'Light liquid', description: 'Bright glass surfaces with soft color.' },
] as const

export type Theme = (typeof themeOptions)[number]['id']

const themeStorageKey = 'motoscan.theme'

export function getSavedTheme(): Theme {
  try {
    const value = window.localStorage.getItem(themeStorageKey)
    return themeOptions.some((option) => option.id === value) ? (value as Theme) : 'dark'
  } catch {
    return 'dark'
  }
}

export function saveTheme(theme: Theme): void {
  try {
    window.localStorage.setItem(themeStorageKey, theme)
  } catch {
    // Keep the chosen theme for this session if browser storage is unavailable.
  }
}
