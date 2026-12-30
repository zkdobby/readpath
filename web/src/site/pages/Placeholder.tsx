// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { Container } from "../../shared/Container";
import { Section } from "../../shared/Section";

export function Placeholder() {
  return (
    <Section>
      <Container><h1>{document.title}</h1></Container>
    </Section>
  );
}
