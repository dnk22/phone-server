import { cn } from '@/lib/utils'
import { useStreamSurface } from '../../hooks/use-stream-surface'
import { useStreamToolbar } from '../../hooks/use-stream-toolbar'
import { type StreamSurfaceProps } from '../../types/device-component.types'
import { StreamToolbar } from '../stream-toolbar'
import { StreamSurfaceState } from './stream-surface-state'

export function StreamSurface({
  canvasId,
  snapshot,
  canControl,
  controlMode,
  realtimeControls,
  className,
  onRetry,
  onCanvasReady,
  onTouch,
  onScroll,
}: StreamSurfaceProps) {
  const { surfaceRef, interactive, setCanvasRef, sendPointer } =
    useStreamSurface({
      canvasId,
      snapshot,
      canControl,
      controlMode,
      onCanvasReady,
      onTouch,
      onScroll,
    })
  const toolbar = useStreamToolbar(surfaceRef, realtimeControls)

  return (
    <div
      ref={surfaceRef}
      className={cn(
        'relative flex min-h-48 items-center justify-center overflow-hidden bg-neutral-950 text-neutral-100 select-none',
        interactive && 'cursor-crosshair touch-none',
        toolbar.isFullscreen && 'h-screen w-screen',
        toolbar.fallbackFullscreen && 'fixed inset-0 z-[100] h-dvh w-screen',
        className
      )}
      role={interactive ? 'application' : 'img'}
      aria-label='Device screen stream'
      onPointerDown={(event) => {
        toolbar.closeControl()
        toolbar.revealExitControl()
        sendPointer(event, 'down')
      }}
      onPointerMove={(event) => {
        toolbar.revealExitControl()
        if (event.buttons) sendPointer(event, 'move')
      }}
      onPointerUp={(event) => {
        toolbar.revealExitControl()
        sendPointer(event, 'up')
      }}
      onPointerCancel={(event) => sendPointer(event, 'up')}
    >
      <canvas
        ref={setCanvasRef}
        className={cn(
          'absolute inset-0 size-full object-contain',
          snapshot.frameCount === 0 && 'invisible'
        )}
      />
      <StreamSurfaceState
        snapshot={snapshot}
        canControl={canControl}
        controlMode={controlMode}
        onRetry={onRetry}
      />
      <StreamToolbar controls={realtimeControls} toolbar={toolbar} />
    </div>
  )
}
