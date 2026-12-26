"""Cenário sintético com decisões reais do Codex, sem acesso à máquina alvo."""
import os
import shutil
import tempfile
from rescue_os import planner
from rescue_os.orchestrator import ask

question = ("Laboratório sintético. Tenho link mas não acesso a internet. Investigue "
            "acesso IPv4 e separe falha de link, configuração de rota ou DNS. "
            "Verifique pelo menos duas evidências distintas antes da conclusão.")
fixtures = {"links": {"interfaces": 1, "portadora": 1, "ipv4": 1},
            "rotas": {"ipv4": False, "ipv6": False},
            "resolver": {"nameserver": True, "localhost": True}}


def decide(state, schema, timeout):
    return ask(shutil.which("codex"), os.environ, tempfile.gettempdir(), state,
               [], question, schema=schema, timeout=timeout)


if __name__ == "__main__":
    print(question)
    print(planner.run(decide, lambda event, data: print(event, data),
                      lambda name: fixtures.get(name, {"indisponivel": "fora da simulação"})))
