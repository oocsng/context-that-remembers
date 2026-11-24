import { describe, expect, it } from 'vitest'
import { unwrap } from './api'

const res = (status: number, statusText: string) => ({ status, statusText }) as Response

describe('unwrap', () => {
  it('returns data', async () => {
    expect(await unwrap(Promise.resolve({ data: 1, response: res(200, 'OK') }))).toBe(1)
  })
  it('throws the server detail when there is one', async () => {
    const p = unwrap(Promise.resolve({ error: { detail: 'Đang có một lượt dịch chạy.' }, response: res(409, 'Conflict') }))
    await expect(p).rejects.toThrow('Đang có một lượt dịch chạy.')
  })
  it('falls back to the status line', async () => {
    await expect(unwrap(Promise.resolve({ error: '', response: res(500, 'Internal Server Error') }))).rejects.toThrow('500 Internal Server Error')
  })
  it('passes an empty 204 through', async () => {
    expect(await unwrap(Promise.resolve({ response: res(204, 'No Content') }))).toBeUndefined()
  })
})
