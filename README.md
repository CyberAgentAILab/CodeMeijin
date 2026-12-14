<div align="center">

# CodeMeijin

**Understand the code. Review the change. Keep moving.**

Help your coding agent write code you can understand and change.

[![Claude Code plugin](https://img.shields.io/badge/Claude_Code-plugin-D97757)](#install)
[![Codex plugin](https://img.shields.io/badge/Codex-plugin-black)](#install)
<!-- x-release-please-start-version -->
[![Version](https://img.shields.io/static/v1?label=version&message=10.10.0&color=blue)](CHANGELOG.md)
<!-- x-release-please-end -->
[![License: MIT + CC BY 4.0](https://img.shields.io/badge/license-MIT_%2B_CC_BY_4.0-green)](#license)

[Install in two steps](#install) · [See an example](#see-it-work) · [Documentation](https://cyberagentailab.github.io/CodeMeijin/)

</div>

## Code that stays understandable

CodeMeijin gives Claude Code and Codex coding guidelines for maintainable code.

- **Find your way around.** Focused functions and less nesting make behavior easier to follow.
- **Review changes with confidence.** Clear responsibilities and dependencies help you see what a change affects.
- **Get guidance while you work.** Your agent receives rules and guidance for fixing problems as it writes code.

## Install

After setup, prompt Claude Code or Codex as usual.
With `uv` installed, the plugin automatically checks Python files the agent edits with supported tools and reports any findings to the agent.

**Claude Code**

```text
/plugin marketplace add CyberAgentAILab/CodeMeijin
/plugin install codemeijin@codemeijin --scope local
```

**Codex**

```bash
codex plugin marketplace add CyberAgentAILab/CodeMeijin
codex plugin add codemeijin@codemeijin
```

In the Codex CLI, open `/hooks`. Review and trust the following hooks from the plugin.

<!-- codex-hook-trust-list:start -->

- `SessionStart` (`codex-session-start.sh`)
- `PostToolUse` (`codex-check-quality.sh`)

<!-- codex-hook-trust-list:end -->

See the [setup guide](docs/index.md#1-install-the-plugin) for Python checks and requirements.

### Run the Python checker from a checkout

Install Python and [`uv`](https://docs.astral.sh/uv/getting-started/installation/).
From the repository root, run these commands to check a bundled Python example.

<!-- checker-quickstart -->
```bash
uv sync --locked --no-dev
uv run --locked --no-dev check-quality \
  examples/quality-analysis/smell_c1_oversized_function/compliant_sequential_statements.py
```

The checker prints the following output:

<!-- checker-quickstart-output -->
```text
No violations found.
```

## See it work

### ❌ Before — the agent writes this

The code works. It is also hard to read and hard to change.

```python
def process(orders, tax, discount, currency, region, verbose):
    total = 0
    lines = []
    for o in orders:
        if o["status"] == "paid":
            if o["region"] == region:
                if o["amount"] > 0:
                    amt = o["amount"] * (1 + tax) - discount
                    total += amt
                    lines.append(f"{o['id']}: {amt:.2f} {currency}")
    if verbose:
        print("\n".join(lines))
    report = "\n".join(lines)
    report = report + f"\nTOTAL: {total:.2f} {currency}"
    print(report)
    return {"total": total, "lines": lines, "currency": currency}
```

### 🔍 Report — CodeMeijin checks the file

With Claude Code, CodeMeijin checks the file after the agent edits it and returns a report:

```text
[SMELL-C1] CRITICAL error  orders.py:1  process
    15 statements (threshold: 10)
    fix: docs/transformations/T1.md
[SMELL-H1] HIGH error  orders.py:1  process
    6 parameters (threshold: 5)
    fix: docs/transformations/T14.md
[SMELL-H2] HIGH error  orders.py:1  process
    nesting depth 4 (threshold: 3)
    fix: docs/transformations/T3.md
```

### ✅ After — the agent fixes it

The agent restructures the code to improve its readability and maintainability:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Pricing:
    tax_rate: float
    discount: float


@dataclass(frozen=True)
class Order:
    order_id: str
    status: str
    region: str
    amount: float


def is_billable(order: Order, region: str) -> bool:
    return (
        order.status == "paid"
        and order.region == region
        and order.amount > 0
    )


def charged_amount(order: Order, pricing: Pricing) -> float:
    return order.amount * (1 + pricing.tax_rate) - pricing.discount


def summarize_region(
    orders: list[Order], region: str, pricing: Pricing
) -> float:
    billable = [order for order in orders if is_billable(order, region)]
    return sum(charged_amount(order, pricing) for order in billable)
```

## Learn more

- 📚 [Full documentation](https://cyberagentailab.github.io/CodeMeijin/)
- Guides: [Python](https://cyberagentailab.github.io/CodeMeijin/python/) · [TypeScript](https://cyberagentailab.github.io/CodeMeijin/typescript/) · [Git](https://cyberagentailab.github.io/CodeMeijin/git/)
- One page per problem and one page per fix: [Smell Taxonomy](https://cyberagentailab.github.io/CodeMeijin/smells/) · [Transformations](https://cyberagentailab.github.io/CodeMeijin/transformations/)

## License

Two licenses apply, split by what the file is rather than by where it sits.

- **[CC BY 4.0](LICENSE-docs)** covers the prose in [`docs/`](docs/).
- **[MIT](LICENSE)** covers everything else, every code example inside
  [`docs/`](docs/) included.

Copying a rule file out of [`.claude/rules/`](.claude/rules/) into another
repository, or a code example out of a guideline, carries the MIT terms alone. Quoting or translating
the prose requires attribution under CC BY 4.0: credit CyberAgent AI Lab, link
to the original page and to the license, and mark your changes while keeping
any earlier change notes. Section 3 of [LICENSE-docs](LICENSE-docs) states the
full terms.

© 2025–2026 CyberAgent AI Lab

Public issues and pull requests are closed to contributions.
