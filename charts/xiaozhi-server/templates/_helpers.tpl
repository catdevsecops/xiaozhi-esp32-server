{{/*
Chart name.
*/}}
{{- define "xiaozhi.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/*
Fully qualified release name, respecting fullnameOverride.
*/}}
{{- define "xiaozhi.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- $name := default .Chart.Name .Values.nameOverride -}}
{{- if contains $name .Release.Name -}}
{{- .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{/*
Chart label value (name-version).
*/}}
{{- define "xiaozhi.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/*
Common labels.
*/}}
{{- define "xiaozhi.labels" -}}
helm.sh/chart: {{ include "xiaozhi.chart" . }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/part-of: xiaozhi-esp32-server
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
{{- end -}}

{{/*
Per-component name: <fullname>-<component>.
Usage: {{ include "xiaozhi.componentName" (dict "ctx" . "component" "server") }}
*/}}
{{- define "xiaozhi.componentName" -}}
{{- printf "%s-%s" (include "xiaozhi.fullname" .ctx) .component | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/*
Selector labels for a component.
Usage: {{ include "xiaozhi.selectorLabels" (dict "ctx" . "component" "server") }}
*/}}
{{- define "xiaozhi.selectorLabels" -}}
app.kubernetes.io/name: {{ include "xiaozhi.name" .ctx }}
app.kubernetes.io/instance: {{ .ctx.Release.Name }}
app.kubernetes.io/component: {{ .component }}
{{- end -}}

{{/*
Service name helpers — stable DNS names used for inter-component wiring.
*/}}
{{- define "xiaozhi.server.serviceName" -}}
{{- include "xiaozhi.componentName" (dict "ctx" . "component" "server") -}}
{{- end -}}

{{- define "xiaozhi.web.serviceName" -}}
{{- include "xiaozhi.componentName" (dict "ctx" . "component" "web") -}}
{{- end -}}

{{- define "xiaozhi.mysql.serviceName" -}}
{{- include "xiaozhi.componentName" (dict "ctx" . "component" "mysql") -}}
{{- end -}}

{{- define "xiaozhi.redis.serviceName" -}}
{{- include "xiaozhi.componentName" (dict "ctx" . "component" "redis") -}}
{{- end -}}

{{/*
Seed language for manager-api (SEED_LANG), derived from the single
global.language knob. Explicit web.seed.lang wins (advanced override).
Mapping: pt_BR -> pt, en -> en, zh/"" -> "" (empty = Liquibase seed default zh).
Returns an empty string when nothing should be injected.
*/}}
{{- define "xiaozhi.seedLang" -}}
{{- if .Values.web.seed.lang -}}
{{- .Values.web.seed.lang -}}
{{- else -}}
{{- $lang := .Values.global.language | default "" -}}
{{- if eq $lang "pt_BR" -}}pt
{{- else if eq $lang "en" -}}en
{{- end -}}
{{- end -}}
{{- end -}}

{{/*
Image pull secrets block.
*/}}
{{- define "xiaozhi.imagePullSecrets" -}}
{{- with .Values.global.imagePullSecrets }}
imagePullSecrets:
{{- toYaml . | nindent 2 }}
{{- end }}
{{- end -}}
