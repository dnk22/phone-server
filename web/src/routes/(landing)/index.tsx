import { createFileRoute } from '@tanstack/react-router'
import { PublicLanding } from '@/features/landing'

export const Route = createFileRoute('/(landing)/')({
  component: PublicLanding,
})
