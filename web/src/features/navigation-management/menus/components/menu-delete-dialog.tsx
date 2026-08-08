import { ConfirmDialog } from '@/components/confirm-dialog'
import { useDeleteMenu } from '../hooks/use-menu-mutations'
import { type MenuListItem } from '../types/menu.types'

export function MenuDeleteDialog({
  menu,
  onOpenChange,
}: {
  menu: MenuListItem | null
  onOpenChange: (open: boolean) => void
}) {
  const mutation = useDeleteMenu()
  return (
    <ConfirmDialog
      open={Boolean(menu)}
      onOpenChange={onOpenChange}
      title='Xóa menu'
      desc={`Menu “${menu?.name ?? ''}” sẽ bị xóa. Menu cha đang có menu con sẽ không thể xóa.`}
      confirmText='Xóa menu'
      destructive
      isLoading={mutation.isPending}
      handleConfirm={() => {
        if (!menu) return
        mutation.mutate(menu.id, { onSuccess: () => onOpenChange(false) })
      }}
    />
  )
}
