import { ArrowLeft, ShieldCheck } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { type DeviceStreamController } from '../hooks/use-device-stream'
import { type AutomationDevice } from '../types/device.types'
import { DeviceControls } from './device-controls'
import { DeviceTabs } from './device-tabs'
import { StreamStatusBadge } from './stream-status-badge'
import { StreamSurface } from './stream-surface'

type DeviceExpandedDialogProps = {
  canvasId: string
  device: AutomationDevice
  open: boolean
  stream: DeviceStreamController
  onClose: () => void
}

export function DeviceExpandedDialog({
  canvasId,
  device,
  open,
  stream,
  onClose,
}: DeviceExpandedDialogProps) {
  return (
    <Dialog open={open} onOpenChange={(nextOpen) => !nextOpen && onClose()}>
      <DialogContent
        showCloseButton={false}
        className={cn(
          'h-dvh w-screen max-w-none gap-0 overflow-y-auto rounded-none p-0 sm:h-[min(90vh,900px)] sm:w-[min(94vw,1200px)] sm:max-w-none sm:rounded-lg'
        )}
      >
        <DialogHeader className='flex min-h-14 flex-row items-center gap-3 border-b px-3 py-2 sm:px-5'>
          <Button
            type='button'
            size='icon'
            variant='ghost'
            title='Back to devices'
            onClick={onClose}
          >
            <ArrowLeft />
          </Button>
          <div className='min-w-0 flex-1 text-left'>
            <DialogTitle className='truncate text-base'>
              {device.name}
            </DialogTitle>
            <DialogDescription className='truncate text-xs'>
              {device.model ?? 'Unknown model'}
            </DialogDescription>
          </div>
          <StreamStatusBadge streamState={device.stream_state} />
        </DialogHeader>

        <div className='grid flex-1 md:min-h-0 md:grid-cols-[minmax(280px,1fr)_minmax(280px,0.72fr)]'>
          <div className='flex min-h-0 flex-col bg-neutral-950'>
            <StreamSurface
              canvasId={canvasId}
              snapshot={stream.snapshot}
              canControl={stream.canControl}
              controlMode
              className='min-h-[48vh] flex-1 md:min-h-0'
              onRetry={() => void stream.retry()}
              onCanvasReady={stream.setCanvasElement}
              onTouch={stream.sendTouch}
              onScroll={stream.sendScroll}
            />
            <div className='bg-background'>
              <DeviceControls
                canControl={stream.canControl}
                onNavigate={stream.sendNavigation}
                onRestart={() => void stream.retry()}
              />
            </div>
          </div>
          <div className='min-w-0 overflow-y-auto px-4 pb-4'>
            {!stream.canControl && stream.session ? (
              <div className='mt-3 flex items-center gap-2 border px-3 py-2 text-xs text-muted-foreground'>
                <ShieldCheck className='size-4 shrink-0' />
                View-only access. Device controls are disabled.
              </div>
            ) : null}
            <DeviceTabs device={device} />
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
