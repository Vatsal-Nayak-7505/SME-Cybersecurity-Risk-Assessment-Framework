# Final demonstration

Open this folder in VS Code. Run py -m pip install -r requirements.txt and then py app.py. Open http://127.0.0.1:5050.

Choose Fictional retailer A dated 2026-12-16. Expand Supplier payments, then Action history. Open Reassessment dated 2026-12-30 and expand Supplier payments again. Use View previous assessment to return. The original status refers to a simulated action verification. The linked follow-up uses a simulated written procedure and callback log.

The PDF contains a talk track and both reports. All data are fictional. The validation script checks the original three cases separately.

# SME Risk · Step 8

Local single-user Flask and SQLite assessment app. Open the extracted Step8 folder in VS Code.
Use Python 3.10 or newer with SQLite 3.31 or newer. In the Windows terminal run

    py -m pip install -r requirements.txt
    py app.py

Open http://127.0.0.1:5050 in Chrome. Keep the terminal running. Ctrl+C stops the server.
If your Python command is python, replace py with python in both commands.

## Compare an owner’s priorities

Use the link beneath an assessment before showing the register. Ask for up to three concerns in order. Record the role, date and source. Link each concern to one distinct scenario ID. Use notes for unmatched concerns. The app counts mapped IDs only. Keep field notes about gaps in coverage.

Open the workshop in Simulation mode and select 06, 03, 08. Its model order is 03, 06, 08. The same three concerns appear in both lists but the first choice differs. Open the PDF to confirm the source label. Reviews are saved separately and leave ratings intact. Independent status depends on the reviewer’s declaration. The packaged database has no owner interviews.

## Architecture

```mermaid
flowchart TD
    Browser --> Flask
    Flask --> Drafts
    Flask --> Assessments
    Assessments --> Findings
    Findings --> Treatments
    Assessments --> PriorityReviews
    Findings --> RiskRegister
    RiskRegister --> Dashboard
    RiskRegister --> PDF
    PriorityReviews --> PDF
    PriorityReviews --> Dashboard
```

SQLite stores assessments and findings. Findings use assessment ID, scenario and asset as the key. Treatment revisions reference that key. Priority reviews reference the assessment. An earlier assessment can have several dated follow-ups. The scoring view ranks residuals, then impact. The interview comparison uses the first three distinct ranked scenario IDs and lists pending items separately in the register.

## Presentation and project defence

Open Presentation.html offline in a browser. Use left and right arrows to present. The report includes a five-page project summary and viva guide. The Step 7 appendix contains the field worksheet.

## Reproduce the case studies

Start the app and open the three fictional businesses. Select each finding to see its owner, action, due date, simulated evidence and verification instructions. Download PDF exports the selected register. The accompanying Step_7_Case_Validation.pdf contains the comparison and a blank owner worksheet.

    py validate_cases.py
    py -m unittest -v

The first command reads case_baseline.sqlite into a temporary database and checks the original expected order, arithmetic, owner review flags, evidence fields, web register and PDF responses. Your changes to risk.sqlite remain separate. The second command runs the application tests.
DEMO-01 uses the Step 6 retail example and a simulated verification. DEMO-02 and DEMO-03 are fictional accounting and workshop cases. The JSON files contain original assessment inputs. The SQLite baseline also contains the retail action update.
Field validation requires owner interviews and real evidence. The demonstration measures implementation consistency only.

## Try the assessment

1. Open Fictional retailer A. Expand any finding to read the evidence, calculation and action.
2. Choose New assessment. Enter a business alias, assessor, date and tolerance for outages or losses.
3. Select one or more of the eight asset types. Continue to questions. Each selection creates one finding.
4. Enter the answer, evidence source, reason, owner, action and review date. Save draft records partial entries. Resume from Assessments, then continue to questions.
5. Choose Rated to enter likelihood and impact before safeguards. Apply control credit once. Choose Pending evidence or Excluded when appropriate and explain the reason.
6. Save and view risk register. Completed records are read-only. Stop and restart the app to verify persistence.

## Files and tests

The bundled risk.sqlite contains the simulated Step 4 case. To work with an existing Step 4, 5, 6 or 7 database, stop the app and put a backup copy of your own risk.sqlite in this folder in place of the bundled example. Opening the app adds drafts, treatments and priority_reviews tables when needed. Keep private records out of version control.
The workspace uses localhost and has no user accounts. Use it on your own computer.

Run py -m unittest -v from Step8. Tests use temporary databases. test_web.py exercises 25 pairs through Flask, including tier checks, plus draft recovery. test_risk.py checks all 100 control-adjusted inputs, history and rollback.
Read schema.sql for calculations and risk.py for persistence. app.py handles routing and draft revisions. templates and static contain the interface.


## Track actions and export a report

The fictional demo includes one simulated verification. Open the supplier payment finding to see the example. Each included finding starts with its original action, owner and review date as the due date.
Edit the plan, select Open, In progress, Implemented or Verified, and save. Verified requires an evidence note. The assessor checks the evidence. Expand Action history to see earlier updates in UTC.
Pending findings support evidence collection. Exclusions do not count toward treatment progress.
Download PDF takes the current register and latest plans. The report uses standard Latin PDF fonts. Use English for reliable display.

Start reassessment creates a new assessment with the same business alias. Select the assets to review, choose a later date and enter new answers and ratings. The screen supports one asset per catalogue scenario. Check imported records with additional assets separately.
Follow the previous assessment link to compare rankings. A treatment update alone never changes a score.

Run py -m unittest -v to check the scoring, forms, history, PDF response and evidence validation.
