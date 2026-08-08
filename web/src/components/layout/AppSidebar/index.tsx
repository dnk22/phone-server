import { useLayout } from '@/context/layout-provider'
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarMenu,
  SidebarMenuSkeleton,
  SidebarHeader,
  SidebarRail,
} from '@/components/ui/sidebar'
import { AppTitle } from './AppTitle'
import { NavGroup } from './NavGroup'
import { useNavigationGroups } from './use-navigation-groups'

export function AppSidebar() {
  const { collapsible, variant } = useLayout()
  const { groups, isLoading } = useNavigationGroups()
  return (
    <Sidebar collapsible={collapsible} variant={variant}>
      <SidebarHeader>
        <AppTitle />
      </SidebarHeader>
      <SidebarContent>
        {isLoading ? (
          <SidebarGroup>
            <SidebarMenu>
              {Array.from({ length: 15 }).map((_, index) => (
                <SidebarMenuSkeleton key={index} showIcon />
              ))}
            </SidebarMenu>
          </SidebarGroup>
        ) : (
          groups.map((props, index) => (
            <NavGroup key={`${props.title}-${index}`} {...props} />
          ))
        )}
      </SidebarContent>
      <SidebarRail />
    </Sidebar>
  )
}
