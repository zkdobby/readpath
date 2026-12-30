// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { useEffect, useState, type ReactNode } from "react";
import { MotionConfig } from "motion/react";
import "./tokens.css";
import "./global.css";
import { ErrorBoundary } from "./ErrorBoundary";
import { SiteFooter } from "./SiteFooter";
import { SiteHeader } from "./SiteHeader";
import { SkipLink } from "./SkipLink";
import "./Layout.css";

export function Layout({ children }: { children: ReactNode }) {
  const [hash, setHash] = useState(location.hash);
  useEffect(() => {
    const update = () => setHash(location.hash);
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <SkipLink />
      <SiteHeader />
      <main id="main" tabIndex={-1}>
        <ErrorBoundary resetKey={location.pathname + hash}>{children}</ErrorBoundary>
      </main>
      <SiteFooter />
    </MotionConfig>
  );
}
