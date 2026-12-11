import type { StorageType } from '../api/storageApi.ts'

/** Apparence de chaque type de stockage dans l'en-tête. */
export const STORAGE_STYLES: Record<StorageType, { icon: string; color: string; kind: string }> = {
  json: { icon: '📄', color: '#fbbf24', kind: 'Fichier' },
  sqlite: { icon: '🪶', color: '#60a5fa', kind: 'Base SQL' },
  postgres: { icon: '🐘', color: '#818cf8', kind: 'Base SQL' },
  mysql: { icon: '🐬', color: '#22d3ee', kind: 'Base SQL' },
  mongodb: { icon: '🍃', color: '#34d399', kind: 'Base NoSQL' },
  dynamodb: { icon: '⚡', color: '#f472b6', kind: 'Base NoSQL' },
}
