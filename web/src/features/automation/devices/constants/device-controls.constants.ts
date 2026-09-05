import { Camera, Circle, Power, RotateCcw, Square, Undo2 } from 'lucide-react'

export const NAVIGATION_ACTIONS = [
  { action: 'recent', label: 'Recent', icon: Square },
  { action: 'home', label: 'Home', icon: Circle },
  { action: 'back', label: 'Back', icon: Undo2 },
] as const

export const DEVICE_CONTROL_ACTIONS = {
  restartStream: { label: 'Restart stream', icon: RotateCcw },
  screenshot: { label: 'Screenshot', icon: Camera },
  restartDevice: { label: 'Restart device', icon: Power },
} as const
