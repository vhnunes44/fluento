/** Parser incremental de Server-Sent Events (para respostas de POST via fetch). */
export class SSEParser<T = unknown> {
  private buffer = "";

  feed(chunk: string): T[] {
    this.buffer += chunk.replace(/\r\n/g, "\n");
    const out: T[] = [];
    let idx: number;
    while ((idx = this.buffer.indexOf("\n\n")) >= 0) {
      const block = this.buffer.slice(0, idx);
      this.buffer = this.buffer.slice(idx + 2);
      const data = block
        .split("\n")
        .filter((l) => l.startsWith("data:"))
        .map((l) => l.slice(5).replace(/^ /, ""))
        .join("\n");
      if (data) out.push(JSON.parse(data) as T);
    }
    return out;
  }
}

export async function* readSSE<T>(resp: Response): AsyncGenerator<T> {
  if (!resp.body) return;
  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  const parser = new SSEParser<T>();
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    for (const ev of parser.feed(decoder.decode(value, { stream: true }))) yield ev;
  }
}
