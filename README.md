<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/header-dark.svg">
  <img alt="Loan Agent: an AI agent for farm loans that checks every rupee amount" src=".github/assets/header-light.svg" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/stats-dark.svg">
  <img alt="20 tests passing. 4 tools it can choose. 1 retry, then blocked. 0 API keys needed." src=".github/assets/stats-light.svg" width="100%">
</picture>

<br>

## 01 &nbsp; Why this exists

A language model can explain a loan clearly and still get the amount wrong, with total confidence. For someone deciding whether to borrow ₹6 lakh, that is a serious mistake.

My voice advisor [KuberKet](https://github.com/Stanvi09/KuberKet) avoids the problem by following fixed conversation rules. Loan Agent asks the next question: **how much freedom can a model have without inventing a number?**

## 02 &nbsp; What it does

You ask about a farm loan in your own words. The model decides which tool it needs, uses the result to choose the next step, and asks you when something is missing.

| Tool | What it answers |
|---|---|
| **`calculate_emi`** | the monthly payment, total interest and total repayment |
| **`check_affordability`** | what's left each month in a normal year, and if income falls 25% or 40% |
| **`compare_schemes`** | what five government schemes could save: KCC, PMFBY, PM-KISAN, AIF and SMAM |
| **`read_loan_document`** | what a loan PDF actually says, with page numbers |

Take ₹6 lakh at 11.5% for 5 years, with a yearly income of ₹5 lakh and monthly costs of ₹15,000. `check_affordability` returns:

| Income | EMI | Left each month |
|---|---:|---:|
| Normal year | ₹13,196 | ₹13,471 |
| Falls 25% | ₹13,196 | ₹3,054 |
| Falls 40% | ₹13,196 | **-₹3,196** |

## 03 &nbsp; The one rule

> **Every rupee amount needs a source.**
> Before an answer is shown, each amount in it must match a tool result or something the user said. If one doesn't, the model gets one retry. If it's still wrong, the answer is blocked.

## 04 &nbsp; How it's built

```mermaid
flowchart LR
    Q["Your question"] --> M["Llama 3.2<br/>chooses the next step"]
    M -->|"picks a tool"| T["Four Python tools"]
    T --> E["Loan, scheme<br/>and PDF engine"]
    E -->|"result"| M
    M -->|"draft answer"| C{"Does every amount<br/>have a source?"}
    C -->|"yes"| A["Answer"]
    C -->|"no, first time"| M
    C -->|"no, again"| B["Blocked"]
```

| Module | Responsibility |
|---|---|
| `agent.py` | The LangChain agent, its instructions, the retry and the command line |
| `tools.py` | The four tools, and the descriptions the model reads to choose between them |
| `number_check.py` | Finds rupee amounts that no tool or user provided |
| `engine/` | EMI, affordability, scheme and PDF logic, taken from KuberKet |
| `evals/` | 20 questions that score the real model |

## 05 &nbsp; Decisions I'd defend in an interview

- **The model never does maths.** It chooses a tool and explains the result. The calculation is ordinary Python, so it can be tested.
- **Check the answer, don't just instruct the model.** The prompt says never to guess a number. The check runs anyway, because a prompt is a request and code is a guarantee.
- **It runs on your own computer.** Llama 3.2 runs through Ollama, so there's no API key, no usage limit, and loan details stay on the laptop.
- **Tests and evaluation are separate.** Tests use a scripted stand-in for the model, so they give the same result every time. The evaluation asks the real model and measures how often it picks the right tool.
- **It explains, it doesn't advise.** The agent is told never to say "take this loan". It shows the numbers and leaves the decision to the person.

## 06 &nbsp; Details I obsessed over

- **60 months never becomes 60 years.** The document tool keeps the unit next to the loan's tenure.
- **Rounding is allowed, inventing isn't.** "1.5 lakh" can stand for ₹1,48,950, but only to the last digit shown.
- **Wrong answers are forgotten.** A rejected answer is removed from the conversation, so the model can't quote its own mistake later.
- **It can't wander.** It reads PDFs from one folder only, and stops if it keeps calling tools without answering.

## 07 &nbsp; Quality

| Suite | What it covers | Status |
|---|---|---|
| Tests, `pytest` | 20 tests: tools, number check, retries, memory | all passing, on every push |
| Evaluation, `evals/run.py` | 20 questions to the real model | written, results to be added |

## 08 &nbsp; Run it

Python 3.11+ and [Ollama](https://ollama.com).

```bash
git clone https://github.com/Stanvi09/loan-agent.git && cd loan-agent
python -m pip install -r requirements.txt
ollama pull llama3.2
python agent.py
```

| Try asking | What it needs |
|---|---|
| *What is the EMI on a 6 lakh loan at 11.5% for 5 years?* | one tool |
| *Read sample_loan_letter.pdf and tell me my EMI.* | two tools, in order |
| *Can I afford a 6 lakh loan?* | details from you first |

**Tests:** `python -m pytest`. **Evaluation:** `python -m evals.run`. To try another Ollama model that supports tools, set `LOAN_AGENT_MODEL` to its name.

## 09 &nbsp; Repository map

```
loan-agent/
├── agent.py            the agent, retry and command line
├── tools.py            four tools the model can choose
├── number_check.py     finds amounts with no source
├── engine/             the maths, schemes and PDF reading
├── evals/              20 questions and the scoring script
├── tests/              20 automated tests
└── samples/            a made-up loan letter to try
```

## 10 &nbsp; Limits and next

- The number check covers rupee amounts. It doesn't check percentages, or whether the words around an amount are right.
- Scheme comparison knows three crops: paddy, wheat and maize. Scheme terms were last checked on 9 November 2026.
- **Next:** publish the evaluation results, fix what fails, then compare a second model.

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/footer-dark.svg">
  <img alt="Designed and built by Tanvi Sadashiv, one detail at a time." src=".github/assets/footer-light.svg" width="100%">
</picture>

<p align="center"><sub><a href="https://www.linkedin.com/in/tanvi-sadashiv-3713ba381">LinkedIn</a> &nbsp;&middot;&nbsp; <a href="https://github.com/Stanvi09">GitHub</a><br><br><i>Loan Agent is education and decision support, not a bank, lawyer or financial adviser.</i></sub></p>
