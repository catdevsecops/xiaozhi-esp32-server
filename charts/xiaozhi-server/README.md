# xiaozhi-esp32-server Helm chart

Helm chart that mirrors [`docker-compose_all.yml`](../../main/xiaozhi-server/docker-compose_all.yml)
as native Kubernetes objects. Built to be consumed as-is by ArgoCD while also
serving as the reference source for a downstream Helm chart.

## Layout

```
charts/xiaozhi-server/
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
    ├── mysql-externalsecret.yaml   # External Secrets (opt-in)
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
# Render / validate locally (from repo root)
helm lint charts/xiaozhi-server
helm template my-xz charts/xiaozhi-server --set mysql.auth.rootPassword=dev

# Install from local sources
helm install my-xz charts/xiaozhi-server -n xiaozhi --create-namespace \
  --set mysql.auth.rootPassword=dev

# Install the published chart from GHCR (OCI)
helm install my-xz oci://ghcr.io/claytonsilva/charts/xiaozhi-server \
  --version 0.1.0 -n xiaozhi --create-namespace \
  --set mysql.auth.existingSecret=xiaozhi-mysql-credentials
```

## Publishing (OCI / GHCR)

On every push to `main` that touches `charts/**`, the
[`helm-release`](../../.github/workflows/helm-release.yml) workflow packages
this chart and pushes it to:

```
oci://ghcr.io/claytonsilva/charts/xiaozhi-server:<Chart.yaml version>
```

**Version contract:** the workflow refuses to overwrite an already-published
version, so **bump `version:` in `Chart.yaml` on every chart change** — an
un-bumped push fails fast instead of silently no-op'ing. `version` is the chart
SemVer; `appVersion` tracks the application image tag family.

## Key values

See [`values.yaml`](./values.yaml) for the full set. Highlights:

- `global.timezone` — `TZ` for every container (default `Asia/Shanghai`).
- `*.image.repository` / `*.image.tag` — override registry/tags per component.
- `mysql.persistence.*` — StatefulSet storage (class, size, access modes).
- `server.persistence.data` / `server.model` — config dir and model.pt volumes.
- `server.managerApi` — initial `data/.config.yaml` bootstrap (see below).
- `server.livenessProbe` / `server.readinessProbe` — TCP probes on the WS port.
- `web.persistence` — `/uploadfile` volume.
- `redis.persistence.enabled` — enable Redis durability (off; cache only).
- `redis.password` — optional Redis AUTH (empty = no auth, as in compose).

## Server bootstrap (`data/.config.yaml`)

The server reads `data/.config.yaml` on boot and **crashes** if it is missing.
In manager-api mode that file only needs `server.{ip,port,http_port}` plus the
`manager-api.{url,secret}` — everything else lives in the DB. With
`server.managerApi.enabled=true` (default) the chart closes this gap:

- a **ConfigMap** holds the minimal config (no secret);
- a chart-managed **Secret** holds `manager-api.secret`;
- an **idempotent initContainer** stitches them into `data/.config.yaml` on the
  data PV **only if the file is absent** — so runtime writes (wake words, TTS
  output) and manual edits survive restarts.

The `manager-api.secret` changes on every from-scratch deploy of the
manager-api (it is the `server.secret` from the 参数管理 page), so there is **no
default** — supply one or rendering fails:

| Source | How |
| --- | --- |
| **chart-managed** | `server.managerApi.auth.secret=<value>` (via `--set` / ArgoCD; never commit it). |
| **existingSecret** | `server.managerApi.auth.existingSecret=<name>` (key `server.managerApi.auth.secretKey`, default `manager-api-secret`). Preferred for prod / ExternalSecret. |

`server.managerApi.url` defaults to the **in-cluster** web service
(`http://<web-svc>:<port>/xiaozhi`). This is the **internal** server↔manager-api
wiring and must not be confused with the **external WSS/OTA** URLs handed to
ESP32 devices (`server.websocket`, `server.ota`) — those are manager-api
**system parameters** stored in the DB, not chart values, and should point at
your public DNS (e.g. `wss://…/xiaozhi/v1/`).

> If the manager-api was redeployed and its secret changed, update
> `server.managerApi.auth.secret` **and** delete the stale `data/.config.yaml`
> so the initContainer re-bootstraps it.

### Local ASR / model (opt-in)

`server.model.enabled` defaults to **false**: the typical install (manager-api +
ASR via API, e.g. `ASR_QwenAsrIntl`) does **not** need a local SenseVoiceSmall
model. Enable it only if you run ASR locally. When enabled, an initContainer
fetches `model.pt` (~893MB) idempotently from `server.model.download.url`,
which defaults to the ModelScope direct link from `docs/Deployment_all.md`
(`https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt`).
Clear the url to disable the download and supply the file out-of-band instead.
For the Whisper (sherpa-onnx) ASR, use `server.model.download.files` (multi-file)
instead of the single `url`.

The download initContainer runs as **root** by default
(`server.model.download.securityContext`, `runAsUser/runAsGroup: 0`). Model PVs
are commonly created root-owned (`0700`), so the curl image's non-root UID would
otherwise fail to read existing files (its `-f` idempotency check never
short-circuits) and fail to write downloads (`curl` exits 23), leaving the
server in `Init:CrashLoopBackOff`. Only the download step runs as root; the
server container is unaffected. `fsGroup` on the pod `securityContext` is **not**
a reliable substitute because local/hostPath PVs do not honor it. Set
`server.model.download.securityContext: {}` to inherit the pod default when your
storage already grants write access.

### Seed selectors (`web.seed`)

The manager-api seeds its DB on first deploy via Liquibase, gated by context
selectors it reads from env. The chart exposes them as values and injects them
as `SEED_LANG` / `SEED_ASR` env vars (only when set) — no need to mount
`application.yml`:

| Value | Env | Effect (FIRST deploy only) |
| --- | --- | --- |
| `web.seed.lang` | `SEED_LANG` | `""`→zh (default), `en`/`pt` localize user-facing seed data. |
| `web.seed.asr` | `SEED_ASR` | `""`→local FunASR (default), `SEED_ASR_API` flips agent templates to API ASR (`ASR_OpenaiASR`). |

Pair `web.seed.asr=SEED_ASR_API` with the default `server.model.enabled=false`
for a from-scratch deploy that comes up on API ASR with no local model. These
only take effect at first deploy (Liquibase runs each changeSet once); the
`SEED_ASR_API` changeset ships in the manager-api image.

> **Out of chart scope:** local FunASR still needs a complete image build, and
> changing ASR on an *already-seeded* DB means a manual update + invalidating the
> `server:config` Redis cache — neither is driven by this chart.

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
[`../../k8s/argocd/application.yaml`](../../k8s/argocd/application.yaml). It
defaults to the published OCI chart (`oci://ghcr.io/claytonsilva/charts`,
`chart: xiaozhi-server`, `targetRevision: <version>`) and includes a commented
git-sources alternative (`path: charts/xiaozhi-server`).
