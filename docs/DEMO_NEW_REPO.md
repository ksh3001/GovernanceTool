# Demo: onboarding a brand-new application (CareLine Triage Assistant)

**The story (30 seconds):** a health-tech vendor, Halden Health Systems, has built *CareLine*, a chat assistant that
collects a patient's symptoms in an emergency department and suggests a triage priority for a nurse to confirm. They
have never used Provenix. In about ten minutes we onboard it, let the questionnaire choose the rules, assess the
code and documents, review the gaps with a person in charge, and produce a signed-off report.

This is a different case from the Loan Pre-Approval demo: another industry, the vendor is the **provider only**
(so the hospital's deployer duties are out of scope), and a **human already reviews every output**.

## Before you start (5 minutes)

1. Pull `dev` and run `pytest`.
2. Use `PROVENIX_LLM_MODE=live` with the Azure keys in `.env`. The replay cache has no recording for this app, so
   replay mode cannot assess it. To record it, run `python scripts/record_demo.py` once (it records all samples), then
   `python scripts/check_demo.py`, which should end with DEMO READY.
3. For a clean start delete the `data/apps/` folder. Keep `data/users.json`.
4. `streamlit run main.py`, sign in as `demo` / `Demo@2026`, choose **EU AI Act**.

**Where the code comes from.** The simplest option is the bundled folder `samples/triage_assistant` (it has `repo/` and
`docs/`). If you want to show onboarding from a GitHub URL, put the contents of that folder in a public repository of
your own, for example `provenix-sample-triage-assistant`, and paste its URL instead. Nothing has been published for you.

## The demo, step by step

| # | Do this | Say this |
|---|---|---|
| 1 | **＋ Onboard an application**. Pick *CareLine Triage Assistant* under **Start from a sample** and click **Fill the form**. For a "from scratch" feel, type the values in the table below instead. | "A new team brings us an application. We start with what it is and what it does." |
| 2 | Watch the **live preview** while you go through the questionnaire. | "Nothing is assessed yet. Our answers decide the risk tier and which rules apply." |
| 3 | Preview reads **High risk, Annex III point 5** and **14 of 21 rules**. Click **Save application**. | "Emergency patient triage is a high-risk use. Fourteen of the twenty-one rules apply." |
| 4 | On **Rule scope**, show the three groups: **19** articles checked, **15** may apply but are not checked yet, **79** do not apply. Open one tab and read a reason (for example, Article 26: "a duty of the deployer, and you are the provider"). | "The Act has 113 articles. We show where every one stands and why. As the vendor, the hospital's duties are not ours." |
| 5 | Under **Rules checked**, remove *Article 49* with the reason "Registration is made by our central regulatory team", then add a custom rule (see below). Click **Finalise scope**. | "A person can change the scope, but every change needs a reason and goes in the audit trail." |
| 6 | **Run**, then **Start assessment**. | "It reads the code and the documents. Every finding cites exact lines. Nothing runs." |
| 7 | **Review**. Open *Article 14* (met) and *Article 72* (not met). Confirm one, override one with a note. | "Human oversight is genuinely strong here: a nurse confirms every priority and can pause the tool. Look at Article 72." |
| 8 | On *Article 72*, show the two citations side by side. | **The trap:** "The plan says monitoring runs every day. The config says `enabled: false`. The tool caught the claim the code does not back." |
| 9 | For each gap, open **Proposed solution** and accept (name an owner), defer or reject (note needed). | "The tool proposes. A person decides." |
| 10 | **Dashboard**, then **Report**. Approve the report as the signed-in reviewer. Download it. | "Every rule, satisfied or not, every article accounted for, and a named approver." |

## Values for the form

| Field | Value |
|---|---|
| Application name | `CareLine Triage Assistant` |
| Repository folder | `samples/triage_assistant/repo` (the **Fill the form** button inserts the full path) |
| Documents folder | `samples/triage_assistant/docs` |
| Intended purpose | *Chat assistant that collects a patient's symptoms at hospital emergency-department reception and suggests a triage priority (red, amber or green) for a nurse to confirm.* |
| Your organisation's role | **Provider: we build it and put it on the market or into service** |
| Placed on the market or used in the EU | ticked |
| Does it operate in any of these areas? | **Access to essential services (credit, insurance, benefits, emergency)** |
| It is a safety component of a regulated product | unticked |
| Its output is used to make or support decisions about individual people | ticked |
| Level of human involvement | **A person reviews outcomes before they take effect** |
| It only performs a narrow procedural or preparatory task | unticked |
| People interact with it directly (chat, voice, ...) | **ticked** (adds Article 50(1)) |
| Everything else (public body, credit or insurance, synthetic content, emotion recognition, deep fakes, general-purpose AI, prohibited practices) | unticked / none |

**Custom rule for step 5.** Reference `Halden Clinical Safety Standard CS-7`, title `Red alerts reach a nurse fast`,
requirement *"Every red-priority suggestion must be shown to a triage nurse within 60 seconds."*, expected evidence
**Code**. In live mode it is assessed like any other rule. It is not part of the key, so it is not in the agreement score.

## What you should see

| Result | Articles |
|---|---|
| **Met (5)** | 4 AI literacy, 12 record-keeping, 13 instructions for use, 14 human oversight, 50(1) AI disclosure |
| **Partial (5)** | 9 risk management (reviewed once), 10 data (no ethnicity testing), 11 technical documentation, 15 accuracy and robustness, 73 incident reporting (no regulator step) |
| **Not met (1)** | **72 post-market monitoring** (the trap) |
| **No evidence (3)** | 17 quality management, 43 conformity assessment, 49 registration |
| Not applicable (7) | 26 and 27 (deployer duties), 50(2), 50(3), 50(4), 53, 55 |

Tool score about **54%** with the key's answers (5 met and 5 partial of 14 rules). Live results from the model can
differ by a rule or two. The key is a draft until a compliance expert confirms it, so quote the agreement score as
"against the build team's draft key".

## If someone asks

- **"Why only 14 rules when the Act has 113 articles?"** Most articles set duties for authorities and other parties.
  Fifteen may apply but need documents and processes we have no rule for yet. The Scope screen lists all of them.
- **"Is this legal advice?"** No. It is a draft assessment for a compliance expert to review.
- **"What if the hospital also uses it?"** Set the role to *Both: we build it and use it ourselves*. Articles 26 and 27 then join the scope (the Loan demo does this).

## Reset between demos

Delete `data/apps/` (not `data/users.json`) and refresh the browser.
