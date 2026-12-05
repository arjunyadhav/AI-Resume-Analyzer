import assert from 'node:assert/strict'
import { afterEach, describe, it, mock } from 'node:test'
import { fileError, MAX_FILE, requestAnalysis } from './api.js'

const originalFetch = globalThis.fetch
afterEach(() => { globalThis.fetch = originalFetch })

describe('file validation', () => {
  it('accepts both formats case-insensitively', () => {
    assert.equal(fileError({ name: 'a.PDF', size: 5 }), '')
    assert.equal(fileError({ name: 'a.docx', size: MAX_FILE }), '')
  })
  it('rejects other formats, empty files and large uploads', () => {
    assert.match(fileError({ name: 'a.txt', size: 10 }), /PDF or DOCX/)
    assert.match(fileError({ name: 'a.pdf', size: 0 }), /empty/)
    assert.match(fileError({ name: 'a.pdf', size: MAX_FILE + 1 }), /5 MB/)
  })
})

describe('analysis API', () => {
  const resume = new File(['example'], 'sample.pdf')
  it('posts the original file and description', async () => {
    const fetch = mock.fn(async () => new Response(JSON.stringify({ ats_score: 72 })))
    globalThis.fetch = fetch
    assert.deepEqual(await requestAnalysis('/api/analyze', resume, 'Python'), { ats_score: 72 })
    const options = fetch.mock.calls[0].arguments[1]
    assert.equal(options.method, 'POST')
    assert.equal(options.body.get('resume').name, 'sample.pdf')
    assert.equal(options.body.get('job_description'), 'Python')
  })
  it('surfaces server validation errors', async () => {
    globalThis.fetch = async () => new Response('{"detail":"Unreadable résumé"}', { status: 422 })
    await assert.rejects(requestAnalysis('/api/analyze', resume, ''), /Unreadable résumé/)
  })
  it('returns the PDF report as a blob', async () => {
    globalThis.fetch = async () => new Response('%PDF-1.4', { headers: { 'Content-Type': 'application/pdf' } })
    assert.equal((await requestAnalysis('/api/report', resume, '')).type, 'application/pdf')
  })
})

