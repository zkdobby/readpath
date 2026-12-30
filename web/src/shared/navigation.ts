// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { APP_PATH, REPO_URL } from "./config";

export const FIX_URL = `${APP_PATH}#/fix`;

export const categories = [
  {
    name: "Product",
    links: [
      { title: "Fix a PDF", href: FIX_URL, detail: "Hear the difference in your file" },
      { title: "How it works", href: "/how/", detail: "Follow the reading path across a page" },
      { title: "Pricing", href: "/pricing/", detail: "Explore plans for your document volume" },
    ],
  },
  {
    name: "Network",
    links: [
      { title: "Live subnet", href: `${APP_PATH}#/subnet`, detail: "See miner scores and recent tasks" },
      { title: "For miners", href: "/miners/", detail: "Earn TAO for better reading paths" },
      { title: "For validators", href: "/validators/", detail: "Score PDFs and set miner weights" },
      { title: "Scoring", href: "/scoring/", detail: "See what makes a reading path right" },
    ],
  },
  {
    name: "Developers",
    links: [
      { title: "Docs", href: "/docs/", detail: "Set up Readpath locally" },
      { title: "API", href: "/docs/#api", detail: "Connect your app to the gateway" },
      { title: "Run a miner", href: "/docs/#miner", detail: "Start tagging PDFs on the subnet" },
      { title: "GitHub", href: REPO_URL, detail: "Browse the Readpath source" },
    ],
  },
  {
    name: "Company",
    links: [
      { title: "Roadmap", href: "/roadmap/", detail: "See what comes next for Readpath" },
      { title: "Why now", href: "/#why", detail: "Plan for ADA Title II deadlines" },
    ],
  },
];
