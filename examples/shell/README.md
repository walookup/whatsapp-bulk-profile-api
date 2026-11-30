# Shell / curl example

`bash`, `curl` and `jq`.

```sh
export WALOOKUP_API_KEY=YOUR_API_KEY
MODE=single ./client.sh
```

`MODE` is one of `single`, `batch`, `bulk`. Optional environment variables: SERVICE_TYPE, IDENTIFIER, IDENTIFIERS, FILE, COUNTRY, TASK_ID, API_BASE_URL.
Keep the key on a trusted server and never commit it.
