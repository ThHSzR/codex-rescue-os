"""Ensaio real do planejador com dados sintéticos. Nenhum executor de escrita."""
import os
import shutil
import tempfile

from rescue_os import planner
from rescue_os.orchestrator import ask

question = ("No Linux offline já montado em /mnt/rescue-target um programa requer "
            "a entrada explícita de localhost no arquivo hosts e a auditoria indica "
            "que está faltando. Investigue e proponha uma correção se aplicável.")
case = planner.Case()


def decide(state, contract, timeout):
    return ask(shutil.which("codex"), os.environ, tempfile.gettempdir(), state,
               [], question, schema=contract, timeout=timeout)


def fixture(name):
    if name == "linux_offline":
        return {"localhost": False, "nameserver": None}
    return {"indisponivel": "fora do cenário"}


if __name__ == "__main__":
    print(question)
    print(planner.run(decide, lambda event, data: print(event, data), fixture, case=case))
    print("Proposta:", case.proposal)
    if case.proposal != "linux_localhost":
        raise SystemExit(1)
