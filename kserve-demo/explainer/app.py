from typing import Dict

import httpx
import kserve
from kserve.model import PredictorConfig


class IrisExplainer(kserve.Model):
    def __init__(
        self,
        name: str,
        predictor_host: str,
        predictor_protocol: str = "v1",
        predictor_use_ssl: bool = False,
        predictor_request_timeout_seconds: int = 600,
    ):
        super().__init__(
            name,
            PredictorConfig(
                predictor_host=predictor_host,
                predictor_protocol=predictor_protocol,
                predictor_use_ssl=predictor_use_ssl,
                predictor_request_timeout_seconds=predictor_request_timeout_seconds,
            ),
        )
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
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json={"instances": variacoes})
            resp.raise_for_status()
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
    model = IrisExplainer(
        args.model_name,
        predictor_host=args.predictor_host,
        predictor_protocol=args.predictor_protocol,
        predictor_use_ssl=args.predictor_use_ssl,
        predictor_request_timeout_seconds=args.predictor_request_timeout_seconds,
    )
    kserve.ModelServer().start([model])