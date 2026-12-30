// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { StrictMode, useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { FixPage } from "./FixPage";
import { Layout } from "../shared/Layout";
import { Subnet } from "./subnet/Subnet";
import { Task } from "./subnet/Task";
import { parseSubnetRoute } from "./subnet/metrics";

function App() {
  const [hash, setHash] = useState(location.hash);
  const previous = useRef(hash);
  const route = parseSubnetRoute(hash);
  useEffect(() => {
    const navigate = () => setHash(location.hash);
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);
  const title = !route ? "Fix a PDF" : route.page === "subnet" ? "Miner leaderboard" : "Compare readings";
  useLayoutEffect(() => {
    document.title = `${title} | Readpath`;
    if (previous.current === hash) return;
    previous.current = hash;
    // Focus the new view after React replaces the old one. A modal drawer keeps
    // main inert until its exit animation finishes and the dialog closes.
    const focus = () => {
      document.getElementById("main")?.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    };
    const drawer = document.querySelector("dialog[open]");
    if (!drawer) return focus();
    drawer.addEventListener("close", focus, { once: true });
    return () => drawer.removeEventListener("close", focus);
  }, [hash, title]);
  if (route?.page === "subnet") return <Subnet />;
  if (route) return <Task id={route.page === "task" ? route.id : undefined} />;
  return <FixPage />;
}

const root = document.getElementById("root");
if (root) createRoot(root).render(<StrictMode><Layout><App /></Layout></StrictMode>);
