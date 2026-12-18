# Ek Minute

**Check before you pay.** A one-minute second opinion, in Hindi, for a suspicious call or message.

Built for Winter Hacks (WeMakeDevs x AWS Builder Center), December 17-20, 2026.

## Status

Work in progress. This section is updated as parts go live.

| Part | Status |
|---|---|
| Text check with a rule-based verdict and Hindi reply | Built, tested locally |
| Web page | Built, tested locally |
| Deploy on AWS (Lambda, DynamoDB, S3, Bedrock, Polly) | Written, not yet deployed |
| Voice notes and call recordings | Not built |
| Family alert | Not built |

## What it does

Paste a message you are unsure about. Ek Minute gathers evidence, applies fixed rules, and answers with one of four levels and the reasons:

| Level | Meaning |
|---|---|
| धोखा है · Scam | Do not pay, do not share any code, end the call |
| शक है · Suspicious | Do not act on it; call the organisation yourself |
| ठीक लगता है · Looks fine | Nothing wrong found |
| पक्का नहीं कह सकते · Can't tell | Treat it as suspicious and ask a family member |

It only advises. It never blocks a call or touches money.

## How it decides

**Code decides. The model only proposes evidence.**

1. **Scrub.** One-time codes, card, account and ID numbers are masked before anything else sees the text.
2. **Signals.** Keyword rules in English, Hindi and Hinglish look for eight signals, such as a request for an OTP or a threat of arrest. A model on Amazon Bedrock may add signals the keywords missed.
3. **Quote check.** A signal counts only if it comes with a quote that really appears in the message. The model cannot invent a reason.
4. **Links.** Each link is checked against a list of real sites, and flagged if it imitates one, is shortened, or its website is under 90 days old.
5. **Known scripts.** The wording is compared with a library of eleven scam types.
6. **Rules.** Fixed rules in [rules.py](src/ekminute/rules.py) set the level. The same evidence always gives the same answer.
7. **Reply.** Fixed Hindi and English wording, spoken with Amazon Polly.

If the model call fails, the check still completes with keyword signals.

## Run it on your computer

No AWS account is needed for this mode, which uses keyword rules only.

```
python scripts/serve_local.py
```

Then open http://localhost:8000.

## Tests

```
pip install pytest
python -m pytest
```

## Deploy on AWS

```
cd infra
pip install -r requirements.txt
npx aws-cdk bootstrap
npx aws-cdk deploy
```

The command prints the live link.

## Known limits

- Text only so far.
- The list of real websites and the scam library are short and hand-written.
- Not yet measured on real messages. Results will be published here, including the misses.
- A scam type that is not in the library may be rated "Can't tell" or missed.

## AI tools used

Claude Code (Anthropic) was used to write and test code in this repository.

## Licence

MIT
