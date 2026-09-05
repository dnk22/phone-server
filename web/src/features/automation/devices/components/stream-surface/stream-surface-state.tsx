import { LoaderCircle, MonitorOff, Smartphone } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { type StreamSurfaceStateProps } from '../../types/device-component.types'

export function StreamSurfaceState({
  snapshot,
  canControl,
  controlMode,
  onRetry,
}: StreamSurfaceStateProps) {
  return (
    <>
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
      {controlMode && !canControl ? (
        <span className='absolute right-2 bottom-2 rounded bg-black/70 px-2 py-1 text-[10px]'>
          View only
        </span>
      ) : null}
    </>
  )
}
