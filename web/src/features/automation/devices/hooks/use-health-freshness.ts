import { useEffect, useState } from 'react'
import { formatHealthUpdatedAt } from '../utils/device-health-formatters'

export function useHealthFreshness(updatedAt: string | null) {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    if (!updatedAt) return

    const interval = window.setInterval(() => setNow(Date.now()), 1_000)
    return () => window.clearInterval(interval)
  }, [updatedAt])

  return updatedAt ? formatHealthUpdatedAt(updatedAt, now) : null
}
