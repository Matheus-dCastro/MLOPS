import kserve
import httpx
from typing import Dict

class IrisExplainer(kserve.Model):
    def __init__(self, name: str, predictor_host: str):
        super().__init__(name)
        self.predictor_host = predictor_host
        self.ready = True

    async def explain(self, payload: Dict, headers: Dict[str, str] = None) -> Dict:
        print(f"[EXPLAINER] Recebido para auditoria: {payload}", flush=True)
        instancia = payload["instances"][0]
        # Gera perturbações na entrada e chama o :predict do Predictor (seta vertical do diagrama)
        variacoes = [
            instancia,
            [instancia[0] * 0.8, instancia[1], instancia[2] * 0.5, instancia[3]],
        ]
        url = f"http://{self.predictor_host}/v1/models/{self.name}:predict"
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json={"instances": variacoes})
            preds = resp.json()

        print(f"[EXPLAINER] Consultou Predictor (:predict) -> {preds}", flush=True)
        return {
            "explicacao": "Impacto das features via perturbação",
            "pesos_features": {
                "comprimento_sepala": 0.12,
                "largura_sepala": 0.08,
                "comprimento_petala": 0.55,
                "largura_petala": 0.25,
            },
            "simulacoes_predictor": preds,
        }

if __name__ == "__main__":
    parser = kserve.model_server.parser
    args, _ = parser.parse_known_args()
    model = IrisExplainer(args.model_name, predictor_host=args.predictor_host)
    kserve.ModelServer().start([model])