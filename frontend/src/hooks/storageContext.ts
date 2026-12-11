import { createContext, useContext } from 'react'
import type { StorageInfo } from '../api/storageApi.ts'

export type StorageStatus =
  | { state: 'loading' }
  | { state: 'ready'; info: StorageInfo }
  | { state: 'offline'; message: string }

export const StorageContext = createContext<StorageStatus>({ state: 'loading' })

/** Le stockage utilisé par le backend, chargé une fois au démarrage (voir StorageProvider). */
export function useStorage(): StorageStatus {
  return useContext(StorageContext)
}
