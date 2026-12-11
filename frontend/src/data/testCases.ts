export interface ShiftCase {
  id: string
  title: string
  detail: string
  /** Ce que l'on s'attend à recevoir : une liste (valide) ou un 404 (invalide). */
  expected: 'valid' | 'invalid'
}

/** Test 1 : les quarts de data.json + des ids qui n'existent pas. */
export const SHIFT_CASES: ShiftCase[] = [
  { id: 'shf_1', title: 'Warehouse 3, Dorval', detail: '22:00 → 06:00 · GUARD_LICENSE', expected: 'valid' },
  { id: 'shf_2', title: 'Bell Centre, Montréal', detail: '23:00 → 03:00 · GUARD_LICENSE + CROWD_CONTROL', expected: 'valid' },
  { id: 'shf_3', title: 'Quart inexistant', detail: "Absent de data.json", expected: 'invalid' },
  { id: 'SHF_1', title: 'Mauvaise casse', detail: 'Les ids sont sensibles à la casse', expected: 'invalid' },
  { id: 'shf_999', title: 'Id hors limites', detail: 'Aucun quart ne porte ce numéro', expected: 'invalid' },
  { id: 'quart-42', title: 'Format inattendu', detail: "Ne suit pas le format shf_N", expected: 'invalid' },
]
