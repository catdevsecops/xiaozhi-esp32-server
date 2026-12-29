# xiaozhi-esp32-server Helm chart

Helm chart that mirrors [`docker-compose_all.yml`](../../main/xiaozhi-server/docker-compose_all.yml)
as native Kubernetes objects. Built to be consumed as-is by ArgoCD while also
serving as the reference source for a downstream Helm chart.

## Layout

```
k8s/chart/
├── Chart.yaml
├── values.yaml
├── README.md
└── templates/
    ├── _helpers.tpl
    ├── server-deployment.yaml      # xiaozhi-esp32-server (Deployment)
    ├── server-service.yaml
    ├── server-pvc.yaml             # data + model PVCs
    ├── web-deployment.yaml         # manager-api + manager-web (Deployment)
    ├── web-service.yaml
    ├── web-pvc.yaml                # /uploadfile PVC
    ├── mysql-statefulset.yaml      # MySQL (StatefulSet + volumeClaimTemplates)
    ├── mysql-service.yaml          # headless service
    ├── mysql-secret.yaml
    ├── redis-deployment.yaml       # Redis (Deployment)
    ├── redis-service.yaml
    ├── redis-pvc.yaml              # optional
    └── NOTES.txt
```

## Component → workload mapping

| Compose service              | Kubernetes workload | Persistence                              |
| ---------------------------- | ------------------- | ---------------------------------------- |
| `xiaozhi-esp32-server`       | Deployment          | PVC `data` + PVC `model` (SenseVoice)    |
| `xiaozhi-esp32-server-web`   | Deployment          | PVC `uploadfile`                         |
| `xiaozhi-esp32-server-db`    | **StatefulSet**     | `volumeClaimTemplates` (PVC per replica) |
| `xiaozhi-esp32-server-redis` | Deployment          | optional PVC (off by default)            |

The server and web are **independent Deployments**; MySQL is a **StatefulSet**
with a `volumeClaimTemplates`-backed PVC for durable storage. Inter-component
wiring (JDBC URL, Redis host, shared MCP URL) is generated from in-cluster
Service DNS names, so no hardcoded hostnames leak from compose.

## Usage

```bash
# Render / validate locally
helm lint k8s/chart
helm template my-xz k8s/chart

# Install
helm install my-xz k8s/chart -n xiaozhi --create-namespace
```

## Key values

See [`values.yaml`](./values.yaml) for the full set. Highlights:

- `global.timezone` — `TZ` for every container (default `Asia/Shanghai`).
- `*.image.repository` / `*.image.tag` — override registry/tags per component.
- `mysql.persistence.*` — StatefulSet storage (class, size, access modes).
- `server.persistence.data` / `server.model` — config dir and model.pt volumes.
- `web.persistence` — `/uploadfile` volume.
- `redis.persistence.enabled` — enable Redis durability (off; cache only).
- `redis.password` — optional Redis AUTH (empty = no auth, as in compose).

## MySQL credentials

There is **no default password** — the chart always consumes the DB password
from a Secret, and you must pick exactly one source:

| Source | How | When |
| --- | --- | --- |
| **existingSecret** | `mysql.auth.existingSecret=<name>` (key `mysql.auth.passwordKey`, default `mysql-root-password`) | You already manage the Secret (SOPS, sealed-secrets, manual). Preferred for prod. |
| **chart-managed** | `mysql.auth.rootPassword=<value>` | Dev / quick installs. Rendering **fails** if left empty with no other source. |
| **External Secrets** (opt-in) | `mysql.externalSecrets.enabled=true` + `secretStoreRef` + `remoteRef`/`dataFrom` | You run [External Secrets Operator](https://external-secrets.io) and pull from Vault/AWS SM/GCP SM/etc. |

All three materialize (or reference) the **same Secret name**, so the MySQL
StatefulSet and the web Deployment wire up identically regardless of source.

### External Secrets example

```yaml
mysql:
  externalSecrets:
    enabled: true
    apiVersion: external-secrets.io/v1
    secretStoreRef:
      name: vault-backend
      kind: ClusterSecretStore
    refreshInterval: 1h
    remoteRef:
      key: secret/data/xiaozhi/mysql   # backend path
      property: root_password          # field within that secret
    # or pull every key from a backend secret instead of remoteRef:
    # dataFrom:
    #   key: secret/data/xiaozhi/mysql
```

Precedence: `existingSecret` > `externalSecrets.enabled` > chart-managed
`rootPassword`. Guard rails fail rendering early if a selected source is
missing a required field (store ref, remote key, or password).

## Production notes

- Supply the MySQL password via `existingSecret` or External Secrets — never
  leave credentials in plain `values.yaml` committed to git.
- The `SenseVoiceSmall/model.pt` file is large and not shipped in the image.
  Pre-populate the `server-model` PVC (initContainer download, pre-seeded
  volume, or a model-baked image) before the server can serve.
- `server` / `web` use `strategy: Recreate` because they mount `ReadWriteOnce`
  volumes; switch to `RollingUpdate` only with `ReadWriteMany` storage.

## ArgoCD

An example `Application` is provided at
[`../argocd/application.yaml`](../argocd/application.yaml). Point `repoURL` /
`targetRevision` at your fork and `path` at `k8s/chart`.
