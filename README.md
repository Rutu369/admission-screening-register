# Admission Stage-Wise Screening Register

**BCA mini project · Gate 3 · Rule-Checked Records Register**

This Python web app helps a college track applications from registration to a final decision. An officer can see every reason an application is blocked. A clerk can correct the documents, and the officer can review the same record again.

**[Run the demo](#run-the-demo) · [Understand the code](#follow-one-application-through-the-code) · [Faculty walkthrough](docs/demo-guide.md#five-minute-walkthrough) · [Test evidence](docs/demo-guide.md#gate-3-evidence) · [Team guide](CONTRIBUTING.md)**

## Start with a student

1. On the sign-in page, click **Apply as a new student**. Enter a name, phone, course, quota and PCM percentage. Use fictional information only.
2. Attach a marksheet and ID proof, or add them later. For practice, use **Get a sample PDF** for both files. Create a username and password and submit.
3. Note your application ID. Sign out and use **clerk** with **Demo@123**. Open your record under **Review files**. Download each file, choose **Verified**, **Rejected** or **Missing** and click **Save verification** once. A file must be present to verify or reject it.
4. Sign in as **officer** and open the same application. Check each stage in order, review the scores and enter a reason for the final outcome.

## Run the demo

GitHub displays the source code and the setup guide. To use the application, run it on your computer.

1. Install [Python 3.10 or newer](https://www.python.org/downloads/) with SQLite support.
2. On this repository page select **Code → Download ZIP**. Extract the archive.
3. Open the folder containing `app.py`. On **Windows**, double-click **Start-Windows.bat**. On **macOS or Linux**, open a terminal in the folder and run `python3 app.py`.
4. Keep the terminal open. Visit [http://127.0.0.1:8765](http://127.0.0.1:8765) if your browser doesn't open automatically.
5. Sign in with **officer** and **Demo@123**. Select **A102** to see two separate document problems.

Press **Ctrl+C** in the terminal to stop. No extra packages are required for the app. Use fictional data and keep the demo on your own computer. All demo passwords are public.

## Try the five roles

All demo usernames use the password `Demo@123`. Sign out before switching roles.

| Username | What you can try |
| --- | --- |
| `applicant` | View your own record, upload a certificate and read correction messages. |
| `clerk` | Register a student, verify documents and enter marks. |
| `officer` | Review checks, advance a record and make the final decision. |
| `admin` | Manage staff, change dated rules and back up or restore the database. |
| `management` | View reports and decision history, then export a filtered list. |

## Follow one application through the code

**Registration → Document Verification → Eligibility → Final Decision**

The applicant page shows the current stage and its checks. Open **Reports → Audit history** for past reviews.

When you open A102 and click **Check and continue**, four parts work together.

| Step | File | What happens |
| --- | --- | --- |
| 1. Browser | [static/app.js](static/app.js) | The form sends the application ID, stage request, revision and remarks to Python. |
| 2. Backend | [app.py](app.py) | The server checks the signed-in user and their permission to decide. |
| 3. Rules | [engine.py](engine.py) | The rule engine checks the stage, looks up the required documents and reports both R-05 and R-06. |
| 4. Database | [database/schema.sql](database/schema.sql) | SQLite records the blocked attempt. A102 stays in Document Verification. Database triggers also check attempts to advance. |

The first run creates **data/register.sqlite** on your computer. Each download starts with fictional applicants. Data entered on one laptop stays there. The repository excludes local records, uploaded files and backups.

## Verify Gate 3

Open a terminal in the project folder. Run `python testing/checks.py` or `python3 testing/checks.py`. The checks use a separate database.

- [Test cases](testing/checks.py) and [recorded results](testing/results.txt) cover the example 45% cut-off, access checks, blocked decisions and attempts to bypass the form.
- [Browser test](testing/browser_check.py) covers all five roles. See the [browser results](testing/browser-results.txt) for the student and clerk workflow.
- [Defect notes](testing/defects.md) explain problems found during development and how to retest them.

The [demo guide](docs/demo-guide.md) includes the assessment mapping and the assumptions behind the sample rules. Confirm actual cut-offs and admissions policies with the college before any real use.
