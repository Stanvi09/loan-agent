# Loan Agent

[![tests](https://github.com/Stanvi09/loan-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/Stanvi09/loan-agent/actions/workflows/tests.yml)

An AI agent that answers questions about farm loans in India. The model decides which tool to use, Python does the maths, and every rupee amount is checked before the user sees it.

Built with LangChain and Llama 3.2. It runs on your own computer through Ollama, so it needs no API key and loan details stay on your machine.

> **Status: in progress.** The agent, tools and automated tests are in place. Results from the 20-question evaluation with the real model will be added here.

## Why I built it

Language models can explain a loan well, but they can also state a wrong number with confidence. For someone deciding whether to borrow ₹6 lakh, that is a serious mistake. I wanted to see how much freedom I could give a model without letting it invent an amount.

## How it works

```mermaid
flowchart TD
    Q[Question] --> M[Llama 3.2 chooses the next step]
    M -->|needs a number or a document| T[Python tool runs]
    T -->|result| M
    M -->|something is missing| A[Asks the user]
    M -->|has an answer| C{Is every rupee amount<br/>from a tool or the user?}
    C -->|yes| S[Show the answer]
    C -->|no, first time| M
    C -->|no, second time| B[Block it and show a safe message]
```

### Tools

| Tool | What it does |
|---|---|
| `calculate_emi` | Works out the monthly payment, total interest and total repayment |
| `check_affordability` | Shows the money left each month in a normal year, and if income falls by 25% or 40% |
| `compare_schemes` | Estimates what five government schemes could save |
| `read_loan_document` | Reads the terms in a loan PDF and gives their page numbers |

### Example

For a ₹6 lakh loan at 9% over 5 years, with a yearly income of ₹3.6 lakh and monthly costs of ₹12,000, `check_affordability` returns:

| Income | EMI | Money left each month |
|---|---|---|
| Normal year | ₹12,455 | ₹5,545 |
| Falls by 25% | ₹12,455 | -₹1,955 |
| Falls by 40% | ₹12,455 | -₹6,455 |

If the model then wrote "Your EMI is ₹13,000", the number check would reject the answer, because no tool returned that amount.

## Quick start

You need Python 3.11 or newer and [Ollama](https://ollama.com).

```bash
git clone https://github.com/Stanvi09/loan-agent.git
cd loan-agent
pip install -r requirements.txt
ollama pull llama3.2
python agent.py
```

Then try:

- `What is the EMI on a 6 lakh loan at 11.5% for 5 years?`
- `Read sample_loan_letter.pdf and tell me my EMI.`
- `I earn 5 lakh a year and spend 15000 a month. Can I afford 6 lakh at 11.5% for 5 years?`

To use another Ollama model that supports tool calling, set `LOAN_AGENT_MODEL` to its name.

## Safety choices

- **No maths by the model.** Calculations happen in ordinary Python functions that can be tested.
- **Amounts are checked.** An unsupported amount gets one retry. After that, the answer is blocked.
- **Limited steps.** The agent stops if it keeps calling tools without answering.
- **Limited file access.** It can only read PDFs in the `samples` folder.
- **No loan advice.** It is told to explain the numbers and leave the decision to the person.

## Tests and evaluation

```bash
python -m pytest        # 20 tests, no AI model needed
python -m evals.run     # asks the real model 20 questions
```

The tests use a scripted stand-in for the model, so they check the tools, the number check, retries and memory in the same way every time. The evaluation checks what the tests can't: whether the real model picks the right tools and gives the right amount.

## Project structure

```
agent.py          The agent loop, prompt, retry and command line
tools.py          The four tools the model can call
number_check.py   Finds amounts that no tool or user provided
engine/           Loan, scheme and PDF logic
evals/            20 questions and the scoring script
tests/            Automated tests
samples/          A made-up loan letter to try
```

The code in `engine/` comes from [KuberKet](https://github.com/Stanvi09/KuberKet), my voice loan advisor for farmers. KuberKet follows fixed conversation rules. In this project, a language model chooses the steps.

## Limits

- The number check covers rupee amounts. It doesn't check percentages, or whether the words around an amount are right.
- Scheme comparison supports three crops: paddy, wheat and maize.
- Scheme terms were last checked on 9 November 2026. Confirm them with a bank or the official scheme page.
- This is a learning project, not financial advice.

## Author

**Tanvi Sadashiv**, Computer Science student at RV College of Engineering, Bengaluru

[GitHub](https://github.com/Stanvi09) · [LinkedIn](https://linkedin.com/in/tanvi-sadashiv-3713ba381)
