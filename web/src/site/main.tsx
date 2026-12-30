// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Layout } from "../shared/Layout";
import { pageFor } from "./routes";

const Page = pageFor(window.location.pathname);
const root = document.getElementById("root");
if (root) {
  createRoot(root).render(
    <StrictMode>
      <Layout>
        <Page />
      </Layout>
    </StrictMode>,
  );
}
