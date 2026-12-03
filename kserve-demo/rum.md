# Build (Antes da apresentação):
sudo sysctl fs.inotify.max_user_watches=524288 fs.inotify.max_user_instances=512
docker compose up -d --build
docker exec -it kserve-control ./setup-kserve.sh

# passos para caso de timeout:


docker exec -it kserve-control kubectl get pods -n cert-manager

docker exec -it kserve-control ./setup-kserve.sh

# Run (Na hora da apresentação - Terminal 1):

docker exec -it kserve-control bash

kubectl apply -f manifests/iris-v1.yaml
kubectl wait --for=condition=Ready --timeout=180s inferenceservice/sklearn-iris
kubectl port-forward --address 0.0.0.0 -n kourier-system svc/kourier 8080:80

# Test (Abrir Terminal 2 na máquina host):

# 1. Rota :predict (Cliente -> Roteador -> Transformer -> Predictor)
curl -s -X POST http://sklearn-iris.default.127.0.0.1.sslip.io:8080/v1/models/sklearn-iris:predict \
  -H "Content-Type: application/json" \
  -d '{"flores": [[5.1, 3.5, 1.4, 0.2], [6.8, 2.8, 4.8, 1.4], [6.7, 3.0, 5.2, 2.3]]}'

# 2. Rota :explain (Cliente -> Roteador -> Transformer -> Explainer -> Predictor)
curl -s -X POST http://sklearn-iris.default.127.0.0.1.sslip.io:8080/v1/models/sklearn-iris:explain \
  -H "Content-Type: application/json" \
  -d '{"flores": [[6.8, 2.8, 4.8, 1.4]]}'

# 3. Ativar Canary Endpoint (80% Default / 20% Canary)
docker exec -it kserve-control kubectl apply -f manifests/iris-canary.yaml
docker exec -it kserve-control kubectl get revisions

# Limpeza e apagar o contêiner:
docker exec -it kserve-control kind delete cluster --name demo-kserve
docker compose down