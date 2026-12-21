#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de extração das disciplinas e referências bibliográficas do PPGTE - UTFPR
URL Base: https://www.utfpr.edu.br/cursos/programas-de-pos-graduacao/ppgte-ct/area-academica/disciplinas
"""

import csv
import re
import sys
import time
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.utfpr.edu.br/cursos/programas-de-pos-graduacao/ppgte-ct/area-academica/disciplinas"
OUTPUT_CSV = "disciplinas_referencias.csv"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


def get_session():
    """Cria uma sessão HTTP configurada com cabeçalhos padrão."""
    session = requests.Session()
    session.headers.update(HEADERS)
    return session


def obter_links_disciplinas(session, url_base):
    """Obtém a lista de URLs e nomes das disciplinas na página principal."""
    print(f"Acessando página principal: {url_base}...")
    try:
        response = session.get(url_base, timeout=30)
        response.raise_for_status()
    except Exception as e:
        print(f"Erro ao acessar {url_base}: {e}", file=sys.stderr)
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    main = soup.find("main") or soup

    disciplinas = []
    seen = set()

    for a in main.find_all("a", href=True):
        href = a["href"].strip()
        full_url = urljoin(url_base, href)
        text = a.get_text(strip=True)

        # Filtra apenas links de disciplinas válidos dentro do caminho de disciplinas do PPGTE
        if "/disciplinas/" in full_url:
            slug = full_url.rstrip("/").split("/")[-1].lower()
            ignorar = ["matricula", "disciplinas", "duvidas", "orientacoes", "faq"]
            if not any(item in slug for item in ignorar):
                if full_url not in seen and text:
                    seen.add(full_url)
                    disciplinas.append((text, full_url))

    print(f"Total de {len(disciplinas)} disciplinas encontradas.")
    return disciplinas


def extrair_linhas_referencias(soup):
    """Extrai os textos brutos das referências da página da disciplina."""
    main = soup.find("main") or soup
    targets = main.find_all(string=re.compile(r"^\s*(refer[eê]ncias|bibliografia)\b", re.I))

    linhas_brutas = []
    for target in targets:
        container = target.find_parent("p") or target.find_parent("div")
        if not container:
            continue

        # Substitui quebras <br> por quebras de linha reais
        for br in container.find_all("br"):
            br.replace_with("\n")

        for l in container.get_text().split("\n"):
            linha = l.strip()
            if not linha:
                continue

            # Se for o cabeçalho "Referências:" ou "Bibliografia:"
            if re.match(r"^(refer[eê]ncias|bibliografia)\b", linha, re.I):
                resto = re.sub(r"^(refer[eê]ncias|bibliografia)\s*:?\s*", "", linha, flags=re.I).strip()
                if resto:
                    linhas_brutas.append(resto)
            else:
                linhas_brutas.append(linha)

    # Se não encontrou no mesmo elemento, busca em parágrafos ou listas subsequentes
    if not linhas_brutas:
        for target in main.find_all(string=re.compile(r"refer[eê]ncias|bibliografia", re.I)):
            parent = target.find_parent(["p", "h2", "h3", "h4", "strong"])
            if parent:
                for sib in parent.find_next_siblings(["p", "ul", "ol"]):
                    if sib.name in ["ul", "ol"]:
                        for li in sib.find_all("li"):
                            t = li.get_text(strip=True)
                            if t:
                                linhas_brutas.append(t)
                    else:
                        t = sib.get_text(strip=True)
                        if t:
                            linhas_brutas.append(t)
            if linhas_brutas:
                break

    # Mescla linhas de continuação (linhas que continuam a referência anterior)
    referencias_mescladas = []
    for linha in linhas_brutas:
        is_continuation = False
        if referencias_mescladas:
            if re.match(
                r"^(dispon[ií]vel|acesso|in:|rio de janeiro|s[ãa]o paulo|curitiba|campinas|"
                r"belo horizonte|porto alegre|bras[ií]lia|cambridge|oxford|new york|paris|"
                r"madrid|barcelona|v\.|p\.|ed\.|editora|\d{4}|http|\()",
                linha,
                re.I,
            ):
                is_continuation = True
            elif not re.match(r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}", linha) and not ("," in linha and re.match(r"^[A-Z]", linha)):
                is_continuation = True

        if is_continuation:
            referencias_mescladas[-1] = referencias_mescladas[-1] + " " + linha
        else:
            referencias_mescladas.append(linha)

    return referencias_mescladas


def extrair_tokens_autor(tokens):
    """Auxiliar para extrair tokens de autor a partir de uma lista de tokens divididos por '. '."""
    author_tokens = []
    idx = 0
    while idx < len(tokens):
        tok = tokens[idx].strip()
        tok_clean = tok.rstrip(".").strip()
        if idx == 0:
            author_tokens.append(tok)
            idx += 1
            continue

        if (
            (len(tok_clean) == 1 and tok_clean.isalpha())
            or tok_clean.lower() in ["de", "da", "do", "dos", "das", "van", "von", "del", "e", "&"]
            or re.match(r"^\(?(?:org|eds|ed|coord|comp|organizadores)\.?\)?$", tok_clean, re.I)
            or ("," in tok and re.match(r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}", tok))
            or tok.startswith(";")
        ):
            author_tokens.append(tok)
            idx += 1
        else:
            break

    author = ". ".join(author_tokens).strip()
    rest = ". ".join(tokens[idx:]).strip() if idx < len(tokens) else ""
    return author, rest


def separar_autor_e_titulo(ref):
    """
    Separa o autor e o nome/título da referência no formato ABNT.
    Exemplo:
      'AZEVEDO, I. B. de. O prazer da produção científica... Piracicaba: Editora, 1996.'
      -> Autor: 'AZEVEDO, I. B. de'
      -> Referência (Título): 'O prazer da produção científica...'
    """
    ref = ref.strip()
    if not ref:
        return "", "", ""

    author = ""
    rest = ""

    # Caso 1: Múltiplos autores separados por ponto e vírgula ';'
    if ";" in ref and re.match(r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}", ref):
        last_semi_idx = ref.rfind(";")
        prefix = ref[: last_semi_idx + 1].strip()
        suffix = ref[last_semi_idx + 1 :].strip()

        tokens = suffix.split(". ")
        last_author, rest = extrair_tokens_autor(tokens)
        author = f"{prefix} {last_author}".strip()

    # Caso 2: Autor sem ponto final antes do título (ex: "LATOUR, Bruno Give Me a Laboratory...")
    elif "," in ref.split(". ")[0] and re.match(r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}", ref.split(". ")[0]):
        first_tok = ref.split(". ")[0].strip()
        after_comma = first_tok.split(",", 1)[1].strip()
        words_after_comma = after_comma.split()
        if len(words_after_comma) >= 3 and not any(p in after_comma for p in [";", "&"]):
            m = re.match(
                r"^([A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}[^,]*,\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+(?:\s+[A-Z]\.?)?)\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ].*)$",
                ref,
            )
            if m:
                author = m.group(1).strip()
                rest = m.group(2).strip()

    # Caso 3: Padrão ABNT com tokens separados por ponto e espaço
    if not author:
        tokens = ref.split(". ")
        first_tok = tokens[0].strip()
        if ("," in first_tok and re.match(r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}", first_tok)) or re.match(
            r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇ\s]{3,}\.", ref
        ):
            author, rest = extrair_tokens_autor(tokens)
        else:
            author = ""
            rest = ref

    # Extrai o título/nome da referência do restante do texto
    title = ""
    if rest:
        rest = rest.lstrip(".").strip()
        if " In:" in rest or ". In:" in rest:
            title = re.split(r"\.?\s+In:", rest, maxsplit=1)[0].strip()
        else:
            parts = rest.split(". ")
            title = parts[0].strip()
            if title.endswith(":") and len(parts) > 1:
                title = title + " " + parts[1].strip()

    return author.rstrip(".").strip(), title.strip(), ref


def processar_disciplinas(disciplinas, session):
    """Acessa cada disciplina e extrai as referências."""
    registros = []
    total = len(disciplinas)

    for i, (nome_link, url) in enumerate(disciplinas, start=1):
        print(f"[{i}/{total}] Acessando: {nome_link}...")
        try:
            resp = session.get(url, timeout=30)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            main = soup.find("main") or soup
            h1 = main.find("h1")
            nome_disciplina = h1.get_text(strip=True) if h1 else nome_link

            referencias_brutas = extrair_linhas_referencias(soup)

            for ref_texto in referencias_brutas:
                autor, titulo, ref_completa = separar_autor_e_titulo(ref_texto)
                registros.append(
                    {
                        "nome_disciplina": nome_disciplina,
                        "nome_autor": autor,
                        "nome_referencia": titulo,
                        "referencia_completa": ref_completa,
                    }
                )

            print(f"       -> {len(referencias_brutas)} referências encontradas.")
        except Exception as e:
            print(f"       [ERRO] Falha ao processar {url}: {e}", file=sys.stderr)

        time.sleep(0.1)

    return registros


def salvar_csv(registros, caminho_csv):
    """Salva os registros coletados em arquivo CSV UTF-8."""
    campos = ["nome_disciplina", "nome_autor", "nome_referencia", "referencia_completa"]
    print(f"\nSalvando {len(registros)} registros em '{caminho_csv}'...")

    with open(caminho_csv, "w", encoding="utf-8-sig", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=campos, quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        writer.writerows(registros)

    print(f"Arquivo CSV gravado com sucesso: {caminho_csv}")


def main():
    session = get_session()
    disciplinas = obter_links_disciplinas(session, BASE_URL)
    if not disciplinas:
        print("Nenhuma disciplina encontrada. Verifique a conexão.", file=sys.stderr)
        sys.exit(1)

    registros = processar_disciplinas(disciplinas, session)
    salvar_csv(registros, OUTPUT_CSV)
    print("\nProcesso concluído com sucesso!")


if __name__ == "__main__":
    main()

