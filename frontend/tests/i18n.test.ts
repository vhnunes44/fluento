import { describe, expect, it } from "vitest";
import { dictionaries, translator } from "../src/i18n";

describe("i18n", () => {
  it("defaults to European Portuguese strings", () => {
    expect(translator("pt-PT")("send")).toBe("Enviar");
  });
  it("every language defines every key", () => {
    const keys = Object.keys(dictionaries["pt-PT"]).sort();
    for (const d of Object.values(dictionaries)) expect(Object.keys(d).sort()).toEqual(keys);
  });
});
