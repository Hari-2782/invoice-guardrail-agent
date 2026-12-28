# Security Policy

## Scope Boundaries
This project is a demonstration Accounts Payable reconciliation agent. Do not connect it to live banking APIs or production email relays without full authentication, audit storage, and multi-party approval workflows.

## Known Threat Mitigations
- Indirect prompt injection inside invoice `notes`
- Arbitrary SQL execution attempts
- Arbitrary Python expression evaluation in calculator
- Runaway token/step loops
- Unconfirmed irreversible external actions
