import { Ellipsis, Home, RotateCcw, Square } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { type NavigationAction } from '../types/stream.types'

type DeviceControlsProps = {
  canControl: boolean
  canRestart?: boolean
  className?: string
  disabledReason?: string
  onNavigate: (action: NavigationAction) => void
  onRestart: () => void
}

const NAVIGATION_ACTIONS = [
  { action: 'back', label: 'Back', icon: RotateCcw },
  { action: 'home', label: 'Home', icon: Home },
  { action: 'recent', label: 'Recent', icon: Square },
] as const

export function DeviceControls({
  canControl,
  canRestart = true,
  className,
  disabledReason = 'Control permission required',
  onNavigate,
  onRestart,
}: DeviceControlsProps) {
  return (
    <div className={cn('grid grid-cols-4 border-t', className)}>
      {NAVIGATION_ACTIONS.map(({ action, label, icon: Icon }) => (
        <Button
          key={action}
          type='button'
          variant='ghost'
          className='h-11 rounded-none'
          disabled={!canControl}
          title={canControl ? label : disabledReason}
          onClick={() => onNavigate(action)}
        >
          <Icon />
          <span className='sr-only'>{label}</span>
        </Button>
      ))}
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button type='button' variant='ghost' className='h-11 rounded-none'>
            <Ellipsis />
            <span className='sr-only'>More</span>
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align='end'>
          <DropdownMenuItem disabled={!canRestart} onSelect={onRestart}>
            Restart stream
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  )
}
