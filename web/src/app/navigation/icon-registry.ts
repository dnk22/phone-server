import {
  AppWindow,
  Boxes,
  Circle,
  CreditCard,
  Download,
  FolderTree,
  History,
  LayoutDashboard,
  Layers3,
  ListTodo,
  Menu,
  MessageSquare,
  Package,
  Server,
  Settings,
  ShieldCheck,
  Smartphone,
  Users,
  Video,
  Workflow,
  type LucideIcon,
} from 'lucide-react'

const iconRegistry: Record<string, LucideIcon> = {
  apps: AppWindow,
  boxes: Boxes,
  'credit-card': CreditCard,
  download: Download,
  'folder-tree': FolderTree,
  history: History,
  'layout-dashboard': LayoutDashboard,
  layers: Layers3,
  'list-todo': ListTodo,
  menu: Menu,
  messages: MessageSquare,
  package: Package,
  server: Server,
  settings: Settings,
  shield: ShieldCheck,
  smartphone: Smartphone,
  users: Users,
  video: Video,
  workflow: Workflow,
}

export function getNavigationIcon(icon: string | null): LucideIcon {
  if (!icon) return Circle
  return iconRegistry[icon.trim().toLowerCase()] ?? Circle
}
