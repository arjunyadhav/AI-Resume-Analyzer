export const MAX_FILE = 5 * 1024 * 1024
export const MAX_DESCRIPTION = 12000

export function fileError(file) {
  if (!file || !/\.(pdf|docx)$/i.test(file.name)) return 'Choose a PDF or DOCX file.'
  if (!file.size) return 'The selected file is empty.'
  if (file.size > MAX_FILE) return 'The selected file is larger than 5 MB.'
  return ''
}

export async function requestAnalysis(path, file, description, signal) {
  const body = new FormData()
  body.set('resume', file)
  body.set('job_description', description)
  const response = await fetch(path, { method: 'POST', body, signal })
  if (!response.ok) {
    const problem = await response.json().catch(() => null)
    throw new Error(typeof problem?.detail === 'string' ? problem.detail : 'The request failed. Try again.')
  }
  return path === '/api/report' ? response.blob() : response.json()
}

