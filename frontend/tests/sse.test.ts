import { describe, expect, it } from "vitest";
import { SSEParser } from "../src/services/sse";

describe("SSEParser", () => {
  it("parses events split across chunks", () => {
    const p = new SSEParser<{ type: string; text?: string }>();
    expect(p.feed('data: {"type":"tok')).toEqual([]);
    expect(p.feed('en","text":"¡Hola"}\n\ndata: {"type":"done"}\n')).toEqual([{ type: "token", text: "¡Hola" }]);
    expect(p.feed("\n")).toEqual([{ type: "done" }]);
  });

  it("handles CRLF and ignores comments", () => {
    const p = new SSEParser();
    expect(p.feed(': ping\r\n\r\ndata: {"a":1}\r\n\r\n')).toEqual([{ a: 1 }]);
  });
});
