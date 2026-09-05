import { LogOut, Maximize, Power, Sun, Volume2, VolumeX } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { type StreamToolbarProps } from '../../types/stream-toolbar.types'
import { LongPressButton } from './long-press-button'
import { VerticalControlSlider } from './vertical-control-slider'

export function StreamToolbar({ controls, toolbar }: StreamToolbarProps) {
  const disabled = !controls.ready || !controls.canControl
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
      className='absolute top-1/2 right-0 z-30 flex w-10 -translate-y-1/2 flex-col border-y border-l border-neutral-700 bg-neutral-900/90 shadow-lg backdrop-blur-sm'
      onPointerDown={(event) => event.stopPropagation()}
      onPointerMove={(event) => event.stopPropagation()}
      onPointerUp={(event) => event.stopPropagation()}
      onPointerCancel={(event) => event.stopPropagation()}
    >
      <LongPressButton
        label='Toggle media audio; hold for volume'
        disabled={disabled}
        onPress={toolbar.toggleAudio}
        onLongPress={toolbar.openAudio}
      >
        <AudioIcon />
      </LongPressButton>
      <Button
        type='button'
        size='icon'
        variant='ghost'
        disabled={disabled}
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
        disabled={disabled}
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
          onChange={toolbar.changeAudio}
          onCommit={toolbar.commitAudio}
          onInteract={toolbar.keepControlOpen}
        />
      ) : null}
      {toolbar.activeControl === 'brightness' ? (
        <VerticalControlSlider
          label='Brightness'
          value={toolbar.brightnessLevel}
          onChange={toolbar.changeBrightness}
          onCommit={toolbar.commitBrightness}
          onInteract={toolbar.keepControlOpen}
        />
      ) : null}
    </div>
  )
}
