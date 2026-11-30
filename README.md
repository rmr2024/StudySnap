# ⚡ StudySnap

> Paste your lecture notes → get a **summary, flashcards and a quiz** in seconds.
> Built fully serverless on **AWS** with **Amazon Bedrock**.

**Off Campus code:** `HTCKVY`

![CI](https://github.com/rmr2024/studysnap/actions/workflows/ci.yml/badge.svg)

---

## 🎯 The problem

Every student has pages of notes the night before an exam and no time to turn them into something they can actually revise from. Making flashcards and practice questions by hand takes hours.

## 💡 The solution

StudySnap turns raw notes into a ready-to-use study deck:

- 📝 **Summary + key points**: the whole lecture in plain language
- 🃏 **Flashcards**: tap to flip, arrow through them
- ✅ **Quiz**: multiple choice with instant feedback and explanations
- 🔗 **Share link**: send a deck to your study group (decks auto-expire after 30 days)

## 🏗️ Architecture

```
 Browser (S3 static site)
        │  POST /decks, GET /decks/{id}
        ▼
 Amazon API Gateway (HTTP API)
        │
        ▼
 AWS Lambda (Python 3.12, arm64) ──► Amazon Bedrock (Converse API, Nova Lite)
        │
        ▼
 Amazon DynamoDB (decks, TTL auto-cleanup)
```

| AWS service | Why |
|---|---|
| **Amazon Bedrock** | Generates the summary, flashcards and quiz from notes |
| **AWS Lambda** | Serverless backend, pay-per-request, arm64 for lower cost |
| **API Gateway (HTTP API)** | Cheap, fast REST endpoints with CORS |
| **DynamoDB** | Stores decks for share links; TTL deletes old ones automatically |
| **S3** | Hosts the single-page frontend |
| **AWS SAM** | All infrastructure as code: one command to deploy |

Everything fits comfortably in the AWS Free Tier for a student project (Bedrock calls are billed per token and cost fractions of a cent per deck).

## 🚀 Deploy it yourself (one command)

**Prerequisites:** an AWS account, [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) configured (`aws configure`), [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html), and access to **Amazon Nova Lite** enabled in the Bedrock console (*Bedrock → Model access*).

```bash
git clone https://github.com/rmr2024/studysnap.git
cd studysnap
./deploy.sh
```

The script builds and deploys the stack, wires the frontend to your API, uploads it to S3 and prints your live URL.

Use a different region or model:

```bash
AWS_REGION=us-west-2 ./deploy.sh
sam deploy --parameter-overrides ModelId=amazon.nova-micro-v1:0
```

To delete everything: `sam delete --stack-name studysnap` (empty the frontend bucket first).

## 🧪 Tests

```bash
pip install boto3 pytest
pytest -q tests
```

Tests cover JSON extraction from model replies, filtering of malformed flashcards and quiz items, input validation, and the happy path (Bedrock and DynamoDB are mocked). They run on every push via GitHub Actions.

## 📁 Project structure

```
studysnap/
├── template.yaml        # AWS SAM: API, Lambdas, DynamoDB, S3
├── deploy.sh            # one-command deploy
├── backend/app.py       # Lambda handlers + Bedrock prompt
├── frontend/index.html  # single-page app (no build step)
└── tests/test_app.py    # unit tests
```

## 🔒 Design notes

- Model output is **validated** before saving, so a malformed reply never breaks the UI.
- Notes are capped at 20k characters to keep latency and cost predictable.
- Deck IDs are validated against a strict pattern before any database lookup.
- Least-privilege IAM: each Lambda only gets the DynamoDB permissions it needs.

## 🛣️ Roadmap

- [ ] Upload PDFs and photos of handwritten notes (Amazon Textract)
- [ ] Spaced-repetition scheduling for flashcards
- [ ] Sign-in with Amazon Cognito to save personal decks
- [ ] Export decks to Anki

## 📄 License

MIT © R Meenakshi Reddy
