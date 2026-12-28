export type Stock = Readonly<{ left: number }>

export async function readStock(response: Response): Promise<Stock> {
  if (!response.ok) throw new Error("HTTP " + response.status)
  return parse(await response.json())
}

export function parse(input: unknown): Stock {
  if (typeof input !== "object" || input === null || !("left" in input) ||
      typeof input.left !== "number" || !Number.isSafeInteger(input.left) || input.left < 0) {
    throw new TypeError("invalid")
  }
  return { left: input.left }
}

export function latest(commit: (value: Stock) => void) {
  let generation = 0
  return async (request: Promise<unknown>) => {
    const current = ++generation
    let response: unknown
    try {
      response = await request
    } catch (error) {
      if (generation === current) throw error
      return
    }
    if (generation === current) commit(parse(response))
  }
}
