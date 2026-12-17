import { describe, expect, it } from "vitest";
import { EndOfSpeechDetector, rmsDb } from "../src/services/audio";

describe("EndOfSpeechDetector", () => {
  it("emits start then end after hangover of silence", () => {
    const d = new EndOfSpeechDetector(-45, 300);
    expect(d.push(-80, 20)).toBeNull();
    expect(d.push(-20, 20)).toBe("start");
    expect(d.push(-20, 20)).toBeNull();
    const evs = Array.from({ length: 20 }, () => d.push(-80, 20));
    expect(evs.filter(Boolean)).toEqual(["end"]);
  });
  it("rmsDb of silence is very low and of full scale is ~0", () => {
    expect(rmsDb(new Float32Array(100))).toBeLessThan(-100);
    expect(rmsDb(new Float32Array(100).fill(1))).toBeCloseTo(0, 1);
  });
});
