// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import * as api from "../shared/api";
import type { Reading } from "../shared/types";
import { FixPage } from "./FixPage";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function drop(...files: File[]) {
  fireEvent.drop(screen.getByTestId("upload-input").closest("label")!, { dataTransfer: { files } });
}

it("rejects multiple files, a false PDF header and oversized files before sending anything", async () => {
  vi.spyOn(api, "getSamples").mockResolvedValue({ source: "live", data: { samples: [] } });
  const upload = vi.spyOn(api, "remediateFile");
  render(<FixPage />);
  await screen.findByTestId("upload-input");
  const fake = new File(["text"], "report.pdf", { type: "application/pdf" });
  drop(fake, fake);
  expect(await screen.findByText(/one PDF at a time/)).toBeTruthy();
  drop(fake);
  expect(await screen.findByText(/not a PDF/)).toBeTruthy();
  drop(new File([new Uint8Array(api.MAX_UPLOAD_BYTES + 1)], "large.pdf"));
  expect(await screen.findByText(/too large/)).toBeTruthy();
  expect(screen.queryByTestId("run-remediate")).toBeNull();
  expect(upload).not.toHaveBeenCalled();
});

it("waits for the action, recovers from a gateway outage and flags one-based pages without inventing a score", async () => {
  vi.spyOn(api, "getSamples").mockResolvedValue({ source: "live", data: { samples: [] } });
  const reading: Reading = {
    tagged: true, utterances: [], page_sizes: [[100, 200], [100, 200]], heard_ops: 0, total_ops: 0,
    checks: { tagged: true, marked: true, title: true, language: true },
  };
  const upload = vi.spyOn(api, "remediateFile").mockRejectedValueOnce(new api.ApiError("offline"))
    .mockResolvedValueOnce({ source: "live", data: {
      before: reading, after: reading, source: "subnet", status: "done", miners: [], best_uid: null,
      pages: 2, page_urls: [], job: "test", tagged_url: "/api/jobs/test/tagged.pdf",
      confidence: [{ page: 0, confidence: null, flagged: false }, { page: 1, confidence: 0.7, flagged: true }],
    } });
  render(<FixPage />);
  await screen.findByTestId("upload-input");
  const file = new File(["%PDF-1.7"], "budget.pdf");
  drop(file);
  const action = await screen.findByTestId("run-remediate");
  expect(upload).not.toHaveBeenCalled();
  fireEvent.click(action);
  expect((await screen.findByRole("alert")).textContent).toContain("unreachable");
  fireEvent.click(action);
  expect(await screen.findByText("A person should check page 2.")).toBeTruthy();
  expect(screen.getByText(/original passes all four checks/)).toBeTruthy();
  expect(screen.getByText(/Responses from testnet miners/)).toBeTruthy();
  expect(screen.queryByRole("heading", { name: "How closely does the reading match?" })).toBeNull();
  expect(upload).toHaveBeenLastCalledWith(file);
});
