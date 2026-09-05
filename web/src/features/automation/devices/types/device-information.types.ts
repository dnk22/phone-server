export type InformationGroupProps = {
  icon: React.ComponentType<{ className?: string }>
  label: string
  children: React.ReactNode
}

export type HealthStatProps = {
  icon: React.ComponentType<{ className?: string }>
  label: string
  value: string
  detail: string
  featured?: boolean
}

export type DetailMetricProps = {
  icon: React.ComponentType<{ className?: string }>
  label: string
  value: string
}
