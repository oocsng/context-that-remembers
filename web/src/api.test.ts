import { describe, expect, it } from 'vitest'
import { sidecarDown, unwrap, uploadForm } from './api'

const res = (status: number, statusText: string) => ({ status, statusText }) as Response

describe('unwrap', () => {
  it('returns data', async () => {
    expect(await unwrap(Promise.resolve({ data: 1, response: res(200, 'OK') }))).toBe(1)
  })
  it('throws the server detail when there is one', async () => {
    const p = unwrap(Promise.resolve({ error: { detail: 'Đang có một lượt dịch chạy.' }, response: res(409, 'Conflict') }))
    await expect(p).rejects.toThrow('Đang có một lượt dịch chạy.')
  })
  it('tags the error with the HTTP status, which routes a missing sidecar', async () => {
    const p = unwrap(Promise.resolve({ error: { detail: 'x' }, response: res(503, 'Service Unavailable') }))
    const e = await p.catch((e: unknown) => e)
    expect(sidecarDown(e)).toBe(true)
    expect(sidecarDown(new Error('x'))).toBe(false)
    expect(sidecarDown(Object.assign(new Error('x'), { status: 502 }))).toBe(false)
  })
  it('falls back to the status line', async () => {
    await expect(unwrap(Promise.resolve({ error: '', response: res(500, 'Internal Server Error') }))).rejects.toThrow('500 Internal Server Error')
  })
  it('passes an empty 204 through', async () => {
    expect(await unwrap(Promise.resolve({ response: res(204, 'No Content') }))).toBeUndefined()
  })
})

describe('uploadForm', () => {
  it('repeats files and carries the title', () => {
    const files = [new File(['a'], '1.png'), new File(['b'], '2.png')]
    const form = uploadForm('Thử', files)
    expect(form.getAll('files').map((f) => (f as File).name)).toEqual(['1.png', '2.png'])
    expect(form.get('title')).toBe('Thử')
  })
})
