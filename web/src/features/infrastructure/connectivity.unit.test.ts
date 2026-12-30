import { describe, expect, it } from 'vitest'
import { freshObservation, moveOrigin, viewerAdmission } from './connectivity'

describe('CE-06 web decisions', () => {
  it('auto acquires only for ready, online, authorized and unpaused nodes', () => {
    expect(viewerAdmission(true, true, true, false)).toBe(true)
    expect(viewerAdmission(true, true, true, true)).toBe(false)
    expect(viewerAdmission(false, true, true, false)).toBe(false)
    expect(viewerAdmission(true, false, true, false)).toBe(false)
    expect(viewerAdmission(true, true, false, false)).toBe(false)
  })
  it('treats stale, invalid and future observations as unverified', () => {
    const ts = '2026-12-30T00:00:00Z'
    const now = Date.parse(ts)
    expect(freshObservation(ts, now + 30000)).toBe(true)
    expect(freshObservation(ts, now + 30001)).toBe(false)
    expect(freshObservation(ts, now - 5001)).toBe(false)
    expect(freshObservation('invalid', now)).toBe(false)
    expect(freshObservation(null, now)).toBe(false)
  })
  it('preserves ordered approved selections without mutating the draft input', () => {
    const ids = ['lan', 'wan']
    expect(moveOrigin(ids, 1)).toEqual(['wan', 'lan'])
    expect(ids).toEqual(['lan', 'wan'])
    expect(moveOrigin(ids, 0)).toEqual(ids)
  })
})
