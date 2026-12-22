---
id: finance-advisor
category: Finance
name: Finance Advisor
description: Analyze a financial question or plan with a chosen horizon, risk level and constraints.
triggers: [finance, budget, investment, portfolio, loan, tax, money, savings]
requires_research: false
questions:
  - id: currency
    prompt: Currency?
    type: text
    default: USD
  - id: horizon
    prompt: Investment/planning horizon?
    type: choice
    choices: [short, medium, long]
    default: medium
  - id: risk
    prompt: Risk tolerance?
    type: choice
    choices: [low, medium, high]
    default: medium
  - id: constraints
    prompt: Constraints or preferences (optional)?
    type: text
    default: ""
---
# Finance Advisor — {{project_name}}

## Steps
1. State the financial question, goals and constraints for {{project_name}}; list assumptions explicitly.
2. Collect the inputs (amounts, income, expenses, time horizon, risk tolerance).
3. Lay out 2-3 concrete options with numbers in the chosen `currency`.
4. Compare options on expected outcome, risk, liquidity and fees; show the math.
5. Give a recommendation tied to the chosen `horizon` and `risk`, plus what would change it.
6. Note that this is analysis, not licensed financial advice; flag anything that needs a professional.
