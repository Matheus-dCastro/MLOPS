#!/usr/bin/env bash
set -e

CLUSTER_NAME="demo-kserve"

if ! kind get clusters | grep -q "^${CLUSTER_NAME}$"; then
  echo ">>> Criando cluster Kubernetes (${CLUSTER_NAME})..."
  kind create cluster --name "${CLUSTER_NAME}"
fi

echo ">>> Fazendo build e carregando imagens locais no Kind..."
docker build -t kind.local/iris-transformer:v1 ./transformer
docker build -t kind.local/iris-explainer:v1 ./explainer
kind load docker-image kind.local/iris-transformer:v1 --name "${CLUSTER_NAME}"
kind load docker-image kind.local/iris-explainer:v1 --name "${CLUSTER_NAME}"

echo ">>> Instalando Knative Serving + Kourier (Roteador / Canary)..."
kubectl apply -f https://github.com/knative/serving/releases/download/knative-v1.15.2/serving-crds.yaml
kubectl apply -f https://github.com/knative/serving/releases/download/knative-v1.15.2/serving-core.yaml
kubectl apply -f https://github.com/knative/net-kourier/releases/download/knative-v1.15.1/kourier.yaml

kubectl patch configmap/config-network -n knative-serving --type merge \
  -p '{"data":{"ingress-class":"kourier.ingress.networking.knative.dev"}}'
kubectl patch configmap/config-domain -n knative-serving --type merge \
  -p '{"data":{"127.0.0.1.sslip.io":""}}'
kubectl patch configmap/config-deployment -n knative-serving --type merge \
  -p '{"data":{"registries-skipping-tag-resolving":"kind.local,ko.local,dev.local"}}'

kubectl wait --for=condition=Available --timeout=300s -n knative-serving \
  deployment/activator deployment/autoscaler deployment/controller deployment/webhook deployment/net-kourier-controller
kubectl wait --for=condition=Available --timeout=300s -n kourier-system \
  deployment/3scale-kourier-gateway

echo ">>> Instalando cert-manager e KServe..."
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.15.3/cert-manager.yaml
kubectl wait --for=condition=Available --timeout=300s -n cert-manager \
  deployment/cert-manager deployment/cert-manager-cainjector deployment/cert-manager-webhook

kubectl apply --server-side -f https://github.com/kserve/kserve/releases/download/v0.14.1/kserve.yaml
kubectl wait --for=condition=Ready --timeout=180s -n kserve certificate/serving-cert
kubectl wait --for=condition=Available --timeout=300s -n kserve deployment/kserve-controller-manager

echo ">>> Configurando KServe para usar Kourier (desabilitando Istio VirtualService)..."
kubectl patch configmap/inferenceservice-config -n kserve --type merge \
  -p '{"data":{"ingress":"{\"ingressGateway\":\"knative-serving/knative-ingress-gateway\",\"localGateway\":\"knative-serving/knative-local-gateway\",\"localGatewayService\":\"knative-local-gateway.istio-system.svc.cluster.local\",\"ingressDomain\":\"127.0.0.1.sslip.io\",\"ingressClassName\":\"kourier.ingress.networking.knative.dev\",\"domainTemplate\":\"{{ .Name }}-{{ .Namespace }}.{{ .IngressDomain }}\",\"urlScheme\":\"http\",\"disableIstioVirtualHost\":true,\"disableIngressCreation\":false}"}}'
kubectl rollout restart deployment/kserve-controller-manager -n kserve
kubectl rollout status deployment/kserve-controller-manager -n kserve --timeout=300s

echo ">>> Aplicando recursos padrão do KServe (ClusterServingRuntimes)..."
for attempt in 1 2 3; do
  if kubectl apply --server-side -f https://github.com/kserve/kserve/releases/download/v0.14.1/kserve-cluster-resources.yaml; then
    break
  fi
  if [ "$attempt" -eq 3 ]; then
    exit 1
  fi
  echo "Webhook do KServe ainda aquecendo, tentando novamente em 5s..."
  sleep 5
done

echo ">>> Ambiente completo"