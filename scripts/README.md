# Contract verification

From the repository root:

```sh
python3 -m pip install -r scripts/requirements-contract.txt
python3 scripts/check_contract.py
```

The check is offline. It validates `openapi.yaml`, confirms that `product.json`, `openapi.yaml`,
`README.md` and `llms.txt` describe the same products, endpoints and limits, and that every
example client points at the documented base URL. It never sends an API request.

The GitHub Actions template `.github/api-contract-workflow.yml.example` is inactive. To enable
it, copy it to `.github/workflows/api-contract.yml`. Its job needs no API key and no write access.
