import { Badge } from '@/components/ui/badge'

type Props = { value: boolean; trueLabel: string; falseLabel: string }

export function PlanStatusBadge({ value, trueLabel, falseLabel }: Props) {
  return (
    <Badge variant={value ? 'default' : 'secondary'}>
      {value ? trueLabel : falseLabel}
    </Badge>
  )
}
