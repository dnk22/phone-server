import { createFileRoute } from '@tanstack/react-router'
import { SettingsAppearance } from '@/features/settings/appearance'

export const Route = createFileRoute('/_authenticated/cms/settings/appearance')(
  {
    component: SettingsAppearance,
  }
)
