// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { Brand } from "./Brand";
import { Container } from "./Container";
import { PathLine } from "./PathLine";
import { NETUID, NETWORK } from "./config";
import { categories } from "./navigation";
import "./SiteFooter.css";

export function SiteFooter() {
  return (
    <footer className="rp-footer">
      <Container>
        <div className="rp-footer-grid">
          <div className="rp-signature">
            <Brand />
            <PathLine viewBox="0 0 148 24" points={[[2, 12], [34, 12], [41, 4], [73, 4], [57, 20], [89, 20], [97, 12], [146, 12]]} />
          </div>
          <nav aria-label="Footer">
            {categories.map(({ name, links }) => (
              <div key={name}>
                <h2>{name}</h2>
                {links.map(({ href, title }) => <a key={href} href={href}>{title}</a>)}
              </div>
            ))}
          </nav>
        </div>
        <div className="rp-credits">
          <span>Source-available under <code>LicenseRef-zkasuran-SAND-1.0</code></span>
          <span>Bittensor {NETWORK}{NETUID !== null && ` · NetUID ${NETUID}`}</span>
        </div>
      </Container>
    </footer>
  );
}
