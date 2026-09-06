import {
  Headphones,
  LogOut,
  Maximize,
  Power,
  Sun,
  Volume2,
  VolumeX,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { type StreamToolbarProps } from '../../types/stream-toolbar.types'
import { LongPressButton } from './long-press-button'
import { VerticalControlSlider } from './vertical-control-slider'

export function StreamToolbar({ controls, toolbar }: StreamToolbarProps) {
  const controlDisabled = !controls.ready || !controls.canControl
  const forwardingEnabled =
    controls.audioForwardingState?.enabled === true &&
    controls.audioForwardingState.available
  const forwardingDisabled =
    !controls.ready || controls.audioForwardingState?.available !== true
  const AudioIcon = controls.audioState?.muted ? VolumeX : Volume2

  if (toolbar.isFullscreen) {
    return (
      <Button
        type='button'
        size='icon'
        variant='secondary'
        title='Exit fullscreen'
        className={cn(
          'absolute top-3 right-3 z-50 size-11 bg-neutral-900/85 text-neutral-100 shadow-lg transition-opacity',
          toolbar.exitControlVisible
            ? 'pointer-events-auto opacity-100'
            : 'pointer-events-none opacity-0'
        )}
        onPointerDown={(event) => {
          event.preventDefault()
          event.stopPropagation()
        }}
        onClick={(event) => {
          event.preventDefault()
          event.stopPropagation()
          void toolbar.exitFullscreen()
        }}
      >
        <LogOut />
        <span className='sr-only'>Exit fullscreen</span>
      </Button>
    )
  }

  return (
    <div
      className='absolute top-2/4 right-0 z-30 flex w-10 -translate-y-1/2 flex-col rounded-l-lg bg-neutral-900/90 shadow-lg backdrop-blur-sm'
      onPointerDown={(event) => event.stopPropagation()}
      onPointerMove={(event) => event.stopPropagation()}
      onPointerUp={(event) => event.stopPropagation()}
      onPointerCancel={(event) => event.stopPropagation()}
    >
      <Button
        type='button'
        size='icon'
        variant='ghost'
        disabled={forwardingDisabled}
        aria-pressed={forwardingEnabled}
        title={
          forwardingDisabled
            ? 'Device audio forwarding unavailable'
            : forwardingEnabled
              ? 'Stop forwarding device audio'
              : 'Forward device audio'
        }
        className={cn(
          'size-10 rounded-left text-neutral-200',
          forwardingEnabled && 'bg-emerald-500/20 text-emerald-300'
        )}
        onClick={(event) => {
          event.stopPropagation()
          toolbar.toggleAudioForwarding()
        }}
      >
        <Headphones />
        <span className='sr-only'>Audio forwarding</span>
      </Button>
      <LongPressButton
        label='Toggle media audio; hold for volume'
        disabled={controlDisabled}
        onPress={toolbar.toggleAudio}
        onLongPress={toolbar.openAudio}
      >
        <AudioIcon />
      </LongPressButton>
      <Button
        type='button'
        size='icon'
        variant='ghost'
        disabled={controlDisabled}
        title='Screen brightness'
        className='size-10 rounded-none text-neutral-200'
        onClick={(event) => {
          event.stopPropagation()
          toolbar.openBrightness()
        }}
      >
        <Sun />
        <span className='sr-only'>Screen brightness</span>
      </Button>
      <LongPressButton
        label='Power; hold for long press'
        disabled={controlDisabled}
        onPress={() => toolbar.pressPower('press')}
        onLongPress={() => toolbar.pressPower('long_press')}
      >
        <Power />
      </LongPressButton>
      <Button
        type='button'
        size='icon'
        variant='ghost'
        title='Enter fullscreen'
        className='size-10 rounded-none text-neutral-200'
        onClick={(event) => {
          event.stopPropagation()
          void toolbar.enterFullscreen()
        }}
      >
        <Maximize />
        <span className='sr-only'>Enter fullscreen</span>
      </Button>

      {toolbar.activeControl === 'audio' ? (
        <VerticalControlSlider
          label='Media volume'
          value={toolbar.audioLevel}
          onCommit={toolbar.commitAudio}
          onInteract={toolbar.keepControlOpen}
        />
      ) : null}
      {toolbar.activeControl === 'brightness' ? (
        <VerticalControlSlider
          label='Brightness'
          value={toolbar.brightnessLevel}
          onCommit={toolbar.commitBrightness}
          onInteract={toolbar.keepControlOpen}
        />
      ) : null}
    </div>
  )
}
