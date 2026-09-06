import { type DeviceRealtimeControls } from './stream.types'

export type StreamToolbarProps = {
  controls: DeviceRealtimeControls
  toolbar: StreamToolbarController
}

export type StreamToolbarController = {
  activeControl: StreamToolbarControl
  audioLevel: number
  brightnessLevel: number
  isFullscreen: boolean
  fallbackFullscreen: boolean
  exitControlVisible: boolean
  enterFullscreen: () => void
  exitFullscreen: () => void
  revealExitControl: () => void
  closeControl: () => void
  keepControlOpen: () => void
  openAudio: () => void
  toggleAudio: () => void
  toggleAudioForwarding: () => void
  openBrightness: () => void
  commitAudio: (value: number) => void
  commitBrightness: (value: number) => void
  pressPower: (action: 'press' | 'long_press') => void
}

export type StreamToolbarControl = 'audio' | 'brightness' | null

export type VerticalControlSliderProps = {
  label: string
  value: number
  onCommit: (value: number) => void
  onInteract: () => void
}

export type LongPressButtonProps = {
  label: string
  disabled?: boolean
  className?: string
  children: React.ReactNode
  onPress: () => void
  onLongPress: () => void
}
