# SME Cybersecurity Risk Assessment Framework

**A local assessment tool for tracing a business risk from questionnaire evidence to a follow-up review.**

The application helps small and medium-sized enterprises (SMEs) organise findings, rank risks, assign corrective actions and document what changed after a control was introduced. The included examples use fictional businesses.

[Final demo PDF](FinalDemo/Final_Demo.pdf) · [Case validation](FinalDemo/Step_7_Case_Validation.pdf) · [Project report](FinalDemo/Step_8_Project_Report.pdf)

## Walk through a finding

A retailer needs to protect supplier payments. In the bundled example, the assessor records a simulated written procedure and callback log at reassessment.

| Supplier payments | 16 Dec 2026 | 30 Dec 2026 |
| --- | ---: | ---: |
| Likelihood × impact | 4 × 4 | 4 × 4 |
| Control status | Absent | Documented |
| Residual risk score | 16 (High) | 6.4 (Medium) |

The underlying risk stays at 16. The [scoring rules](FinalDemo/schema.sql) apply a factor of 0.4 for a documented control, giving **16 × 0.4 = 6.4**. This is a model score based on simulated evidence. It does not measure actual losses or prove the control works in practice.

## Run the demo

Use **Python 3.10+** with **SQLite 3.31+**. From the repository root, run these commands in a Python virtual environment.

```sh
cd FinalDemo
python -m pip install -r requirements.txt
python app.py
```

Use `py` or `python3` if that is your Python launcher. Open [the assessment workspace](http://127.0.0.1:5050/).

1. Open **Fictional retailer A** dated **16 Dec 2026**.
2. Expand **Supplier payments → Action history** to inspect the recorded action.
3. Open the **30 Dec 2026** reassessment and compare the same finding. Use **View previous assessment** to trace it back to the original.
4. Open the PDF report to review the findings alongside the recommended actions.

The single-user app writes changes to `FinalDemo/risk.sqlite`. Work on a copy to preserve the demo. For an offline presentation, open [Presentation.html](FinalDemo/Presentation.html) locally in a browser.

## Implementation

- **Python and Flask** handle assessment drafts, saved findings and linked reassessments.
- **SQLite** calculates residual scores and ranks rated findings. Pending and excluded findings remain unscored.
- **HTML, CSS and JavaScript** provide the forms, dashboard and risk register.
- **ReportLab** generates PDF reports. Separate priority reviews let a reviewer compare concerns with the model ranking without changing scores.

## Validation

From `FinalDemo`, run

```sh
python -m unittest
python validate_cases.py
```

The validation script checks 11 findings across a retailer, an accounting practice and a workshop against expected results using a temporary copy of the baseline database. The examples contain no independent business-owner interviews.

## My role and learning

I’m **Vatsal Nayak**, the student developer behind this framework. I connected assessment evidence to scoring, action tracking and reporting. The retailer example helped me practise a skill relevant to SOC work — explaining why a priority changed while preserving the original finding for review.
