# StudySnap



https://github.com/user-attachments/assets/fb696db0-ca8f-4bd9-8688-c832c05a7f72


StudySnap turns lecture notes into a study deck: a summary, flashcards and a multiple-choice quiz. It is a fully serverless application on AWS, with Amazon Bedrock generating the study material.

## Overview

Students often have pages of notes before an exam and no time to turn them into something they can revise from. StudySnap takes pasted notes and returns:

- **Summary and key points** of the material in plain language.
- **Flashcards** that can be flipped and browsed.
- **A quiz** of multiple-choice questions with instant feedback and explanations.
- **A share link** so a deck can be sent to a study group. Shared decks expire automatically after 30 days.

## Architecture

```
Browser (static site on Amazon S3)
        |  POST /decks, GET /decks/{id}
        v
Amazon API Gateway (HTTP API)
        |
        v
AWS Lambda (Python 3.12, arm64) ----> Amazon Bedrock (Converse API, Nova Lite)
        |
        v
Amazon DynamoDB (decks, TTL-based cleanup)
```

| Service | Role |
|---|---|
| Amazon Bedrock | Generates the summary, flashcards and quiz from the notes |
| AWS Lambda | Serverless backend, billed per request; arm64 for lower cost |
| Amazon API Gateway (HTTP API) | REST endpoints with CORS |
| Amazon DynamoDB | Stores decks for share links; TTL removes expired decks |
| Amazon S3 | Hosts the single-page frontend |
| AWS SAM | Defines all infrastructure as code |

The application fits within the AWS Free Tier for typical student use. Bedrock is billed per token, at a fraction of a cent per deck.

## Prerequisites

- An AWS account
- [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html), configured with `aws configure`
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- Access to **Amazon Nova Lite** enabled in the Bedrock console (Bedrock > Model access)

## Getting started

Deploy the full stack with one command:

```bash
git clone https://github.com/rmr2024/StudySnap.git
cd StudySnap
./deploy.sh
```

The script builds and deploys the stack, connects the frontend to the API, uploads the frontend to S3 and prints the live URL.

To use a different region or model:

```bash
AWS_REGION=us-west-2 ./deploy.sh
sam deploy --parameter-overrides ModelId=amazon.nova-micro-v1:0
```

To remove all resources, empty the frontend bucket and run `sam delete --stack-name studysnap`.

## Testing

```bash
pip install boto3 pytest
pytest -q tests
```

The tests cover JSON extraction from model replies, filtering of malformed flashcards and quiz items, input validation, and the end-to-end request path with Bedrock and DynamoDB mocked. They run on every push through GitHub Actions.

## Project structure

```
StudySnap/
  template.yaml        AWS SAM template: API, Lambda functions, DynamoDB, S3
  deploy.sh            One-command deployment script
  backend/app.py       Lambda handlers and Bedrock prompt
  frontend/index.html  Single-page application (no build step)
  tests/test_app.py    Unit tests
```

## Design notes

- Model output is validated before it is saved, so a malformed reply cannot break the interface.
- Notes are limited to 20,000 characters to keep latency and cost predictable.
- Deck IDs are validated against a strict pattern before any database lookup.
- IAM permissions follow least privilege: each Lambda function receives only the DynamoDB permissions it needs.

## Roadmap

- Upload PDFs and photos of handwritten notes (Amazon Textract)
- Spaced-repetition scheduling for flashcards
- Sign-in with Amazon Cognito to save personal decks
- Export decks to Anki

## License

Licensed under the MIT License. See [LICENSE](LICENSE).
