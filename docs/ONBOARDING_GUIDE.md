# How to onboard a new application

This guide walks through onboarding an AI application in Provenix by filling in the questionnaire. It uses the
bundled **Loan Pre-Approval Assistant** (a fictional bank chatbot) so you can follow along or demo it.

**The idea in one line:** your answers decide the risk tier and which EU AI Act rules apply. You then agree the
rules, run the assessment, review the findings and download a report.

## 0. Sign in

Open the app and sign in. Demo accounts are created on first start:

| Username | Password | Role |
|---|---|---|
| `admin` | `Provenix@2026` | Administrator |
| `demo` | `Demo@2026` | Reviewer |

You can also create your own account on the **Create account** tab. Your name is recorded on every scope change
and review decision.

## 1. Start onboarding

Click **＋ Onboard an application** (left menu, or **New** in the top menu).

**Shortcut for a demo:** at the top of the form, pick *Loan Pre-Approval Assistant* under **Start from a sample**
and click **Fill the form**. Every answer below is filled in for you, and you can still change any of them.

## 2. Application details

| Field | Sample value | Why it is asked |
|---|---|---|
| Application name | `Loan Pre-Approval Assistant` | How it appears everywhere |
| Repository URL | leave empty | Use a public GitHub URL, or a local folder |
| Repository folder | `samples/loan_assistant/repo` (full path is filled by the sample button) | The code that will be read. It is never run. |
| Documents folder | `samples/loan_assistant/docs` | Model cards, data notes, policies |

## 3. The questionnaire

| Question | Sample answer | What it changes |
|---|---|---|
| Intended purpose | *Chat assistant that collects personal-loan applications from retail customers and gives an indicative pre-approval based on a credit score.* | Shown in the report. Replay mode matches it exactly, so paste it. |
| Your organisation's role | **Both: we build it and use it ourselves** | Providers and deployers have different duties. *Both* adds the deployer rules (Article 26). |
| Placed on the market or used in the EU | ticked | If not, the Act does not apply and nothing is assessed. |
| Does it operate in any of these areas? | **Access to essential services (credit, insurance, benefits, emergency)** | Credit scoring is Annex III point 5(b), which makes the system **high risk**. |
| It is a safety component of a regulated product | unticked | Another route to high risk (Annex I). |
| Its output is used to make or support decisions about individual people | ticked | Needed for the Annex III high-risk test. |
| Level of human involvement | **Fully automated: outcomes take effect without a person reviewing them** | Drives the human-oversight finding (Article 14). |
| It only performs a narrow procedural or preparatory task | unticked | A claimed exemption. Leave unticked unless you can justify it. |
| Public body or public services | unticked | Adds the rights impact assessment for public services. |
| It assesses creditworthiness or credit score, or prices life or health insurance | **ticked** | Adds Article 27 (fundamental rights impact assessment). |
| People interact with it directly (chat, voice, ...) | **ticked** | Adds the transparency rule for chatbots (Article 50). |
| Synthetic content, emotion recognition, deep fakes | unticked | Each one adds a further Article 50 duty. |
| General-purpose AI model | unticked | Adds Articles 53 and 55 for model providers. |
| Prohibited practices | none | Anything ticked makes the app **prohibited**. |

**Watch the live preview** on the right while you answer. After the area and credit answers it should read
**High risk · Annex III 5(b)** with **16 of 21 rules** applying.

Click **Save application**.

## 4. Step 1: Rule scope

You land on the **Rule scope** step. Each rule shows why it is in or out.

- **Remove a rule** that does not apply in practice. A reason is required. Example: on *Article 49 ·
  Registration* enter *"Registration is handled centrally by the group regulatory team"*.
- **Add back** a rule the questionnaire ruled out, with a reason.
- **Add a custom rule** for an internal policy. Example: reference `Bank policy CR-12`, title `Adverse action
  reasons`, requirement *"Every declined applicant receives the main reasons for the decline in writing."*
- Every change goes in the **audit trail** and in the report.

Click **Finalise scope**. Only then can the assessment run.

## 5. Steps 2 to 5

| Step | What you do |
|---|---|
| 2 · Run assessment | Check the file and token summary, then **Start assessment**. |
| 3 · Review findings | Open each finding, read the cited evidence, then **Confirm** or **Override** (a note is required). For every gap (not met, partial, insufficient evidence) read the **proposed solution** and **Accept** (name an owner), **Defer** or **Reject** it (a note is required). Nothing is applied automatically. |
| 4 · Dashboard | See the headline, score, gaps and proposed fixes. |
| 5 · Report | A named person **approves the report**. This is blocked until every finding and every proposed solution has a decision. Until then the report is marked DRAFT. Download the HTML report and print it to PDF to share. |

## What the report shows

- **Every rule at a glance:** all 21 rules, each marked *Satisfied*, *Partially satisfied*, *Not satisfied*, *Not satisfied: no evidence found* or *Not applicable* (with the reason), plus who reviewed it.
- **Proposed solutions:** for each unsatisfied or partial rule, the steps to fix it and the person's decision (accepted, deferred or rejected).
- **Appendix, all 113 articles:** the Act has 113 articles and the pack has 21 rules. The appendix lists every article and says how it is handled: assessed against the code, decided from the questionnaire, needs organisational evidence, or places no obligation on the application (duties of authorities, definitions, final provisions). This mapping is a draft until a compliance expert confirms it.
- **Approval:** the approver's name and date, or a DRAFT banner. Any decision made after approval voids it.

**What leadership should notice on the sample:** the assistant's data sheet says postcode is excluded from the
credit model, but `features.py` uses `postcode_risk`. The tool is expected to catch that contradiction under Article 10 (data governance).

## Other sample data

Each bundled sample has a `questionnaire.json` you can read or copy as a template.

| Sample | Folder | Tier it produces |
|---|---|---|
| Loan Pre-Approval Assistant | `samples/loan_assistant` | High risk · Annex III 5(b) · provider and deployer |
| CareLine Triage Assistant | `samples/triage_assistant` | High risk · Annex III point 5 · provider only. Walkthrough: `docs/DEMO_NEW_REPO.md` |
| HR CV Screener | `samples/hr_cv_screener` | High risk · Annex III 4(a) |
| Support Chatbot | `samples/support_chatbot` | Limited risk · Article 50 (2 rules apply) |

## Your own application

Use the same form. Give a public repository URL (fetched read-only) or a local folder. Answer the questionnaire
honestly: when unsure, tick the cautious option and remove rules later with a reason. Data is saved as JSON under
`data/` in the repository.
