# Go example

Go 1.21+, standard library only.

```sh
export WALOOKUP_API_KEY=YOUR_API_KEY
MODE=single go run .
```

`MODE` is one of `single`, `batch`, `bulk`. Optional environment variables: SERVICE_TYPE, IDENTIFIER, IDENTIFIERS, FILE, COUNTRY, TASK_ID, API_BASE_URL.
Keep the key on a trusted server and never commit it.
