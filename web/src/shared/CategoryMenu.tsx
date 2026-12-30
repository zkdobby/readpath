// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { AnimatePresence, motion, useIsPresent } from "motion/react";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { flushSync } from "react-dom";
import { categories } from "./navigation";
import { useReducedMotion } from "./useMedia";
import "./CategoryMenu.css";

function Panel({ index, id, onChoose }: { index: number; id: string; onChoose: () => void }) {
  const present = useIsPresent();
  const instant = useReducedMotion();
  return (
    <motion.div role="menu" id={`${id}-links`} aria-labelledby={id} className="rp-menu-panel"
      inert={!present} aria-hidden={!present} initial={instant ? false : { opacity: 0, y: -6 }}
      animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -4 }}
      transition={{ duration: instant ? 0 : present ? 0.18 : 0.12, ease: "easeOut" }}>
      {categories[index]?.links.map(({ title, detail, href }) => (
        <a role="menuitem" tabIndex={-1} key={href} href={href} aria-label={title}
          aria-description={detail} onClick={onChoose}>
          <span>{title}</span>
          <small>{detail}</small>
          <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24">
            <path d={href.startsWith("https:") ? "M5 19 19 5M6 5h13v13" : "M3 12h18m-7-7 7 7-7 7"} />
          </svg>
        </a>
      ))}
    </motion.div>
  );
}

export function CategoryMenu({ onChoose }: { onChoose?: () => void }) {
  const nav = useRef<HTMLElement>(null);
  const [active, setActive] = useState<number | null>(null);
  const tapped = useRef<number | null>(null);

  function close() {
    tapped.current = null;
    setActive(null);
  }

  useEffect(() => {
    if (active === null) return;
    const outside = (event: Event) => {
      if (!nav.current?.contains(event.target as Node)) close();
    };
    const escape = (event: globalThis.KeyboardEvent) => {
      if (event.key !== "Escape") return;
      // Dismiss just the submenu when nested in the mobile dialog.
      event.preventDefault();
      if (nav.current?.contains(document.activeElement)) {
        nav.current.querySelector<HTMLButtonElement>('[aria-expanded="true"]')?.focus();
      }
      close();
    };
    document.addEventListener("keydown", escape);
    document.addEventListener("pointerdown", outside);
    document.addEventListener("click", outside);
    window.addEventListener("hashchange", close);
    return () => {
      document.removeEventListener("keydown", escape);
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("click", outside);
      window.removeEventListener("hashchange", close);
    };
  }, [active]);

  function move(event: KeyboardEvent<HTMLDivElement>, index: number) {
    const { key, currentTarget, target } = event;
    if (event.altKey || event.metaKey || event.ctrlKey) return;
    const item = (target as Element).closest<HTMLAnchorElement>('[role="menuitem"]');
    if (key === "ArrowLeft" || key === "ArrowRight") {
      event.preventDefault();
      const buttons = nav.current?.querySelectorAll<HTMLButtonElement>("button");
      const next = index + (key === "ArrowRight" ? 1 : -1);
      buttons?.[(next + categories.length) % categories.length]?.focus();
      return;
    }
    if (item && key === " ") {
      event.preventDefault();
      item.click();
      return;
    }
    const activate = !item && (key === "Enter" || key === " ");
    const letter = /^[a-z]$/i.test(key);
    if (!activate && !letter && !["ArrowDown", "ArrowUp", "Home", "End"].includes(key)) return;
    event.preventDefault();
    // An arrow after Escape must mount the links before moving focus.
    if (active !== index) flushSync(() => setActive(index));
    const links = Array.from(currentTarget.querySelectorAll<HTMLAnchorElement>("a"));
    const at = item ? links.indexOf(item) : -1;
    if (letter) {
      const ordered = [...links.slice(at + 1), ...links.slice(0, at + 1)];
      ordered.find((link) => link.ariaLabel?.toLowerCase().startsWith(key.toLowerCase()))?.focus();
    } else if (key === "ArrowUp") links.at(at <= 0 ? -1 : at - 1)?.focus();
    else if (key === "ArrowDown") links[(at + 1) % links.length]?.focus();
    else links.at(key === "End" ? -1 : 0)?.focus();
  }

  return (
    <nav className="rp-menu" ref={nav} aria-label="Main" onBlur={(event) => {
      if (!event.currentTarget.contains(event.relatedTarget)) close();
    }}>
      {categories.map(({ name }, index) => {
        const id = `nav-${name.toLowerCase()}`;
        const expanded = active === index;
        return (
          <div key={name} className="rp-menu-group" onKeyDown={(event) => move(event, index)}
            onPointerEnter={(event) => {
              if (event.pointerType === "mouse" && !expanded) {
                tapped.current = null;
                setActive(index);
              }
            }}
            onPointerLeave={(event) => {
              if (event.pointerType === "mouse" && expanded && !event.currentTarget.contains(document.activeElement)) close();
            }}>
            <button type="button" id={id} data-testid={id} className="rp-menu-trigger"
              aria-haspopup="menu" aria-expanded={expanded} aria-controls={expanded ? `${id}-links` : undefined}
              onFocus={() => { if (!expanded) setActive(index); }}
              onClick={() => {
                // Pointer focus and hover can both precede the first click.
                if (expanded && tapped.current === index) close();
                else {
                  tapped.current = index;
                  setActive(index);
                }
              }}>
              {name}
              <svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16"><path d="m4 6 4 4 4-4" /></svg>
            </button>
            <AnimatePresence>
              {expanded && <Panel key={id} index={index} id={id} onChoose={() => { close(); onChoose?.(); }} />}
            </AnimatePresence>
          </div>
        );
      })}
    </nav>
  );
}
