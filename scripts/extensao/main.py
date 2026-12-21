#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script Principal: Executa o Pipeline Completo de Raspagem e Comparação Fuzzy
1. Raspa os projetos de extensão do Heyzine flipbook (CSV/JSON).
2. Carrega a lista de docentes do PPGTE.
3. Executa o fuzzy string matching e gera os relatórios finais.
"""

import sys
import os
import subprocess


def main():
    print("=" * 70)
    print(" [1/2] EXECUTANDO O SCRAPER DE PROJETOS DE EXTENSÃO (HEYZINE)")
    print("=" * 70)
    
    python_bin = sys.executable
    cmd_scraper = [
        python_bin, "scraper.py",
        "--url", "https://heyzine.com/flip-book/a3f8893821.html#page/63",
        "--csv", "projetos_extensao.csv",
        "--json", "projetos_extensao.json"
    ]
    res1 = subprocess.run(cmd_scraper)
    if res1.returncode != 0:
        print("[!] Erro ao executar scraper.")
        sys.exit(res1.returncode)

    print("\n" + "=" * 70)
    print(" [2/2] EXECUTANDO O COMPARADOR FUZZY COM DOCENTES PPGTE")
    print("=" * 70)
    
    cmd_comparator = [
        python_bin, "comparador_docentes.py",
        "--docentes", "Docentes PPGTE - Página1 (1).csv",
        "--projetos", "projetos_extensao.csv",
        "--out-csv", "docentes_projetos_extensao.csv",
        "--out-json", "docentes_projetos_extensao.json"
    ]
    res2 = subprocess.run(cmd_comparator)
    if res2.returncode != 0:
        print("[!] Erro ao executar comparador fuzzy.")
        sys.exit(res2.returncode)

    print("\n[✓] Pipeline concluído com sucesso!")
    print("Arquivos gerados:")
    print("  - projetos_extensao.csv / .json")
    print("  - docentes_projetos_extensao.csv / .json")


if __name__ == '__main__':
    main()

