# PHP example

PHP 8 with the curl extension.

```sh
export WALOOKUP_API_KEY=YOUR_API_KEY
MODE=single php client.php
```

`MODE` is one of `single`, `batch`, `bulk`. Optional environment variables: SERVICE_TYPE, IDENTIFIER, IDENTIFIERS, FILE, COUNTRY, TASK_ID, API_BASE_URL.
Keep the key on a trusted server and never commit it.
