import { expect, test } from '@playwright/test'
import { readFile } from 'node:fs/promises'

const resume = {
  name: 'sample.pdf',
  mimeType: 'application/pdf',
  buffer: (() => {
    const stream = 'BT /F1 12 Tf 30 750 Td 16 TL (Taylor Example) Tj T* (taylor@example.com) Tj T* (Technical Skills) Tj T* (Python, SQL, NLP) Tj T* (Selected Projects) Tj T* (Built a classifier using 500 records.) Tj ET'
    const objects = [
      '<< /Type /Catalog /Pages 2 0 R >>',
      '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
      '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
      '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
      '<< /Length ' + stream.length + ' >>\nstream\n' + stream + '\nendstream',
    ]
    let pdf = '%PDF-1.4\n'
    const offsets = ['0000000000 65535 f ']
    for (const [index, object] of objects.entries()) {
      offsets.push(String(pdf.length).padStart(10, '0') + ' 00000 n ')
      pdf += (index + 1) + ' 0 obj\n' + object + '\nendobj\n'
    }
    const start = pdf.length
    pdf += 'xref\n0 6\n' + offsets.join('\n') + '\ntrailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n' + start + '\n%%EOF\n'
    return Buffer.from(pdf)
  })(),
}

test('analyzes a PDF and downloads its report in a mobile dark theme', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.emulateMedia({ colorScheme: 'light' })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Resume analysis' })).toBeVisible()
  await page.getByRole('button', { name: 'Switch to dark mode' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390)
  await page.getByLabel('Résumé', { exact: true }).setInputFiles(resume)
  await page.getByLabel('Job description').fill('Required: Python and Docker. Preferred: Kubernetes.')
  await page.getByRole('button', { name: 'Analyze résumé' }).click()
  await expect(page.getByRole('heading', { name: 'ATS score breakdown' })).toBeVisible()
  await expect(page.locator('.chip.gap').filter({ hasText: 'Docker' })).toBeVisible()
  await expect(page.locator('.chip.gap').filter({ hasText: 'Kubernetes' })).toBeVisible()

  const download = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Download PDF report' }).click()
  const report = await download
  expect(report.suggestedFilename()).toBe('resume-analysis.pdf')
  expect((await readFile(await report.path())).subarray(0, 5).toString()).toBe('%PDF-')
})

test('rejects a non-PDF upload and displays server validation failures', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel('Résumé', { exact: true }).setInputFiles({ ...resume, name: 'sample.txt' })
  await expect(page.getByRole('alert')).toHaveText('Choose a PDF or DOCX file.')
  await page.getByLabel('Résumé', { exact: true }).setInputFiles({ ...resume, buffer: Buffer.from('fake pdf') })
  await page.getByRole('button', { name: 'Analyze résumé' }).click()
  await expect(page.getByRole('alert')).toHaveText('The file is not a valid PDF.')
})

