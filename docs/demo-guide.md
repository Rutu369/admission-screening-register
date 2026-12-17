# Admission Stage-Wise Screening Register

Gate 3 • BCA mini project • Theme 1, Rule-Checked Records Register

## Start the application

1. Extract the full ZIP to a writable folder. Use Python 3.10 or newer with SQLite.
2. On Windows double-click Start-Windows.bat or open a terminal in this folder and run `py -3 app.py`. On macOS or Linux run `python3 app.py`. If your Python command is `python`, use `python app.py`.
3. Wait a few seconds for the sample records. Open http://127.0.0.1:8765 if the browser does not open automatically. Keep the terminal open. Press Ctrl+C to stop the server.

No pip packages, external database or internet connection are needed to run the app. The Python standard library and SQLite replace Gate 2's proposed PHP and MariaDB tools. The interface uses HTML, CSS and JavaScript. The PPT specifies engine responsibilities and evidence. Confirm any additional technology restrictions with your mentor.

## Demo accounts

Use **Demo@123** for each username. Use fictional information only.

| Username | What to demonstrate |
| --- | --- |
| officer | Preview rules, record blocked attempts, enter marks, advance and make final decisions |
| clerk | Register applicants, edit at registration, upload and verify documents, enter marks |
| applicant | Open A102, check its reasons and upload a replacement |
| management | Review stage and quota totals, daily decisions, history and CSV |
| admin | Configure rule versions, create and assign staff, make and restore backups |

Choose **Apply as a new student** to enter PCM and attach both files. The clerk can review documents during Registration or Document Verification. Applicants may correct scores until their marksheet is verified. Only officers advance stages. The demo account A102 may already be closed on a shared installation. Use a new application in that case. The database generates a unique number shown with an A prefix. Each registration needs its own username. The other sample applicant logins are demo103 through demo117.

## Five-minute walkthrough

1. Sign in as officer. Open A102. The preview shows R-05 for the missing marksheet and R-06 for the uploaded ID proof awaiting verification. Click **Check and continue**. Both issues stay visible and the application stays in Document Verification. Open **Optional checks** for warnings that do not block progress.
2. Sign out and enter as clerk. Find A102, download the sample PDF and upload it under Marksheet. Choose **Verified** for both files and click **Save verification** once. The clerk and time appear below each. Replacing a file clears verification. Marking it Missing removes the file.
3. Switch to officer, open A102 and advance to Eligibility. Save 44.99 for PCM. The preview shows R-08. Change it to 45.00 and save again. The applicant is ready even with a fee warning. Advance, write a rationale and approve. A103 and A106 initially show the below-cutoff and exact-cutoff cases.
4. Open **Reports** for stage and quota totals. Under **Daily screening**, open **Audit history** to see saved reviews. Filter Applicants by status and select Export CSV. The export includes every filtered page. The register shows 20 at a time. Search supports ID, phone or name.
5. As admin, make a backup before experimenting. Under Rule register select BCA, PCM cut-off and 50. Choose End previous version the day before. Use today through the end of the current example period. Save and check A106 again. A new rule version starts on a different day from the previous version. Overlapping periods are refused. Restore the backup to return to the earlier rules. Restoring also saves the current state and ends all sessions.

## Rule assumptions

- Registration → Document Verification → Eligibility → Final Decision. Staff approval is required at each transition. Previews never move records. Final approval rechecks earlier stages, and a written final rejection can close a failed record. A final result is permanent in the interface.
- The sample programmes are BCA, B.Sc. Computer Science and B.Com. Quotas are Govt, COMEDK and Management. A 10-digit phone is used. An entrance percentage is required for COMEDK in this prototype. No separate entrance cut-off or category policy was provided.
- Gate 2's example period is 1 June 2026 through 31 May 2027. Fresh installations outside that window also seed a non-overlapping demonstration period. Rule versions use the server's local calendar date. Only schedule changes after checking their effect on open applications. Prior stages are locked and there is no automatic rollback for later policy changes.
- The example PCM threshold is 45.00%, inclusive. Absolute scores are 0–100 with at most two decimal places. Configurable ranges and precision may narrow those limits. Marksheet and ID proof are both required by default. Verification older than seven days, incomplete alternate contact information and pending fees are advisories under Gate 1. These examples are unconfirmed college policy.
- The prototype records payment status only. It does not authenticate certificates, process money, send notifications or allocate seats.

## Gate 3 evidence

Run `python testing/checks.py` from the extracted folder. Tests run in a separate in-memory database and leave your data alone. Read testing/results.txt for the captured run. For the optional browser suite, install Playwright and Chromium in a separate test environment, then run `python testing/browser_check.py`. See testing/browser-results.txt for the updated browser run.

| Assessment | Evidence |
| --- | --- |
| A1 • Database | database/schema.sql contains tables, foreign keys, named checks, period guards, role and transition triggers. See A1 tests. |
| A2 • Rule engine | engine.py contains NEXT, Register.screen and Register.decide. It collects named reasons and soft warnings, using the document map and programme rules. See A2 boundary tests. |
| A3 • Web access | app.py handles authentication, authorization and validation. static/ contains the screens. See A3 and the browser checks. |
| A4 • Contract | The A4 test requests a decision, checks all returned failures, verifies the saved audit and rejects a stale update. |
| A5 • Version control | Requires the team's authentic contributions over time. Use the commit and pull request history for the work each person actually completes. |
| A6 • Measurement | 5 of 5 blocked fixtures returned their expected named failures. All 10 paired probes for R-01 through R-10 passed at application and database levels. See results.txt for five 1,000-record search and screening timings. These are local in-memory measurements and exclude browser/network latency. |
| B1 • Form bypass | A1 directly issues an SQL update setting PCM to 100.01 on A103. SQLite raises CHECK constraint failed for R07_pcm and leaves 44.99 intact. It also refuses a direct attempt to skip a stage. |
| B2 • Multiple reasons | Open A102 on a fresh database. A2 checks both required document names and IDs. |

The fourth engine is testing and validation. See testing/ for executable cases, captured results and defect notes. The rule engine returns reasons, warnings, the applied version IDs and status. An officer decision is re-evaluated within a database transaction. The SQL trigger applies successful progression in the same transaction as its log entry. Each connection supplies current_actor() from the authenticated session.

## Data and limitations

This is a local educational demo with shared, published demo credentials. Keep it on localhost and use dummy documents. It is unsuitable for production admissions or real identity documents. Files up to 2 MB are stored as SQLite blobs and checked for a supported signature only. User passwords are salted PBKDF2 hashes. Local database owners have full control of the files. Protect the data folder and backups.

Data persists in data/register.sqlite. Backups include uploads and are kept in data/backups. For a clean demo, stop the app and rename the data folder before starting again. Save a separate copy before replacing an installation. The ZIP excludes live databases, passwords entered by users, private uploads and backups.
