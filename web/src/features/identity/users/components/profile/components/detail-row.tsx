export function DetailRow({ label, value }: { label: string; value: string }) {
  return (
    <div className='grid grid-cols-3 gap-4 p-4'>
      <div className='text-sm font-medium'>{label}</div>
      <div className='col-span-2 text-sm text-muted-foreground'>{value}</div>
    </div>
  )
}
