import { inflateSync } from 'node:zlib'

// Reads pixels from a Playwright screenshot (PNG, 8 bit, not interlaced), so a test can look at the edge of the page
export function readPixels(png: Buffer): { width: number; height: number; at: (x: number, y: number) => [number, number, number] } {
  const width = png.readUInt32BE(16)
  const height = png.readUInt32BE(20)
  const channels = png[25] === 6 ? 4 : 3
  const chunks: Buffer[] = []
  for (let offset = 8; offset < png.length; ) {
    const length = png.readUInt32BE(offset)
    if (png.toString('ascii', offset + 4, offset + 8) === 'IDAT') chunks.push(png.subarray(offset + 8, offset + 8 + length))
    offset += 12 + length
  }
  const raw = inflateSync(Buffer.concat(chunks))
  const stride = width * channels
  const data = Buffer.alloc(height * stride)
  for (let y = 0; y < height; y++) {
    const filter = raw[y * (stride + 1)]
    for (let i = 0; i < stride; i++) {
      const value = raw[y * (stride + 1) + 1 + i]
      const left = i >= channels ? data[y * stride + i - channels] : 0
      const up = y ? data[(y - 1) * stride + i] : 0
      const upLeft = y && i >= channels ? data[(y - 1) * stride + i - channels] : 0
      const paeth = () => {
        const p = left + up - upLeft
        const [pa, pb, pc] = [Math.abs(p - left), Math.abs(p - up), Math.abs(p - upLeft)]
        return pa <= pb && pa <= pc ? left : pb <= pc ? up : upLeft
      }
      data[y * stride + i] = (value + [0, left, up, (left + up) >> 1, paeth()][filter]) & 255
    }
  }
  return { width, height, at: (x, y) => [data[y * stride + x * channels], data[y * stride + x * channels + 1], data[y * stride + x * channels + 2]] }
}

// A light pixel: white, or nearly
export const isLight = ([r, g, b]: [number, number, number]) => Math.min(r, g, b) > 200
