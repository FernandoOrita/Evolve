import { request } from './http.ts'

export type StorageType = 'json' | 'sqlite' | 'postgres' | 'mysql' | 'mongodb' | 'dynamodb'

export interface StorageInfo {
  type: StorageType
  label: string
  location: string
}

/** GET /api/storage : quel stockage le backend utilise (fichier JSON ou base de données). */
export function fetchStorageInfo() {
  return request<StorageInfo>('GET', '/api/storage')
}
