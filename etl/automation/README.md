# Local n8n monitoring

Requires Docker Desktop running with Linux containers. n8n Community is self-hosted; no paid n8n Cloud subscription is required.

```sh
cd etl/automation
docker compose up -d
```

Open http://localhost:5678 and create the local owner account. The service binds only to the laptop's loopback interface. Its named Docker volume preserves workflows, credentials and the encryption key across container restarts. Do not delete that volume to stop the service; use `docker compose stop`.

## Configure and publish

1. Import `energy-refresh-monitor.json` through the n8n workflow menu.
2. Create a **Header Auth** credential named as you prefer, with header name `X-Energy-Token` and a strong random secret. Select it in the webhook node.
3. Set `ENERGY_WEBHOOK_URL=http://localhost:5678/webhook/energy-etl` and the matching `ENERGY_WEBHOOK_TOKEN` in your private root `.env`.
4. Create an SMTP credential and select it in **Email owner**. For Gmail, use `smtp.gmail.com`, port `465`, SSL/TLS enabled and an app password from the sending Google account. Do not use the ordinary account password. Google requires 2-Step Verification for app passwords.
5. Replace both example email addresses with your intended sender and recipient.
6. Save and **Publish** the workflow. The ETL uses the production `/webhook/energy-etl` URL; `/webhook-test/` works only while listening for a test event.

The exported template has no credential bindings, real recipient, tokens or runtime data. Each installation must configure its own credentials. SMTP authentication does not provide Google Sheets access; Sheets is not part of this version.

## Behaviour and limits

Python queues events under `etl/state/webhook_outbox` before sending. A matching acknowledgement removes the queued event. Failures remain queued; there is no automatic retry scheduler. To retry without rerunning the database load, from the repository root:

```sh
python etl/src/retry_webhooks.py --env-file .env --state etl/state
```

The workflow validates incoming fields, remembers the last 10,000 event IDs and suppresses duplicate alerts. Production executions are serialised to reduce concurrent duplicate processing. This is bounded deduplication, not a permanent exactly-once guarantee.

The webhook acknowledges receipt **before** SMTP delivery. If SMTP fails, the ETL may already show the event as delivered to n8n. Inspect failed **Executions** and retry the email node; resending the same webhook ID intentionally suppresses another alert. There is no external monitor for n8n itself. Docker, n8n and an internet connection must be available to send mail.

Source review is currently required after each successful refresh, so a repeated manual refresh receives a new event ID and can produce another review email even when no records were added. The story's reviewed source hash never changes automatically.

## Validation

The original local installation passed marked synthetic success, failure, authentication and duplicate tests without database writes. The email-enabled workflow completed a marked SMTP test successfully. The public template requires configuration before it can reproduce that test. Offline tests cover queue retention, acknowledgement validation and isolation of notification failures from database success.

References: [n8n Docker installation](https://docs.n8n.io/hosting/installation/docker/), [Google app passwords](https://support.google.com/mail/answer/185833).
