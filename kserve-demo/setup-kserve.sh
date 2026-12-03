#!/usr/bin/env bash
set -e

CLUSTER_NAME="demo-kserve"

if ! kind get clusters | grep -q "^${CLUSTER_NAME}$"; then
  echo ">>> Criando cluster Kubernetes (${CLUSTER_NAME})..."
  kind create cluster --name "${CLUSTER_NAME}"
fi

echo ">>> Fazendo build e carregando imagens locais no Kind..."
docker build -t local/iris-transformer:v1 ./transformer
docker build -t local/iris-explainer:v1 ./explainer
kind load docker-image local/iris-transformer:v1 --name "${CLUSTER_NAME}"
kind load docker-image local/iris-explainer:v1 --name "${CLUSTER_NAME}"

echo ">>> Instalando Knative Serving + Kourier (Roteador / Canary)..."
kubectl apply -f https://github.com/knative/serving/releases/download/knative-v1.15.2/serving-crds.yaml
kubectl apply -f https://github.com/knative/serving/releases/download/knative-v1.15.2/serving-core.yaml
kubectl apply -f https://github.com/knative/net-kourier/releases/download/knative-v1.15.1/kourier.yaml

kubectl patch configmap/config-network -n knative-serving --type merge \
  -p '{"data":{"ingress-class":"kourier.ingress.networking.knative.dev"}}'
kubectl patch configmap/config-domain -n knative-serving --type merge \
  -p '{"data":{"127.0.0.1.sslip.io":""}}'

echo ">>> Instalando cert-manager e KServe..."
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.15.3/cert-manager.yaml
kubectl wait --for=condition=Available --timeout=180s -n cert-manager deployment/cert-manager-webhook

kubectl apply --server-side -f https://github.com/kserve/kserve/releases/download/v0.14.1/kserve.yaml
kubectl wait --for=condition=Available --timeout=180s -n kserve deployment/kserve-controller-manager
kubectl apply --server-side -f https://github.com/kserve/kserve/releases/download/v0.14.1/kserve-cluster-resources.yaml

echo ">>> Ambiente completo"