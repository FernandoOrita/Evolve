import { useEffect, useState, type ReactNode } from 'react'
import { fetchStorageInfo } from '../api/storageApi.ts'
import { StorageContext, type StorageStatus } from '../hooks/storageContext.ts'

/** Demande au backend quel stockage il utilise, puis le partage avec toute l'application. */
export default function StorageProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<StorageStatus>({ state: 'loading' })

  useEffect(() => {
    let cancelled = false
    fetchStorageInfo()
      .then((response) => !cancelled && setStatus({ state: 'ready', info: response.data }))
      .catch((e: unknown) =>
        !cancelled && setStatus({ state: 'offline', message: e instanceof Error ? e.message : 'API injoignable' }),
      )
    return () => {
      cancelled = true
    }
  }, [])

  return <StorageContext value={status}>{children}</StorageContext>
}
