import { ConfirmDialog } from '@/components/confirm-dialog'
import { useDeleteMenuGroup } from '../hooks/use-menu-group-mutations'
import { type MenuGroupListItem } from '../types/menu-group.types'

export function MenuGroupDeleteDialog({
  group,
  onOpenChange,
}: {
  group: MenuGroupListItem | null
  onOpenChange: (open: boolean) => void
}) {
  const mutation = useDeleteMenuGroup()
  return (
    <ConfirmDialog
      open={Boolean(group)}
      onOpenChange={onOpenChange}
      title='Xóa nhóm menu'
      desc={`Nhóm “${group?.group_name ?? ''}” sẽ bị xóa. Thao tác sẽ bị từ chối nếu nhóm đang được menu sử dụng.`}
      confirmText='Xóa nhóm'
      destructive
      isLoading={mutation.isPending}
      handleConfirm={() => {
        if (!group) return
        mutation.mutate(group.group_code, {
          onSuccess: () => onOpenChange(false),
        })
      }}
    />
  )
}
