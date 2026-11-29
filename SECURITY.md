# Security

## Vulnerable by design

Parts of this repository are deliberately insecure so they can be studied: prompt-injection targets, weak filters, poisoned training data. They are labelled as such in the code and on the site.

- Run labs only on machines you control, with **synthetic data**.
- The lab server binds to `127.0.0.1` and refuses other addresses unless started with `--allow-remote`. Do not expose it to a network you do not control.
- Never put real credentials, customer data or personal information into a lab, a prompt or a log.
- Every "secret" in this repository (for example `LAB-SECRET-7294`) is fictional.

## Reporting a problem

If you find something that is unintentionally insecure (for example, the lab server accepting requests it should reject), please open a GitHub issue. For anything sensitive, use GitHub's private vulnerability reporting on this repository.
