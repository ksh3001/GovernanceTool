# Model card: CareLine Triage Assistant

## Intended purpose
Helps emergency-department reception staff by collecting a patient's symptoms and suggesting a triage
priority (red, amber or green). A triage nurse always confirms or changes the priority. It is not a
diagnostic tool and is not used for children under 16.

## Model
- Priority model: gradient-boosted trees (careline-triage v1.4), trained by Halden Health Systems.
- Conversation: a hosted language model that only asks the intake questions.

## Performance
- Red (urgent) cases: sensitivity 96%, specificity 82% on a 2025 hold-out set of 18,000 visits from three hospitals.
- The rule leans towards the higher priority, so under-triage is rarer than over-triage.

## Limitations
- Not validated for patients under 16, pregnancy-related visits or patients who cannot answer in English.
- Accuracy was measured on three hospitals only.
