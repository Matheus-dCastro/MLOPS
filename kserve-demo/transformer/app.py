import argparse
from typing import Dict

import kserve
from kserve.model import PredictorConfig


class IrisTransformer(kserve.Model):
    def __init__(
        self,
        name: str,
        predictor_host: str,
        explainer_host: str = None,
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
        self.explainer_host = explainer_host
        self.ready = True

    def preprocess(self, payload: Dict, headers: Dict[str, str] = None) -> Dict:
        print(f"[TRANSFORMER - Preprocess] Dado bruto recebido: {payload}", flush=True)
        # Converte formato amigável {"flores": [...]} para o formato tensor {"instances": [...]}
        if "flores" in payload:
            return {"instances": payload["flores"]}
        return payload

    async def explain(self, payload: Dict, headers: Dict[str, str] = None) -> Dict:
        print(
            f"[TRANSFORMER - Explain] Encaminhando para Explainer ({self.explainer_host}): {payload}",
            flush=True,
        )
        return await super().explain(payload, headers=headers)

    def postprocess(self, result: Dict, headers: Dict[str, str] = None) -> Dict:
        print(f"[TRANSFORMER - Postprocess] Resposta do motor: {result}", flush=True)
        nomes = ["Setosa", "Versicolor", "Virginica"]
        if "predictions" in result:
            result["especies"] = [nomes[i] for i in result["predictions"]]
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(parents=[kserve.model_server.parser])
    parser.add_argument(
        "--explainer_host",
        default=None,
        type=str,
        help="The host name used for calling to the explainer from transformer.",
    )
    args, _ = parser.parse_known_args()
    model = IrisTransformer(
        args.model_name,
        predictor_host=args.predictor_host,
        explainer_host=args.explainer_host,
        predictor_protocol=args.predictor_protocol,
        predictor_use_ssl=args.predictor_use_ssl,
        predictor_request_timeout_seconds=args.predictor_request_timeout_seconds,
    )
    kserve.ModelServer().start([model])