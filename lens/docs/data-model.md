# DISCOVER data model

Unified resource graph produced by the read-only DISCOVER agent. Every record is
immutable, `read_only=true`, and carries `source`, `collected_at`, `confidence`.

## Relationships

```
Host   1─N  Software      Software 1:1 EOLStatus
Host   1─N  Service/Process
Product 1─N LicenseEntitlement       Product 1:1 LicenseRule
LicenseLedgerEntry  keyed by (host_id, product_name, version)
```

## Three emitted views

1. **Estate Inventory** — cloud resources (`CloudResource`): service/engine/version,
   EOL/EOS date, region, account, cost delta, owner tags.
2. **Software & Services** — per host (`HostInventory`): OS, installed software,
   running services/processes, with EOL status.
3. **License Ledger** — `LicenseLedgerEntry`: consumed vs entitled, state
   (licensed / unlicensed / over-deployed / under-utilized), licensing model,
   EOL status. Keyed by (host, product, version).

## Provenance enum

`cloud_api | winrm | ssh | entitlement_import | license_rules`
