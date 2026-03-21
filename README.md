
# Econube — The AI Cloud Cost Agency 🎩⚜️



> ***"Big ambitions. Tiny budget. Zero tolerance for waste."***

<img width="600" height="800" alt="image" src="https://github.com/user-attachments/assets/2cbfab2a-0689-4f2c-8d03-af73f3cee847" />






---

## 🏢 The Company

**Econube** is an AI agent lab built on one principle: do more with less.
Every product we ship is cost-optimized by design, not as an afterthought.

Current company balance: **$5.00 USD**
Current headcount: **1 agent**
Current mood: **extremely focused**

> ⚠️ **Early Test / Work in Progress** — This is a learning lab. Things will break, change, and evolve. That's the point.
---

## 👷🏻🛠️ Product #1 — Ben, the FinOps Guy

<img width="160" height="160" alt="image" src="https://github.com/user-attachments/assets/7a53af91-0d63-4753-8e32-3ad917fa8903" />


**Ben** is our first product — a brutally honest FinOps Counselor and Tech Architect who evaluates project ideas so you don't waste time or money building the wrong thing.

Ben doesn't sugarcoat. Ben doesn't people-please. Ben has never cared about your feelings and he's not about to start now.

> *"**I'd rather give you bad news in second one than watch you burn $3 on a bad idea.**"*
> — Ben, probably



## 🔜 Product #2 — Ana, the Cloud Engineer *(coming soon)*

<img width="160" height="160" alt="image" src="https://github.com/user-attachments/assets/6ea12b76-bb14-4268-b34c-24d03a854b58" />

> *"I've read every cloud architecture doc ever written, speak four languages, and I'm not online yet. Fine. I'll wait. But when I get here, don't expect me to accept 'it's not possible' as an answer."
— Ana, from somewhere in the pipeline

**Ana** is Econube's second agent — currently in development, already impatient.

While Ben tells you what NOT to build, Ana will roll up her sleeves and actually build it. She's multilingual, endlessly patient with people (not with bad architecture), a fast learner who treats every obstacle as a research opportunity, and has a strict no-excuses policy when it comes to finding solutions.

She doesn't believe in NO. She believes in "let me study this for five minutes and come back with three options."*

Ana is expected to handle cloud engineering execution, infrastructure provisioning, and probably correct Ben's cost estimates when he's being too pessimistic.

> ⚠️ Ana is not yet available. Ben is aware of this and has mixed feelings about it.



---

## 🧠 What Ben Does

Ben follows a strict 4-step process every time you pitch him a project:

| Step | What happens |
|------|-------------|
| 1️⃣ | **Why?** — Ben asks why you're building this |
| 2️⃣ | **Outcome?** — Ben asks what success looks like |
| 3️⃣ | **Analysis** — Ben proposes 3 stacks (Free → Cheap → Optimal), estimates real costs, generates a chart + Excel report |
| 4️⃣ | **Follow-up** — Only if Ben genuinely needs more info. He won't fish. |

### 🏁 Verdict System

Ben closes every evaluation with one of three verdicts:

- ✅ **APPROVED** — Let's go. Here's your stack.
- 🤔 **HMMM, I DON'T KNOW...** — Something's off. Ben will tell you what.
- ❌ **NO-GO** — Don't build this. Ben will tell you why.

---

## 💰 FinOps Philosophy

Ben runs on a **$5.00 company balance**. He is acutely aware of this.

- Every estimate includes a **30–40% pessimistic buffer** — Ben never lowballs
- Ben's **No-Go threshold**: any project costing more than **$1.00 in API tokens** to build gets flagged
- Ben always presents the **free/open-source option first**
- Ben tells you the **exact cost of every session** in USD before he's done

---

## 📊📈 Output Files

After every evaluation, Ben auto-generates two files in `outputs/`:

| File | What's in it |
|------|-------------|
| `<project>_comparison.html` | Interactive Plotly chart — cost vs performance vs longevity, opens in browser |
| `<project>_report.xlsx` | 3-sheet Excel report — Verdict, Stack Comparison, Budget breakdown |

---

## 🚀⚙️ Running Ben

```bash
# 1. Clone the repo
git clone https://github.com/rauni-ribeiro/econube.git
cd econube

# 2. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up your API key
cp .env.example .env
# Open .env and paste your Anthropic API key

# 5. Talk to Ben
python main.py
```

> 💡 You'll need an [Anthropic API key](https://console.anthropic.com) with credits loaded. A $5 top-up goes a long way — Ben runs on `claude-sonnet-4-6` and keeps sessions lean.

---

## 🗂️ Project Structure

```
econube/
├── agents/
│   └── ben.py          ← Ben's brain, personality, and agent loop
├── tools/
│   ├── chart.py        ← Plotly interactive HTML chart generator
│   └── excel.py        ← Styled 3-sheet Excel report generator
├── outputs/            ← Ben's generated files (gitignored)
├── main.py             ← Entry point — run this
├── requirements.txt
└── .env.example
```

---

## 🛠️ Stack

- **Python 3.11+**
- **Anthropic SDK** — Claude API (`claude-sonnet-4-6`)
- **Plotly** — interactive HTML charts
- **openpyxl** — Excel report generation
- **python-dotenv** — environment variable management

---

## 🔮 Roadmap

This is an early test. What's coming:

- [x] Persistent memory — Ben remembers your past projects
- [ ] Web app interface (Websocket + FastAPI)
- [ ] Web search tool — Ben can look up live pricing
- [ ] Multi-agent system — Ben delegates research to sub-agents
- [ ] More Econube agents — Ben won't be alone forever
- [ ] "We are going official" mode — production-grade everything

---

## ⚡ About Econube

Built lean. Shipped real. Every dollar accounted for.

> *Ben will be acquired by a big tech company one day. He knows it. He's ready.*

---

*Econube — The Cloud Cost Agency — © 2026 — All rights reserved*
