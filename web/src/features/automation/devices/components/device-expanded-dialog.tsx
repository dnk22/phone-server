import { useState } from 'react'
import { Info, ShieldCheck, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { useIsMobile } from '@/hooks/use-mobile'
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
  const isMobile = useIsMobile()
  const [detailsOpen, setDetailsOpen] = useState(false)

  const handleDialogOpenChange = (nextOpen: boolean) => {
    if (nextOpen) return
    setDetailsOpen(false)
    onClose()
  }

  return (
    <Dialog open={open} onOpenChange={handleDialogOpenChange}>
      <DialogContent
        showCloseButton={false}
        className={cn(
          'flex h-dvh w-screen max-w-none flex-col gap-0 overflow-hidden rounded-none p-0 md:h-[min(90vh,900px)] md:w-[min(94vw,1200px)] md:max-w-none md:rounded-lg'
        )}
      >
        <DialogHeader className='min-h-14 shrink-0 flex-row items-center gap-3 border-b px-3 py-2 sm:px-5'>
          <div className='min-w-0 flex-1 text-left'>
            <DialogTitle className='truncate text-base'>
              {device.name}
            </DialogTitle>
            <DialogDescription className='truncate text-xs'>
              {device.model ?? 'Unknown model'}
            </DialogDescription>
          </div>
          <StreamStatusBadge streamState={device.stream_state} />
          <Button
            type='button'
            size='icon'
            variant={detailsOpen ? 'secondary' : 'ghost'}
            className='md:hidden'
            aria-expanded={detailsOpen}
            aria-controls='expanded-device-details'
            title={detailsOpen ? 'Hide device details' : 'Show device details'}
            onClick={() => setDetailsOpen((current) => !current)}
          >
            <Info />
            <span className='sr-only'>Device details</span>
          </Button>
          <Button
            type='button'
            size='icon'
            variant='ghost'
            title='Close expanded device'
            onClick={() => handleDialogOpenChange(false)}
          >
            <X />
            <span className='sr-only'>Close expanded device</span>
          </Button>
        </DialogHeader>

        <div className='relative grid min-h-0 flex-1 overflow-hidden md:grid-cols-[minmax(280px,1fr)_minmax(280px,0.72fr)]'>
          <div className='flex min-h-0 flex-col bg-neutral-950'>
            <StreamSurface
              canvasId={canvasId}
              snapshot={stream.snapshot}
              canControl={stream.canControl}
              controlMode
              className='min-h-0 flex-1'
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
          {!isMobile ? (
            <div className='flex min-h-0 min-w-0 flex-col overflow-hidden'>
              {!stream.canControl && stream.session ? (
                <div className='m-3 mb-0 flex shrink-0 items-center gap-2 border px-3 py-2 text-xs text-muted-foreground'>
                  <ShieldCheck className='size-4 shrink-0' />
                  View-only access. Device controls are disabled.
                </div>
              ) : null}
              <DeviceTabs device={device} className='min-h-0 flex-1' />
            </div>
          ) : null}

          {isMobile && detailsOpen ? (
            <>
              <button
                type='button'
                className='absolute inset-0 z-20 cursor-default bg-black/55'
                aria-label='Close device details'
                onClick={() => setDetailsOpen(false)}
              />
              <div
                id='expanded-device-details'
                role='dialog'
                aria-label='Device details'
                aria-modal='true'
                className='absolute inset-x-0 bottom-0 z-30 flex h-[min(70dvh,36rem)] min-h-0 animate-in flex-col overflow-hidden border-t bg-background shadow-2xl duration-200 slide-in-from-bottom'
              >
                {!stream.canControl && stream.session ? (
                  <div className='m-3 mb-0 flex shrink-0 items-center gap-2 border px-3 py-2 text-xs text-muted-foreground'>
                    <ShieldCheck className='size-4 shrink-0' />
                    View-only access. Device controls are disabled.
                  </div>
                ) : null}
                <DeviceTabs device={device} className='min-h-0 flex-1' />
              </div>
            </>
          ) : null}
        </div>
      </DialogContent>
    </Dialog>
  )
}
