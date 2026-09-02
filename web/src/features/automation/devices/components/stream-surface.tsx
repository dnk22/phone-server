import { useCallback, useEffect, useRef } from 'react'
import { LoaderCircle, MonitorOff, Smartphone } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import {
  type StreamClientSnapshot,
  type TouchAction,
} from '../types/stream.types'
import { normalizeScreenPoint } from '../utils/stream-coordinates'

type StreamSurfaceProps = {
  canvasId: string
  snapshot: StreamClientSnapshot
  canControl: boolean
  controlMode: boolean
  className?: string
  onRetry: () => void
  onCanvasReady: (
    canvasId: string,
    canvas: HTMLCanvasElement | null
  ) => void
  onTouch: (
    action: TouchAction,
    pointerId: number,
    x: number,
    y: number
  ) => void
  onScroll: (x: number, y: number, deltaX: number, deltaY: number) => void
}

export function StreamSurface({
  canvasId,
  snapshot,
  canControl,
  controlMode,
  className,
  onRetry,
  onCanvasReady,
  onTouch,
  onScroll,
}: StreamSurfaceProps) {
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

  const sendPointer = (event: React.PointerEvent, action: TouchAction) => {
    if (!interactive || !surfaceRef.current) return
    const point = normalizeScreenPoint(
      event.clientX,
      event.clientY,
      surfaceRef.current.getBoundingClientRect(),
      snapshot.metadata
    )
    if (!point) return
    if (action === 'down') surfaceRef.current.setPointerCapture(event.pointerId)
    onTouch(action, event.pointerId, point.x, point.y)
  }

  return (
    <div
      ref={surfaceRef}
      className={cn(
        'relative flex min-h-48 items-center justify-center overflow-hidden bg-neutral-950 text-neutral-100 select-none',
        interactive && 'cursor-crosshair touch-none',
        className
      )}
      role={interactive ? 'application' : 'img'}
      aria-label='Device screen stream'
      onPointerDown={(event) => sendPointer(event, 'down')}
      onPointerMove={(event) => {
        if (event.buttons) sendPointer(event, 'move')
      }}
      onPointerUp={(event) => sendPointer(event, 'up')}
      onPointerCancel={(event) => sendPointer(event, 'up')}
    >
      <canvas
        ref={setCanvasRef}
        className={cn(
          'absolute inset-0 size-full object-contain',
          snapshot.frameCount === 0 && 'invisible'
        )}
      />
      {snapshot.state === 'connecting' ? (
        <div className='flex flex-col items-center gap-2 text-sm'>
          <LoaderCircle className='size-5 animate-spin' />
          Connecting
        </div>
      ) : null}
      {snapshot.state === 'unavailable' ? (
        <div className='flex max-w-52 flex-col items-center gap-2 px-4 text-center'>
          <MonitorOff className='size-6 text-neutral-400' />
          <p className='text-sm font-medium'>Screen unavailable</p>
          <p className='text-xs text-neutral-400'>{snapshot.error}</p>
          <Button type='button' size='sm' variant='secondary' onClick={onRetry}>
            Retry
          </Button>
        </div>
      ) : null}
      {snapshot.state === 'live' && snapshot.frameCount === 0 ? (
        <LoaderCircle className='size-5 animate-spin text-neutral-400' />
      ) : null}
      {snapshot.state === 'idle' ? (
        <div className='flex flex-col items-center gap-2 text-neutral-500'>
          <Smartphone className='size-7' />
          <span className='text-xs'>Preview paused</span>
        </div>
      ) : null}
      {snapshot.state === 'live' ? (
        <span className='absolute top-2 left-2 flex items-center gap-1.5 rounded bg-black/70 px-2 py-1 text-[10px] font-medium uppercase'>
          <span className='size-1.5 rounded-full bg-emerald-400' /> Live
        </span>
      ) : null}
      {controlMode && !canControl ? (
        <span className='absolute right-2 bottom-2 rounded bg-black/70 px-2 py-1 text-[10px]'>
          View only
        </span>
      ) : null}
    </div>
  )
}
