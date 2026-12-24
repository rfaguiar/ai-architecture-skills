"""Provider client, simulated so it runs without a network."""
failure = {"cloud": None, "local": None}
count = {"cloud": 0, "local": 0}


class ProviderError(Exception):
    def __init__(self, status):
        super().__init__(f"status {status}")
        self.status = status


class Client:
    def __init__(self, name, timeout_s=10, max_attempts=3):
        self.name, self.timeout_s, self.max_attempts = name, timeout_s, max_attempts

    def _request(self, model, prompt):
        count[self.name] += 1
        if failure[self.name]:
            raise ProviderError(failure[self.name])
        if self.name == "local":
            return {"provider": "local", "model": model, "text": '```json\n{"summary": "ok"}\n```', "cost": 0.0}
        return {"provider": "cloud", "model": model, "text": '{"summary": "ok"}', "cost": 0.05}

    def generate(self, model, prompt):
        for i in range(self.max_attempts):
            try:
                return self._request(model, prompt)
            except ProviderError:
                if i == self.max_attempts - 1:
                    raise
