// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
// Pathname to page component. Each page lives in src/site/pages/<Name>.tsx.
import type { ComponentType } from "react";
import { Docs } from "./pages/Docs";
import { Home } from "./pages/Home";
import { How } from "./pages/How";
import { Miners } from "./pages/Miners";
import { Pricing } from "./pages/Pricing";
import { Roadmap } from "./pages/Roadmap";
import { Scoring } from "./pages/Scoring";
import { Validators } from "./pages/Validators";

export const ROUTES: Record<string, ComponentType> = {
  "/": Home,
  "/how/": How,
  "/pricing/": Pricing,
  "/miners/": Miners,
  "/validators/": Validators,
  "/scoring/": Scoring,
  "/docs/": Docs,
  "/roadmap/": Roadmap,
};

export function pageFor(pathname: string): ComponentType {
  const p = pathname.endsWith("/") ? pathname : `${pathname}/`;
  return ROUTES[p] ?? Home;
}
