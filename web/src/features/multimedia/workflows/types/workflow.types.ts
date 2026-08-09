export type MultimediaWorkflow = {
  name: string
  type: string
  version: string
  status: string
  updated_at: string
}

export type MultimediaWorkflowListResponse = {
  items: MultimediaWorkflow[]
}
