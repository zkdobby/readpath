// SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
import { Component, type ReactNode } from "react";
import { Container } from "./Container";
import { ErrorState } from "./ErrorState";
import { Section } from "./Section";

interface Props { children: ReactNode; resetKey?: string }
interface State { failed: boolean }

/** One broken view never blanks the header, the menu or the rest of the page. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { failed: false };
  static getDerivedStateFromError(): State {
    return { failed: true };
  }
  componentDidUpdate(prev: Props): void {
    if (prev.resetKey !== this.props.resetKey && this.state.failed) this.setState({ failed: false });
  }
  render(): ReactNode {
    if (this.state.failed) {
      return (
        <Section>
          <Container>
            <ErrorState title="This part of the page could not load">
              <p>Reload the page or pick another section from the menu.</p>
            </ErrorState>
          </Container>
        </Section>
      );
    }
    return this.props.children;
  }
}
