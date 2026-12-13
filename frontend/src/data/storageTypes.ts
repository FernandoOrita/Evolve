import type { StorageType } from '../api/storageApi.ts'

/** Apparence de chaque type de stockage dans l'en-tête. */
export const STORAGE_STYLES: Record<StorageType, { icon: string; color: string; kind: string }> = {
  json: { icon: '📄', color: '#fbbf24', kind: 'Fichier' },
  postgres: { icon: '🐘', color: '#818cf8', kind: 'Base SQL' },
}
