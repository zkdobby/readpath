// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import type { ComponentProps } from "react";
import "./Button.css";

type ButtonProps = { variant?: "primary" | "secondary" | "ghost" } & (
  | (ComponentProps<"a"> & { href: string })
  | (ComponentProps<"button"> & { href?: never })
);

export function Button({ variant = "primary", className = "", ...props }: ButtonProps) {
  const classes = `rp-button rp-button-${variant} ${className}`;
  if (props.href !== undefined) return <a className={classes} {...props} />;
  return <button type="button" className={classes} {...props} />;
}
