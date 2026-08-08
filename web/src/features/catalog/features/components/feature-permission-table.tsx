import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { type FeaturePermission } from '../types/feature.types'
import { FeatureStatusBadge } from './feature-status-badge'

export function FeaturePermissionTable({
  permissions,
  isLoading,
}: {
  permissions: FeaturePermission[]
  isLoading?: boolean
}) {
  return (
    <div className='max-h-[28rem] overflow-y-auto border'>
      <Table>
        <TableHeader className='sticky top-0 z-10 bg-background'>
          <TableRow>
            <TableHead>Code</TableHead>
            <TableHead>Tên quyền</TableHead>
            <TableHead>Mô tả</TableHead>
            <TableHead>Trạng thái</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {isLoading
            ? Array.from({ length: 5 }).map((_, index) => (
                <TableRow key={index}>
                  {Array.from({ length: 4 }).map((__, cell) => (
                    <TableCell key={cell}>
                      <Skeleton className='h-5 w-full' />
                    </TableCell>
                  ))}
                </TableRow>
              ))
            : null}
          {!isLoading && permissions.length
            ? permissions.map((permission) => (
                <TableRow key={permission.code}>
                  <TableCell className='font-mono text-xs'>
                    {permission.code}
                  </TableCell>
                  <TableCell>{permission.name}</TableCell>
                  <TableCell className='max-w-72 whitespace-normal'>
                    {permission.description || '—'}
                  </TableCell>
                  <TableCell>
                    <FeatureStatusBadge active={permission.is_active} />
                  </TableCell>
                </TableRow>
              ))
            : null}
          {!isLoading && !permissions.length ? (
            <TableRow>
              <TableCell colSpan={4} className='h-24 text-center'>
                Tính năng chưa có quyền.
              </TableCell>
            </TableRow>
          ) : null}
        </TableBody>
      </Table>
    </div>
  )
}
