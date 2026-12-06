# 04. Add runtime dependencies deliberately

## Context
- Users at lenders often work in locked-down environments where every new package needs approval, so each runtime dependency has a real cost.
- Some features are better built on established, well-tested libraries than written from scratch.

## Decision
- Add a runtime dependency only when its benefit clearly outweighs the cost of installing and approving it.
- Record each runtime dependency, and why it was chosen, in its own decision record.
- Keep development tools (pytest, Hypothesis, ruff, mypy) in the `dev` dependency group, never in runtime dependencies.

## Alternatives considered
- **Standard library only, permanently:** simplest to install, but would mean rewriting functionality that established libraries already provide well.
- **Adding dependencies freely:** quick, but every package adds install size, approval effort and the risk of breaking changes outside our control.

## Consequences
- Every runtime dependency in `pyproject.toml` can be traced to a decision record explaining it.
- Users can see why each package is needed when asking for approval to install the library.
