import { useCallback, useEffect, useRef } from 'react'
import { type UseStreamSurfaceOptions } from '../types/stream-internal.types'
import { type TouchAction } from '../types/stream.types'
import { normalizeScreenPoint } from '../utils/stream-coordinates'

export function useStreamSurface({
  canvasId,
  snapshot,
  canControl,
  controlMode,
  onCanvasReady,
  onTouch,
  onScroll,
}: UseStreamSurfaceOptions) {
  const surfaceRef = useRef<HTMLDivElement>(null)
  const interactive = controlMode && canControl && snapshot.state === 'live'
  const setCanvasRef = useCallback(
    (canvas: HTMLCanvasElement | null) => onCanvasReady(canvasId, canvas),
    [canvasId, onCanvasReady]
  )

  useEffect(() => {
    const surface = surfaceRef.current
    if (!surface || !interactive) return

    const handleWheel = (event: WheelEvent) => {
      const point = normalizeScreenPoint(
        event.clientX,
        event.clientY,
        surface.getBoundingClientRect(),
        snapshot.metadata
      )
      if (!point) return
      event.preventDefault()
      onScroll(point.x, point.y, event.deltaX / 100, event.deltaY / 100)
    }
    surface.addEventListener('wheel', handleWheel, { passive: false })
    return () => surface.removeEventListener('wheel', handleWheel)
  }, [interactive, onScroll, snapshot.metadata])

  const sendPointer = useCallback(
    (event: React.PointerEvent, action: TouchAction) => {
      if (!interactive || !surfaceRef.current) return
      const point = normalizeScreenPoint(
        event.clientX,
        event.clientY,
        surfaceRef.current.getBoundingClientRect(),
        snapshot.metadata
      )
      if (!point) return
      if (action === 'down') {
        surfaceRef.current.setPointerCapture(event.pointerId)
      }
      onTouch(action, event.pointerId, point.x, point.y)
    },
    [interactive, onTouch, snapshot.metadata]
  )

  return { surfaceRef, interactive, setCanvasRef, sendPointer }
}
