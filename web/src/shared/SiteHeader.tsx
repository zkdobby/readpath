// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Brand } from "./Brand";
import { Button } from "./Button";
import { CategoryMenu } from "./CategoryMenu";
import { Container } from "./Container";
import { FIX_URL } from "./navigation";
import { currentTheme, toggleTheme } from "./theme";
import { useMedia, useReducedMotion } from "./useMedia";
import "./SiteHeader.css";

function ThemeToggle() {
  const [theme, setTheme] = useState(currentTheme);
  const dark = theme === "dark";
  return (
    <Button variant="ghost" className="rp-icon" data-testid="theme-toggle" aria-label="Dark mode"
      aria-pressed={dark} title={dark ? "Use light mode" : "Use dark mode"} onClick={() => setTheme(toggleTheme())}>
      <svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24">
        {dark ? <><circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5" /></>
          : <path d="M20.8 14A9 9 0 0 1 10 3.2 9 9 0 1 0 20.8 14Z" />}
      </svg>
    </Button>
  );
}

function Drawer({ close }: { close: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const instant = useReducedMotion();
  useLayoutEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);

  return (
    <dialog ref={ref} className="rp-drawer" aria-labelledby="rp-drawer-title"
      onCancel={(event) => { event.preventDefault(); close(); }}
      onClick={(event) => { if (event.target === event.currentTarget) close(); }}>
      <motion.div className="rp-drawer-body" initial={instant ? false : { x: "100%" }}
        animate={{ x: 0 }} exit={{ x: "100%" }} transition={{ duration: instant ? 0 : 0.22, ease: "easeOut" }}>
        <div className="rp-drawer-top">
          <h2 id="rp-drawer-title">Menu</h2>
          <Button variant="ghost" className="rp-icon" aria-label="Close menu" onClick={close}>
            <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24"><path d="M5 5l14 14M5 19 19 5" /></svg>
          </Button>
        </div>
        <CategoryMenu onChoose={close} />
      </motion.div>
    </dialog>
  );
}

export function SiteHeader() {
  const compact = useMedia("(max-width: 62rem)");
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!compact) setOpen(false);
    const close = () => setOpen(false);
    window.addEventListener("hashchange", close);
    return () => window.removeEventListener("hashchange", close);
  }, [compact]);

  return (
    <header className="rp-header">
      <Container className="rp-bar">
        <Brand />
        {!compact && <CategoryMenu />}
        <div className="rp-actions">
          <ThemeToggle />
          <Button href={FIX_URL} data-testid="primary-cta">
            Fix a PDF
            <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24"><path d="M3 12h18m-7-7 7 7-7 7" /></svg>
          </Button>
          {compact && (
            <Button variant="ghost" className="rp-icon" aria-label="Open menu" aria-haspopup="dialog"
              aria-expanded={open} onClick={() => setOpen(true)}>
              <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24"><path d="M3 6h18M3 12h18M3 18h18" /></svg>
            </Button>
          )}
        </div>
      </Container>
      <AnimatePresence>{compact && open && <Drawer close={() => setOpen(false)} />}</AnimatePresence>
    </header>
  );
}
