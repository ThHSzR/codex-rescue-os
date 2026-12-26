"""Seleção local de sondas por sintoma e evidência."""
import json
import os
import re
import subprocess
import unicodedata
from pathlib import Path


def probe(argv):
    try:
        return subprocess.run(argv, text=True, capture_output=True, timeout=6, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None


def investigate(text, info):
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    result = {}
    if re.search("rede|internet|dns|wifi|wi-fi|conex|conect|localhost|naveg|ip |offline", text):
        result["rede"] = {"links": info["links_ativos"], "rota_ipv4": info["rota_padrao_ipv4"]}
        for file, pattern in [("hosts", r"(?m)^\s*127\.0\.0\.1\s+localhost\b"),
                              ("resolv.conf", r"(?m)^\s*nameserver\s+\S+")]:
            try:
                content = (Path("/etc") / file).read_text()
                result["rede"][file] = bool(re.search(pattern, content))
            except (OSError, UnicodeError):
                result["rede"][file] = None
        if info["links_ativos"] and info["rota_padrao_ipv4"]:
            result["rede"]["resolve_chatgpt"] = bool(probe(["getent", "ahostsv4", "chatgpt.com"]))
        else:
            result["rede"]["dns_externo"] = "não testado sem link e rota confirmados"
    if re.search("boot|grub|uefi|inicia|liga|tela preta|arranque", text):
        result["boot"] = {"firmware_live": "UEFI" if Path("/sys/firmware/efi").exists() else "BIOS"}
        raw = probe(["lsblk", "-J", "-o", "PARTTYPE"])
        if raw:
            result["boot"]["particoes_efi_detectadas"] = raw.lower().count("c12a7328") + raw.lower().count('"0xef"')
        result["boot"]["limite"] = "partição EFI não comprova bootloader funcional"
    if "boot" in result or re.search("disco|ssd|hd|nvme|armazen|espaco|lento|trav|partic|arquivo", text):
        result["armazenamento"] = {"discos": info["discos"], "livre_live_MiB": info["livre_raiz_MiB"]}
        raw = probe(["journalctl", "-k", "-b", "-p", "err", "-n", "100", "--no-pager", "-q"])
        result["armazenamento"]["erros_io_no_log_visivel"] = None if raw is None else len(
            re.findall(r"I/O error|blk_update_request|Buffer I/O", raw, re.I))
    if re.search("lento|trav|memoria|ram|cpu|temperatura|aquec", text):
        available = re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())
        result["recursos"] = {"ram_disponivel_MiB": int(available[1]) // 1024 if available else None,
                              "carga_1min": os.getloadavg()[0], "cpus": os.cpu_count()}
    return result or {"geral": "Descreva sintomas de rede, boot, armazenamento ou lentidão."}
