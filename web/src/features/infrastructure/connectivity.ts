/** Pure UI decisions: server remains authoritative for admissions and mutations. */
export function viewerAdmission(
  ready: boolean,
  online: boolean,
  authorized: boolean,
  paused: boolean
) {
  return ready && online && authorized && !paused
}

export function freshObservation(
  observedAt: string | null | undefined,
  now: number
) {
  if (!observedAt) return false
  const age = now - Date.parse(observedAt)
  return Number.isFinite(age) && age >= -5000 && age <= 30000
}

export function moveOrigin(ids: string[], index: number) {
  if (index <= 0 || index >= ids.length) return ids
  const next = [...ids]
  ;[next[index - 1], next[index]] = [next[index], next[index - 1]]
  return next
}
