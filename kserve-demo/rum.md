# Build e Setup (Antes da apresentação)

```bash
sudo sysctl fs.inotify.max_user_watches=524288 fs.inotify.max_user_instances=512
docker compose up -d --build
docker exec -it kserve-control ./setup-kserve.sh
```

> O `setup-kserve.sh` já:
> - Faz o build e carrega `kind.local/iris-transformer:v1` e `kind.local/iris-explainer:v1` no Kind (prefixo `kind.local/` evita que o Knative tente resolver tags no Docker Hub)
> - Configura `registries-skipping-tag-resolving` no Knative (`kind.local,ko.local,dev.local`)
> - Configura o KServe para usar o Kourier (`disableIstioVirtualHost: true`) e reinicia o `kserve-controller-manager`

## Caso já exista um cluster anterior ou ocorra timeout

Se você já tinha criado o cluster antes desta correção, recrie o `InferenceService` (ou o cluster, se preferir começar limpo):

```bash
# Opção A: atualizar um cluster já existente
docker exec -it kserve-control kubectl delete inferenceservice sklearn-iris --ignore-not-found
docker exec -it kserve-control ./setup-kserve.sh

# Opção B: se houver timeout no cert-manager/kserve
docker exec -it kserve-control kubectl get pods -n cert-manager
docker exec -it kserve-control kubectl get pods -n kserve
docker exec -it kserve-control ./setup-kserve.sh
```

---

# Run (Na hora da apresentação - Terminal 1)

```bash
docker exec -it kserve-control bash
```

Dentro do contêiner `kserve-control`:

```bash
kubectl apply -f manifests/iris-v1.yaml
kubectl wait --for=condition=Ready --timeout=240s inferenceservice/sklearn-iris
kubectl get isvc sklearn-iris
kubectl get pods
kubectl port-forward --address 0.0.0.0 -n kourier-system svc/kourier 8080:80
```

> Todos os pods (`sklearn-iris-predictor-*`, `sklearn-iris-transformer-*` e `sklearn-iris-explainer-*`) devem estar `2/2 Running` e `READY=True` em `kubectl get isvc sklearn-iris`.

---

rode isso assim q a porta 8080 for ativada no terminal 1:

```bash
    docker exec -it kserve-control kubectl delete -f manifests/iris-v1.yaml    
    docker exec -it kserve-control kubectl apply -f manifests/iris-v1.yaml     
    docker exec -it kserve-control kubectl wait --for=condition=Ready          
    --timeout=240s inferenceservice/sklearn-iris
    docker exec -it kserve-control kubectl get isvc,pods
```

n fazer commit das mudanças feitas no terminal nesse ponto apos rodar esse comando

# Test (Abrir Terminal 2 na máquina host)

## 1. Rota `:predict` (Cliente -> Kourier -> Transformer -> Predictor)

```bash
curl -s -X POST http://sklearn-iris-transformer.default.127.0.0.1.sslip.io:8080/v1/models/sklearn-iris:predict \
  -H "Content-Type: application/json" \
  -d '{"flores": [[5.1, 3.5, 1.4, 0.2], [6.8, 2.8, 4.8, 1.4], [6.7, 3.0, 5.2, 2.3]]}'
```

## 2. Rota `:explain` (Cliente -> Kourier -> Transformer -> Explainer -> Predictor)

```bash
curl -s -X POST http://sklearn-iris-transformer.default.127.0.0.1.sslip.io:8080/v1/models/sklearn-iris:explain \
  -H "Content-Type: application/json" \
  -d '{"flores": [[6.8, 2.8, 4.8, 1.4]]}'
```

> Dica caso o DNS `sslip.io` esteja lento ou bloqueado na rede da apresentação: use `http://127.0.0.1:8080/...` com `-H "Host: sklearn-iris-transformer.default.127.0.0.1.sslip.io"`.

## (Opcional) Ver logs do fluxo no Data Plane (Terminal 3)

```bash
docker exec -it kserve-control kubectl logs -l serving.kserve.io/inferenceservice=sklearn-iris -c kserve-container --prefix --tail=20
```

## 3. Ativar Canary Endpoint (80% Default / 20% Canary)

```bash
docker exec -it kserve-control kubectl apply -f manifests/iris-canary.yaml
docker exec -it kserve-control kubectl wait --for=condition=Ready --timeout=240s inferenceservice/sklearn-iris
docker exec -it kserve-control kubectl get isvc sklearn-iris
docker exec -it kserve-control kubectl get revisions
docker exec -it kserve-control kubectl get pods
```

Depois repita as chamadas `:predict` e `:explain` acima — o Knative dividirá o tráfego para o Predictor entre a revisão `00001` (80%) e a revisão `00002` (20%).

---

# Limpeza e apagar o contêiner

```bash
docker exec -it kserve-control kind delete cluster --name demo-kserve
docker compose down
```