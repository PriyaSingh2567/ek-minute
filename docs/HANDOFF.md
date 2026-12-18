# Ek Minute: build handoff

Everything needed to continue the build on a fresh machine. Written on the evening of Dec 18, 2026 (day 2 of 4). Update the "Current state" section whenever something goes live.

## 1. What this is

**Ek Minute** ("one minute") gives a person a second opinion on a suspicious call or message, in Hindi, within a minute. The person pastes or forwards the message; Ek Minute gathers evidence, applies fixed rules, and answers with a verdict and reasons. If the person has allowed it, a family member is alerted.

- **User:** a parent or grandparent in India who receives a scam call or message while alone and rushed.
- **Second user:** the family member who would want to know.
- **Principle:** code decides the verdict; the model only proposes evidence, and every piece of evidence must quote the message. Ek Minute only advises and never blocks a call or touches money.

## 2. The event and its rules

**Winter Hacks**, WeMakeDevs x AWS Builder Center. Dec 17, 8:00 AM IST to Dec 20, midnight IST. Online. Teams of 1 to 4 verified students.

Submission (one per team, on the event's form): a public repo, a demo video under three minutes on YouTube (public or unlisted), and a short writeup covering the problem, the build, and where AWS fits.

Rules that can disqualify:

| Rule | What to do |
|---|---|
| The project must use AWS and the video must show it | Show the live link and the AWS console in the video |
| Work must be done during the event | All commits are dated Dec 18 onward; keep committing as you go |
| Work must be yours, with credit for anything else | Record every library and data source with its licence |
| AI tools must be listed in the writeup | Listed in the README; repeat in the writeup |
| Video under three minutes, viewable signed-out | Check in a private browser window before submitting |

Judging criteria: idea and impact, built on AWS, design and usability, execution ("one feature that runs beats five that almost do"), and the demo video. Up to ten students (2027 and 2028 graduates) are put forward for Amazon interviews, decided separately from prizes.

Never commit: AWS keys, `.env` files, real phone numbers, or real messages collected from people.

## 3. Current state

| Part | State |
|---|---|
| Core text check (scrub, signals, links, scam library, rules, Hindi and English reply) | Built. 30 tests pass. |
| Web page | Built. Works through the local server. |
| Lambda handler (serves the page, `POST /check`, Polly audio, DynamoDB record) | Written. Never run on AWS. |
| AWS stack (CDK) | Written. `cdk synth` succeeds. **Not deployed.** |
| Bedrock model call | Written. **Never run against real Bedrock.** |
| Voice notes and call recordings | Not built |
| Test set and published score | Not started |
| Family alert | Not built |
| Request limits on the public page | Not built |
| Final README, video, writeup | Not started |

Repo: https://github.com/PriyaSingh2567/ek-minute (public, branch `main`).

## 4. How it works

```
Browser ──POST /check──► Lambda (function URL)
                           1. scrub      mask codes, card, account, ID numbers
                           2. signals    keyword rules, plus a Bedrock model
                           3. verify     drop any signal whose quote is not in the text
                           4. links      official list, lookalike, shortener, website age
                           5. library    closest of 11 scam types
                           6. rules      fixed rules set one of four levels
                           7. reply      fixed Hindi and English wording
                           8. speak      Polly (Kajal) -> S3 -> temporary link
                           9. record     DynamoDB, scrubbed text only, 30-day expiry
```

### Files

| File | Job |
|---|---|
| `src/ekminute/scrub.py` | Masks one-time codes, card, account, Aadhaar and PAN numbers. Keeps sender numbers and links. |
| `src/ekminute/signals.py` | Eight signal flags. Keyword rules in English, Hindi and Hinglish. `verified_signals` enforces the quote check. |
| `src/ekminute/model.py` | Bedrock `converse` call that proposes signals with quotes, through a forced tool call. |
| `src/ekminute/links.py` | Finds links; marks official, lookalike, shortener, bare-number address; looks up website age through RDAP. |
| `src/ekminute/library.py` | Eleven scam types with keywords and the "plain truth" line in both languages. |
| `src/ekminute/rules.py` | `Evidence`, `Verdict` and `decide()`. The only place a level is set. |
| `src/ekminute/reply.py` | Level labels, advice and reason wording in Hindi and English. |
| `src/ekminute/pipeline.py` | `check()` runs the steps in order and returns the result as a dictionary. |
| `src/ekminute/handler.py` | Lambda entry point. Routes, Polly, DynamoDB. |
| `src/ekminute/web/index.html` | The page. No build step. |
| `scripts/serve_local.py` | Runs the handler on `localhost:8000` with no AWS. |
| `infra/app.py` | CDK stack: table, bucket, function, function URL, permissions. |
| `tests/` | 30 tests. None need AWS. |

### The eight signals

`asks_for_secret`, `asks_for_payment`, `asks_for_app_install`, `asks_for_secrecy`, `threat_of_arrest_or_case`, `pay_to_receive`, `urgency`, `prize_or_easy_money`.

### The rules, in order (first match wins)

| # | Condition | Level |
|---|---|---|
| 1 | Text shorter than 12 characters | Can't tell |
| 2 | Any one of `asks_for_secret`, `asks_for_app_install`, `pay_to_receive` | Scam |
| 3 | `threat_of_arrest_or_case` with `asks_for_payment` or `asks_for_secrecy` | Scam |
| 4 | Strong match to a known script, with `asks_for_payment` | Scam |
| 5 | Any softer signal: a threat, payment or secrecy request on its own, urgency, prize, a lookalike, shortened, new or bare-number link, a foreign sender number, a number reported 3 or more times | Suspicious |
| 6 | No signals, and every link (if any) is on the official list | Looks fine |
| 7 | Anything else (an unknown link and nothing more) | Can't tell |

When unsure, the answer is never "Looks fine". Thresholds (90 days, 3 reports) are guesses to tune on the practice half of the test set.

## 5. Set up a new machine

Install: Git, Python 3.12 or newer, Node.js 20 or newer, the AWS command-line tool, and the GitHub command-line tool (optional).

```powershell
git clone https://github.com/PriyaSingh2567/ek-minute.git
cd ek-minute
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install pytest -r infra\requirements.txt
python -m pytest
python scripts\serve_local.py
```

`pytest` should report 30 passed, and http://localhost:8000 should show the page. The local server uses keyword rules only: no model, no voice.

Set your Git name and email on the new machine so commits are attributed to you.

## 6. Deploy to AWS (the next task)

### Sign in

The AWS account needs: identity verification finished, a team login through IAM Identity Center with administrator access, and the Mumbai region (`ap-south-1`).

```powershell
aws configure sso          # region ap-south-1, profile name: hack
$env:AWS_PROFILE = "hack"
$env:AWS_DEFAULT_REGION = "ap-south-1"
aws sts get-caller-identity
```

Repeat the two `$env:` lines in every new terminal. If the login expires: `aws sso login --profile hack`.

### Check the services first

```powershell
# Bedrock. Save [{"role":"user","content":[{"text":"Say hello in Hindi."}]}] as msg.json
aws bedrock-runtime converse --model-id apac.amazon.nova-lite-v1:0 --messages file://msg.json

# Polly
aws polly synthesize-speech --engine neural --voice-id Kajal --language-code hi-IN --output-format mp3 --text "नमस्ते" hello.mp3
```

If the Bedrock model ID is rejected, run `aws bedrock list-inference-profiles`, pick a Nova ID from the list, and change it in two places: `MODEL_PROFILE` and `MODEL_NAME` in `infra/app.py`.

### Deploy

```powershell
cd infra
npx aws-cdk bootstrap
npx aws-cdk deploy
```

The output `EkMinute.LiveUrl` is the public link. Open it, paste a sample, and check the verdict, the audio player, and that the small line under the verdict does **not** say "keyword rules only" (that line means the model call failed).

### Likely first-deploy problems

| Symptom | Cause and fix |
|---|---|
| Page loads, verdict says "keyword rules only" | The model call failed. Read the function's log in CloudWatch. Usually access denied (enable the model in the Bedrock console, or fix the permission ARNs in `infra/app.py`) or a wrong model ID. |
| Log shows an error about `toolChoice` | The model may not accept a forced tool call. In `model.py`, change `toolChoice` to `{"any": {}}`, or drop it and ask for JSON in the prompt and parse it. |
| No audio player | Polly or S3 failed; read the log. Check the account is fully verified. |
| Link returns 403 Forbidden | The function URL's public permission is missing. Redeploy with a current `aws-cdk-lib`; if it persists, add the `lambda:InvokeFunction` permission for public callers alongside `lambda:InvokeFunctionUrl`. |
| Verdict takes over 3 seconds on a fake link | The website-age lookup timed out. Lower the timeout in `links.rdap_age_days` or skip the lookup for obvious lookalikes. |
| Deploy fails on permissions | The team login needs administrator access. |

After the first successful deploy, update the status table in `README.md` and section 3 here, and commit.

## 7. Remaining work, in order

Stop and re-plan if the live link is not working by the morning of Dec 19. Nothing below matters without it.

### 7.1 Protect the public page (30 minutes)

The link is open to anyone, and each check costs model and voice calls.

- Add a per-address daily limit: a DynamoDB item keyed `RATE#<ip>#<date>` with a counter and an expiry, incremented with a conditional update; return 429 past about 40 checks a day. The caller's address is `event["requestContext"]["http"]["sourceIp"]`.
- Keep the 4,000-character cap in `pipeline.MAX_CHARS`.
- Set a budget alert at $20 in the Billing console.

### 7.2 Voice notes and call recordings (half a day)

Flow:

1. Page asks `POST /upload-url` with the file type; the function returns a temporary S3 upload link for `uploads/<id>.<ext>`.
2. Page uploads the file straight to S3, then calls `POST /check-voice` with the key.
3. The function starts an Amazon Transcribe job (`LanguageCode="hi-IN"`, or language identification with `LanguageOptions=["hi-IN","en-IN"]`), polls every 2 seconds for up to about 50 seconds, fetches the transcript from the link the job returns, deletes the job, and runs `pipeline.check()` on the transcript.
4. The response includes the transcript (scrubbed) so the person can see what was heard.

Changes needed:

- `infra/app.py`: raise the function timeout to 90 seconds; allow `transcribe:StartTranscriptionJob`, `transcribe:GetTranscriptionJob`, `transcribe:DeleteTranscriptionJob`; add a CORS rule on the bucket allowing `PUT` from the live link.
- `handler.py`: the two routes above. Accept only audio types, and cap the size at about 10 MB.
- `index.html`: a file picker that accepts audio, plus a "record" button if time allows.
- Tests: fake the Transcribe client and check that a transcript flows through `pipeline.check()`.

To confirm on the first try: that Transcribe reads the upload using the function's own S3 permission, and that it accepts the format phone voice notes use (OGG/Opus from chat apps; convert to MP3 if not).

If a recording is longer than the wait allows, return a clear "too long, send a shorter clip" message. Do not build a background queue unless there is spare time.

### 7.3 The test set and the score (start collecting now; run on Dec 19)

Target: 100 real scam messages and 100 genuine ones, from relatives and classmates, with their consent.

- Keep the collected messages in a private folder **outside the repo**.
- Before saving, replace names, the receiver's number, account and ID numbers and codes with placeholders. Keep the sender's number and links.
- Include genuine messages that sound alarming (a real "payment due today" notice), since those cause false alarms.
- Two people label each item; a third settles disagreements.
- Split each type randomly into a **practice** half and a **held-back** half. Tune keywords and thresholds on the practice half only. Report the held-back half only.

Build `scripts/evaluate.py`: read a private CSV (`id,text,label,split`), run `pipeline.check()` on each row, and print:

| Measure | Definition |
|---|---|
| Scams caught | Held-back scams rated Scam or Suspicious, out of all held-back scams |
| False alarms | Held-back genuine messages rated Scam or Suspicious, out of all held-back genuine |
| Can't tell rate | Items rated Can't tell, out of all items |
| Time to verdict | Median seconds |

Run it twice, with and without the model, and publish both in the README with the misses and one line on why each was missed. Publish counts only, never the messages.

Also on Dec 19: have 10 to 20 parents or grandparents use the live link, note what confused them, and fix it. Ask one of them, with consent, to appear in the video under their first name.

### 7.4 Family alert (only if 7.1 to 7.3 are done)

Smallest useful version:

1. The page gets an optional "family member's email" field and a tick box "tell them if this is a scam".
2. On a Scam verdict with the box ticked, start a Step Functions workflow.
3. The workflow sends the email through SNS or SES with an "I have seen this" link, and waits on a task token for 5 minutes.
4. The link hits a route that calls `SendTaskSuccess`. On timeout, the workflow emails a second contact if one was given.
5. The email contains the verdict level and time only, never the message text, unless the person ticked "share the message".

That last rule is where Cedar fits: write the sharing rules as Cedar policies and evaluate them with the open-source `cedarpy` library before composing the email. `cedarpy` has compiled parts, so package it for Lambda's Linux ARM platform (`pip install --platform manylinux2014_aarch64 --only-binary=:all: --target ...`) or as a layer.

Note that SES can only send to verified addresses on a new account, and SNS email needs each recipient to confirm a subscription first. For the demo, pre-confirm the family member's address.

### 7.5 Cut order if time runs short

1. Cedar (keep the sharing rule as plain code and say so).
2. The second-contact escalation.
3. The whole family alert.
4. The record button (keep the file picker).

Never cut: the live link, the published score, real users.

### 7.6 Submission (Dec 20)

| When | Task |
|---|---|
| Morning | Record the video |
| Early afternoon | Finish the README and writeup; check the live link on a phone |
| Afternoon | Publish a build story on AWS Builder Center |
| By 8:00 PM | Submit the form, four hours before it closes |

Final README sections: one-line pitch, live link, video, screenshot, "Try it in two minutes", the problem, who it is for, what it does, how it decides, where AWS fits (a table, one row per service with its job), architecture diagram on the page, results, what is built and what is not, known limits, privacy, measured cost per check, how to run it, data and credits, AI tools used, team (who built what), licence.

Video (about 2:50):

| Time | Shot |
|---|---|
| 0:00 | The real user and the call they received |
| 0:15 | One line on why these scams work and what Ek Minute does |
| 0:25 | One continuous take: a real scam message goes in, the verdict and Hindi voice come back |
| 0:55 | The verdict card with its reasons and quotes |
| 1:15 | The family alert, if built |
| 1:40 | A genuine bank message rated "Looks fine" |
| 1:55 | The AWS console: the function, its log, Bedrock, Polly, the table, the diagram |
| 2:25 | The measured results, including false alarms |
| 2:42 | "It only advises", the live link |

Use real screens, blur phone numbers, add English subtitles, and state only numbers that were measured.

## 8. Things not yet verified

- The Bedrock model ID `apac.amazon.nova-lite-v1:0` and whether it accepts a forced tool call.
- The list of official websites in `links.py` (written from memory; check each against the organisation's own material).
- The scam types and their "plain truth" lines (check against the government's published advisories).
- The Hindi wording in `reply.py` and on the page (have a fluent speaker, ideally an older relative, read it).
- Any helpline number before it is shown to users.

## 9. Working habits

- Commit small and often; each teammate commits under their own name.
- Run `python -m pytest` before every push.
- Keep the live link working; break things on a branch.
- Update the README status table whenever a part goes live.
- Record every new library and data source with its licence as it is added.
