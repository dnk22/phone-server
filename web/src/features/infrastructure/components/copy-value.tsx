import { type ReactNode } from 'react'
import { Copy } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

export function CopyValue({
  value,
  label,
  children,
  className,
}: {
  value: string | null | undefined
  label: string
  children?: ReactNode
  className?: string
}) {
  return (
    <Button
      type='button'
      variant='ghost'
      size='sm'
      disabled={!value}
      aria-label={'Copy ' + label}
      title={'Copy ' + label}
      className={cn('h-7 shrink-0 cursor-pointer gap-1 px-2 text-muted-foreground hover:text-foreground', className)}
      onClick={async () => {
        if (!value) return
        try {
          await navigator.clipboard.writeText(value)
          toast.success(label + ' copied')
        } catch {
          toast.error('Unable to copy ' + label)
        }
      }}
    >
      <Copy aria-hidden='true' className='size-3.5' />
      {children}
    </Button>
  )
}
