// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { describe, expect, it } from "vitest";
import { ApiError, checkReading, resolveUrl } from "../shared/api";

describe("api guards", () => {
  it("accepts a reading with utterances and boxes", () => {
    expect(() => checkReading({ utterances: [{ role: "P", text: "x", page: 0, boxes: [] }], page_sizes: [] })).not.toThrow();
  });
  it("rejects a malformed reading", () => {
    expect(() => checkReading({ utterances: [{ role: 1 }] })).toThrow(ApiError);
    expect(() => checkReading(null)).toThrow(ApiError);
  });
  it("only resolves gateway and fixture urls", () => {
    expect(resolveUrl("/fixtures/a.png")).toBe("/fixtures/a.png");
    expect(resolveUrl("/api/jobs/x/pages/0.png")).toContain("/api/jobs/x/pages/0.png");
    expect(() => resolveUrl("https://evil.example/x")).toThrow(ApiError);
  });
});
