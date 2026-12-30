// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import "./SkipLink.css";

export function SkipLink() {
  return (
    <a className="rp-skip" href="#main" onClick={(event) => {
      // A fragment navigation would replace the app's current hash route.
      event.preventDefault();
      const main = document.getElementById("main");
      main?.focus({ preventScroll: true });
      main?.scrollIntoView({ block: "start" });
    }}>Skip to main content</a>
  );
}
