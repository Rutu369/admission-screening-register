# Team guide

Everyone can read and download a public repository. Permission to edit the shared copy is separate from the five demo logins.

## Read or demonstrate

Choose **Code → Download ZIP** and follow [Run the demo](README.md#run-the-demo). A faculty member can follow the [five-minute walkthrough](docs/demo-guide.md#five-minute-walkthrough) or read the [test evidence](docs/demo-guide.md#gate-3-evidence) online.

## Contribute a change

1. Sign in with your own GitHub account. Ask the owner to invite your username under **Settings → Collaborators** if you need direct write access. Otherwise, use **Fork** to create your own copy.
2. Open a small issue describing what you plan to fix. Examples include a missing validation message or a new boundary test.
3. Create a branch for the change, such as `test/document-age`. A branch lets you experiment without changing the shared main version.
4. Edit the relevant files. Run the application and `python testing/checks.py`. Keep the test results and use fictional examples.
5. Commit with a short message describing your work. Push your branch and open a **pull request** to propose merging it into `main`.
6. In the pull request, describe the expected result, the actual result and how a teammate can repeat your test. Ask someone else to review it before merging.

## Where each engine lives

| Engine | Start here | Check your work |
| --- | --- | --- |
| 1. Data and integrity | [SQL schema](database/schema.sql) | Try the failed direct update in the A1 test. |
| 2. Rule logic | [Rule engine](engine.py) | Compare 44.99, 45.00 and 45.01 with the example cut-off. |
| 3. Interface and access | [Backend](app.py) and [browser files](static/) | Check which controls appear for each role, then verify the server also refuses unauthorized actions. |
| 4. Testing and validation | [Testing folder](testing/) | Repeat failures, document causes and add regression checks. |

The initial import contains the existing prototype. Each member should make their own future commits as work happens. Keep passwords, private certificates, student data, local databases, backup files and real admission exports out of issues, commits and screenshots.

## Optional browser test

Use a test environment with Python and run these commands from the project root. Replace `python` with `python3` where needed.

```sh
python -m pip install playwright
python -m playwright install chromium
python testing/browser_check.py
```

The test starts a temporary server with its own sample database and shuts it down after the run.
