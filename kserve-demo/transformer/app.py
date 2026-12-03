import kserve
from typing import Dict

class IrisTransformer(kserve.Model):
    def __init__(self, name: str, predictor_host: str, explainer_host: str):
        super().__init__(name)
        self.predictor_host = predictor_host
        self.explainer_host = explainer_host
        self.ready = True

    def preprocess(self, payload: Dict, headers: Dict[str, str] = None) -> Dict:
        print(f"[TRANSFORMER - Preprocess] Dado bruto recebido: {payload}", flush=True)
        # Converte formato amigável {"flores": [...]} para o formato tensor {"instances": [...]}
        if "flores" in payload:
            return {"instances": payload["flores"]}
        return payload

    def postprocess(self, result: Dict, headers: Dict[str, str] = None) -> Dict:
        print(f"[TRANSFORMER - Postprocess] Resposta do motor: {result}", flush=True)
        nomes = ["Setosa", "Versicolor", "Virginica"]
        if "predictions" in result:
            result["especies"] = [nomes[i] for i in result["predictions"]]
        return result

if __name__ == "__main__":
    parser = kserve.model_server.parser
    args, _ = parser.parse_known_args()
    model = IrisTransformer(
        args.model_name,
        predictor_host=args.predictor_host,
        explainer_host=args.explainer_host,
    )
    kserve.ModelServer().start([model])