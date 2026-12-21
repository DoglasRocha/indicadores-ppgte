#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scraper para Flipbook Heyzine de Projetos de Extensão da UTFPR Curitiba.
URL: https://heyzine.com/flip-book/a3f8893821.html#page/63
"""

import sys
import os
import re
import json
import csv
import argparse
import subprocess
from urllib.parse import urlparse

try:
    import requests
except ImportError:
    requests = None

try:
    import pypdf
except ImportError:
    pypdf = None


AREAS_TEMATICAS = {
    "Educação",
    "Direitos Humanos e Justiça",
    "Saúde",
    "Comunicação",
    "Cultura",
    "Meio Ambiente",
    "Trabalho",
    "Tecnologia e Produção",
}


def obter_url_pdf_heyzine(flipbook_url: str) -> str:
    """Extrai a URL direta do PDF a partir da página do Heyzine."""
    if not requests:
        raise RuntimeError("O pacote 'requests' é necessário para baixar a página web.")

    # Remove qualquer âncora como #page/63
    clean_url = flipbook_url.split("#")[0]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    response = requests.get(clean_url, headers=headers, timeout=30)
    response.raise_for_status()

    html = response.text
    # Procura flipbookcfg no script JS
    cfg_match = re.search(r"var\s+flipbookcfg\s*=\s*({.+?});", html)
    if cfg_match:
        cfg = json.loads(cfg_match.group(1))
        pdf_name = cfg.get("name")
        if pdf_name:
            return f"https://cdnm.heyzine.com/files/uploaded/{pdf_name}"

    # Fallback procurando links .pdf no HTML
    pdf_match = re.search(r'https?://[^\s"\']+\.pdf', html)
    if pdf_match:
        return pdf_match.group(0)

    raise ValueError(
        f"Não foi possível identificar o PDF correspondente em {flipbook_url}"
    )


def baixar_pdf(pdf_url: str, output_path: str) -> str:
    """Baixa o PDF se ainda não existir localmente."""
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        print(f"[i] Usando arquivo PDF local existente: {output_path}")
        return output_path

    print(f"[+] Baixando PDF de: {pdf_url}")
    if requests:
        resp = requests.get(pdf_url, stream=True, timeout=60)
        resp.raise_for_status()
        with open(output_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=65536):
                f.write(chunk)
    else:
        # Fallback via curl
        subprocess.run(["curl", "-s", "-o", output_path, pdf_url], check=True)

    print(
        f"[✓] PDF salvo com sucesso em: {output_path} ({os.path.getsize(output_path):,} bytes)"
    )
    return output_path


def extrair_texto_paginas(pdf_path: str):
    """Extrai o texto de cada página do PDF."""
    # Prioriza pdftotext por lidar melhor com fontes personalizadas do InDesign/Heyzine
    try:
        proc = subprocess.run(
            ["pdftotext", pdf_path, "-"], capture_output=True, text=True, check=True
        )
        pages = proc.stdout.split("\x0c")
        if len(pages) > 1 and pages[-1].strip() == "":
            pages = pages[:-1]
        return pages
    except Exception as e:
        print(f"[!] pdftotext falhou ou não está instalado ({e}). Tentando pypdf...")
        if pypdf:
            reader = pypdf.PdfReader(pdf_path)
            return [p.extract_text() or "" for p in reader.pages]
        raise RuntimeError(
            "Nenhum extrator de PDF disponível (instale pdftotext ou pypdf)."
        )


def parse_projetos(pages) -> list:
    """Processa o texto das páginas e extrai dados dos projetos de extensão."""
    projetos = []

    # Os projetos começam na página 8 e vão até a página 63
    for p_num in range(8, min(64, len(pages) + 1)):
        p_text = pages[p_num - 1]
        lines = [l.strip() for l in p_text.split("\n") if l.strip()]

        # Localiza linha do coordenador
        coord_idx = -1
        for i, line in enumerate(lines):
            if re.search(r"coordenad", line, re.IGNORECASE):
                coord_idx = i
                break

        if coord_idx == -1:
            continue

        # Título do projeto (linhas antes do primeiro Coordenador)
        titulo = " ".join(lines[:coord_idx])

        # Extração do(s) Coordenador(es)
        coord_line = lines[coord_idx]
        coord_match = re.search(
            r"coordenador(?:a|as)?\s*[:;]\s*(.+)", coord_line, re.IGNORECASE
        )
        coord_raw = coord_match.group(1).strip() if coord_match else coord_line
        coord_raw = coord_raw.rstrip(".")

        coord_nomes = [
            re.sub(r"^(?:prof(?:a)?\.?\s*)", "", c.strip(), flags=re.IGNORECASE)
            for c in re.split(r"\s+e\s+|,", coord_raw)
            if c.strip()
        ]

        # Extração do(s) Vice-coordenador(es)
        vice_raw = ""
        vice_nomes = []
        for line in lines:
            v_match = re.search(
                r"vice-?\s*coordenador(?:a|as)?\s*[:;]\s*(.+)", line, re.IGNORECASE
            )
            if v_match:
                v_str = v_match.group(1).strip().rstrip(".")
                v_clean = re.sub(
                    r"^(?:prof(?:a)?\.?\s*)", "", v_str, flags=re.IGNORECASE
                )
                vice_raw = v_str
                vice_nomes = [
                    re.sub(r"^(?:prof(?:a)?\.?\s*)", "", c.strip(), flags=re.IGNORECASE)
                    for c in re.split(r"\s+e\s+|,", v_clean)
                    if c.strip()
                ]
                break

        # Identificação de Área de Atuação
        area = ""
        for line in lines:
            for a in AREAS_TEMATICAS:
                if line.lower() == a.lower():
                    area = a
                    break
            if area:
                break

        projetos.append(
            {
                "pagina": p_num,
                "nome_projeto": titulo,
                "coordenadores": coord_nomes,
                "coordenador_texto": ", ".join(coord_nomes),
                "vice_coordenadores": vice_nomes,
                "vice_coordenador_texto": ", ".join(vice_nomes) if vice_nomes else "",
                "area": area,
            }
        )

    return projetos


def salvar_dados(projetos: list, csv_path: str, json_path: str):
    """Salva os dados extraídos em CSV e JSON."""
    # Salvar JSON
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(projetos, f, ensure_ascii=False, indent=2)
    print(f"[✓] JSON gerado com sucesso: {json_path} ({len(projetos)} projetos)")

    # Salvar CSV
    fieldnames = [
        "pagina",
        "nome_projeto",
        "coordenadores",
        "vice_coordenadores",
        "area",
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for p in projetos:
            writer.writerow(
                {
                    "pagina": p["pagina"],
                    "nome_projeto": p["nome_projeto"],
                    "coordenadores": p["coordenador_texto"],
                    "vice_coordenadores": p["vice_coordenador_texto"],
                    "area": p["area"],
                }
            )
    print(f"[✓] CSV gerado com sucesso: {csv_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Scraper do catálogo de projetos de extensão do Heyzine"
    )
    parser.add_argument(
        "--url",
        default="https://heyzine.com/flip-book/a3f8893821.html#page/63",
        help="URL do flipbook",
    )
    parser.add_argument(
        "--pdf",
        default="flipbook_document.pdf",
        help="Caminho local para salvar/ler o PDF",
    )
    parser.add_argument(
        "--csv", default="projetos_extensao.csv", help="Arquivo CSV de saída"
    )
    parser.add_argument(
        "--json", default="projetos_extensao.json", help="Arquivo JSON de saída"
    )
    args = parser.parse_args()

    # Se o PDF não existir, obtemos a URL e baixamos
    if not os.path.exists(args.pdf):
        pdf_url = obter_url_pdf_heyzine(args.url)
        baixar_pdf(pdf_url, args.pdf)
    else:
        print(f"[i] Utilizando PDF existente: {args.pdf}")

    pages = extrair_texto_paginas(args.pdf)
    print(f"[+] Total de páginas lidas do PDF: {len(pages)}")

    projetos = parse_projetos(pages)
    print(f"[+] Extraídos {len(projetos)} projetos de extensão.")

    salvar_dados(projetos, args.csv, args.json)


if __name__ == "__main__":
    main()
