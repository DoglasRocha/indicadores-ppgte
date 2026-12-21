#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de extração de defesas e bancas do PPGTE - UTFPR com filtro de Interseccionalidade
Inspirado na metodologia de pesquisa documental do repositório institucional (RIUT).

Portal de Defesas:
https://sistemas2.utfpr.edu.br/dpls/sistema/acad00/mpDefesasPGPortal.inicio?campus=CT&programa=PPGTE

Fluxo de Execução:
1. Abre o navegador na página inicial do portal de defesas.
2. Aguarda o usuário resolver o reCAPTCHA e pressionar [ENTER].
3. Obtém a listagem completa das defesas cadastradas no portal.
4. Consulta os detalhes de cada defesa via sessão autenticada.
5. Aplica filtros semânticos baseados nos termos de interseccionalidade
   (palavras-chave, título e resumo).
6. Salva as defesas e bancas selecionadas em CSV (utf-8-sig) e JSON.
"""

import argparse
import csv
import json
import os
import re
import sys
import time
import unicodedata
from urllib.parse import quote_plus, urljoin
from bs4 import BeautifulSoup

URL_PORTAL = (
    "https://sistemas2.utfpr.edu.br/dpls/sistema/acad00/"
    "mpDefesasPGPortal.inicio?campus=CT&programa=PPGTE"
)

# Termos padrão de pertinência à interseccionalidade (semelhante ao scraper de pesquisa_documental)
DEFAULT_TERMS = {
    "Interseccionalidade": [r"\binterseccion"],      # interseccional, interseccionalidade, interseccionais
    "Equidade": [r"\bequidade"],                     # equidade
    "Gênero": [r"\bgenero"],                         # gênero, gêneros
    "Feminismo": [r"\bfeminism", r"\bfeminist"],     # feminismo, feminista, feministas
    "Raça/Racial": [r"\braca", r"\bracia"],          # raça, raças, racial, raciais
    "Racismo": [r"\bracis", r"\bantirracis"],        # racismo, racista, antirracismo, antirracista
    "Negritude": [r"\bnegritud", r"\bnegr[oa]s?\b"], # negro, negra, negros, negras, negritude
    "Mulher": [r"\bmulher"],                         # mulher, mulheres
}

OUTPUT_DEFESAS_CSV = "teses_interseccionais_defesas.csv"
OUTPUT_PARTICIPANTES_CSV = "teses_interseccionais_bancas_detalhado.csv"
OUTPUT_DEFESAS_JSON = "teses_interseccionais_defesas.json"
CACHE_COMPLETO_CSV = "defesas_com_banca.csv"


def normalize_text(text):
    """Remove acentuação, converte para minúsculas e remove espaços extras."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFKD", text)
    without_accents = "".join(c for c in normalized if not unicodedata.combining(c))
    return without_accents.lower().strip()


def normalizar_espacos(texto):
    """Remove quebras de linha e espaços múltiplos."""
    if not texto:
        return ""
    return re.sub(r"\s+", " ", texto).strip()


def compilar_termos(custom_keywords=None):
    """
    Compila os padrões regex para matching rápido com fronteira de palavra (\b).
    """
    compilados = []
    if custom_keywords:
        for kw in custom_keywords:
            norm = normalize_text(kw)
            if norm:
                compilados.append((kw, [re.compile(r"\b" + re.escape(norm))]))
    else:
        for label, patterns in DEFAULT_TERMS.items():
            compilados.append((label, [re.compile(p) for p in patterns]))
    return compilados


def avaliar_interseccionalidade(item, compiled_terms, scope="all"):
    """
    Avalia se a defesa contempla temas de interseccionalidade.
    scope:
      - 'all': palavras-chave, título e resumo
      - 'keywords': apenas palavras-chave
      - 'keywords+title': palavras-chave e título
    Retorna: (is_match, termos_encontrados_str, onde_encontrado_str)
    """
    matched_terms = set()
    onde = []

    # 1. Palavras-chave
    kw_raw = item.get("palavras_chave", "") or ""
    kw_norm = normalize_text(kw_raw)
    kw_hits = [lbl for lbl, pats in compiled_terms if any(p.search(kw_norm) for p in pats)]
    if kw_hits:
        matched_terms.update(kw_hits)
        onde.append("palavras_chave")

    # 2. Título (se aplicável ao escopo)
    if scope in ("all", "keywords+title"):
        titulo_raw = item.get("titulo", "") or ""
        titulo_norm = normalize_text(titulo_raw)
        titulo_hits = [lbl for lbl, pats in compiled_terms if any(p.search(titulo_norm) for p in pats)]
        if titulo_hits:
            matched_terms.update(titulo_hits)
            onde.append("titulo")

    # 3. Resumo (se aplicável ao escopo)
    if scope == "all":
        resumo_raw = item.get("resumo", "") or ""
        resumo_norm = normalize_text(resumo_raw)
        resumo_hits = [lbl for lbl, pats in compiled_terms if any(p.search(resumo_norm) for p in pats)]
        if resumo_hits:
            matched_terms.update(resumo_hits)
            onde.append("resumo")

    is_match = len(matched_terms) > 0
    return is_match, "; ".join(sorted(matched_terms)), ", ".join(onde)


def parse_participante(linha_texto):
    """
    Interpreta uma linha de participante da banca e separa em nome/titulação,
    papel (Presidente/Membro) e instituição.
    """
    linha_limpa = normalizar_espacos(linha_texto)
    partes = [p.strip() for p in linha_limpa.split(" - ") if p.strip()]

    if len(partes) >= 3:
        nome = partes[0]
        papel = partes[1]
        instituicao = " - ".join(partes[2:])
    elif len(partes) == 2:
        nome = partes[0]
        papel = "Membro"
        instituicao = partes[1]
    elif len(partes) == 1:
        nome = partes[0]
        papel = "Membro"
        instituicao = ""
    else:
        nome = linha_limpa
        papel = "Membro"
        instituicao = ""

    return {
        "texto_original": linha_limpa,
        "nome": nome,
        "papel": papel,
        "instituicao": instituicao,
    }


def extrair_detalhes_defesa(html_defesa):
    """Extrai campos detalhados do HTML de uma defesa (defesa.html)."""
    if not html_defesa:
        return {}

    soup = BeautifulSoup(html_defesa, "html.parser")

    # Nível e Aluno a partir dos cabeçalhos <h2>
    nivel = ""
    aluno = ""
    h2s = soup.find_all("h2")
    if len(h2s) > 1:
        texto_h2 = normalizar_espacos(h2s[1].get_text())
        if " - " in texto_h2:
            p_nivel, p_aluno = texto_h2.split(" - ", 1)
            nivel = p_nivel.strip()
            aluno = p_aluno.strip()
        else:
            aluno = texto_h2

    # Título
    titulo = ""
    center = soup.find("center")
    if center:
        first_tr = center.find("tr")
        if first_tr:
            strong = first_tr.find("strong")
            if strong:
                titulo = normalizar_espacos(strong.get_text())

    # Helper para extrair campo por label
    def get_campo(label):
        for td in soup.find_all("td"):
            strong = td.find("strong")
            if strong and label.lower() in strong.get_text().strip().lower():
                texto_inline = td.get_text().replace(strong.get_text(), "")
                texto_inline = normalizar_espacos(texto_inline)
                if texto_inline:
                    return texto_inline
                next_tr = td.find_parent("tr").find_next_sibling("tr")
                if next_tr:
                    last_td = next_tr.find_all("td")[-1]
                    return normalizar_espacos(last_td.get_text())
        return ""

    quando = get_campo("Quando")
    onde = get_campo("Onde")
    contato = get_campo("Pessoa de contato")
    resumo = get_campo("Resumo")
    abstract = get_campo("Abstract")
    palavras_chave = get_campo("Palavras-chaves")
    keywords = get_campo("Keywords")
    obs = get_campo("Obs")

    # Link iCal
    link_ical = ""
    a_ical = soup.find("a", href=re.compile(r"pcICalendar", re.IGNORECASE))
    if a_ical and a_ical.get("href"):
        link_ical = a_ical["href"].strip()

    # Participantes da Banca
    participantes = []
    for td in soup.find_all("td"):
        strong = td.find("strong")
        if strong and "participante" in strong.get_text().strip().lower():
            next_tr = td.find_parent("tr").find_next_sibling("tr")
            if next_tr:
                td_participantes = next_tr.find_all("td")[-1]
                for linha in td_participantes.stripped_strings:
                    linha_limpa = normalizar_espacos(linha)
                    if linha_limpa and not linha_limpa.startswith("<"):
                        participantes.append(parse_participante(linha_limpa))
            break

    return {
        "nivel": nivel,
        "aluno": aluno,
        "titulo": titulo,
        "quando": quando,
        "onde": onde,
        "contato": contato,
        "resumo": resumo,
        "abstract": abstract,
        "palavras_chave": palavras_chave,
        "keywords": keywords,
        "obs": obs,
        "link_ical": link_ical,
        "participantes": participantes,
    }


def extrair_lista_defesas(html_lista):
    """Extrai todas as defesas listadas na página pós-captcha."""
    soup = BeautifulSoup(html_lista, "html.parser")
    defesas = []

    for td in soup.find_all("td", onclick=True):
        onclick = td["onclick"]
        match = re.search(
            r"fsDefesaAluno\s*\(\s*(\d+)\s*,\s*['\"]([^'\"]+)['\"]\s*\)",
            onclick,
        )
        if match:
            tipo, aluno_id = match.groups()
            aluno_nivel = normalizar_espacos(td.get_text())

            tr = td.find_parent("tr")
            prev_tr = tr.find_previous_sibling("tr") if tr else None
            data_local = normalizar_espacos(prev_tr.get_text()) if prev_tr else ""

            next_tr = tr.find_next_sibling("tr") if tr else None
            titulo = normalizar_espacos(next_tr.get_text()) if next_tr else ""

            defesas.append(
                {
                    "tipo": tipo,
                    "id": aluno_id,
                    "aluno_nivel": aluno_nivel,
                    "data_local": data_local,
                    "titulo": titulo,
                }
            )

    return defesas


def decodificar_resposta(resp):
    """
    Decodifica o corpo da resposta HTTP tentando Latin-1 / ISO-8859-1 e UTF-8.
    O portal acadêmico da UTFPR opera com codificação Latin-1/ISO-8859-1.
    """
    try:
        raw = resp.body()
    except Exception:
        return ""
    for enc in ["latin1", "iso-8859-1", "cp1252", "utf-8"]:
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("latin1", errors="replace")


def salvar_resultados_filtrados(defesas_interseccionais, output_csv, output_part_csv, output_json):
    """Salva os trabalhos interseccionais filtrados em CSV (utf-8-sig) e JSON."""
    if not defesas_interseccionais:
        print("[!] Nenhuma defesa correspondente aos termos de busca para salvar.")
        return

    # 1. CSV Principal das Defesas Filtradas
    campos_defesas = [
        "id_defesa",
        "tipo",
        "nivel",
        "aluno",
        "titulo",
        "quando",
        "onde",
        "contato",
        "termos_encontrados",
        "onde_encontrado",
        "qtd_participantes_banca",
        "participantes_banca",
        "palavras_chave",
        "resumo",
        "obs",
        "link_ical",
    ]

    with open(output_csv, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=campos_defesas)
        writer.writeheader()
        for item in defesas_interseccionais:
            participantes_str = " | ".join(
                [p["texto_original"] for p in item.get("participantes", [])]
            )
            writer.writerow(
                {
                    "id_defesa": item.get("id"),
                    "tipo": item.get("tipo"),
                    "nivel": item.get("nivel"),
                    "aluno": item.get("aluno"),
                    "titulo": item.get("titulo"),
                    "quando": item.get("quando"),
                    "onde": item.get("onde"),
                    "contato": item.get("contato"),
                    "termos_encontrados": item.get("termos_encontrados", ""),
                    "onde_encontrado": item.get("onde_encontrado", ""),
                    "qtd_participantes_banca": len(item.get("participantes", [])),
                    "participantes_banca": participantes_str,
                    "palavras_chave": item.get("palavras_chave"),
                    "resumo": item.get("resumo"),
                    "obs": item.get("obs"),
                    "link_ical": item.get("link_ical"),
                }
            )

    # 2. CSV Detalhado das Bancas
    campos_participantes = [
        "id_defesa",
        "tipo",
        "nivel",
        "aluno",
        "titulo",
        "termos_encontrados",
        "ordem_membro",
        "nome_membro",
        "papel_membro",
        "instituicao_membro",
        "texto_original",
    ]

    with open(output_part_csv, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=campos_participantes)
        writer.writeheader()
        for item in defesas_interseccionais:
            for idx, p in enumerate(item.get("participantes", []), start=1):
                writer.writerow(
                    {
                        "id_defesa": item.get("id"),
                        "tipo": item.get("tipo"),
                        "nivel": item.get("nivel"),
                        "aluno": item.get("aluno"),
                        "titulo": item.get("titulo"),
                        "termos_encontrados": item.get("termos_encontrados", ""),
                        "ordem_membro": idx,
                        "nome_membro": p.get("nome"),
                        "papel_membro": p.get("papel"),
                        "instituicao_membro": p.get("instituicao"),
                        "texto_original": p.get("texto_original"),
                    }
                )

    # 3. JSON Completo
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(defesas_interseccionais, f, ensure_ascii=False, indent=2)

    print(f"\n[✓] {len(defesas_interseccionais)} defesas interseccionais salvas com sucesso:")
    print(f"    1. {output_csv}")
    print(f"    2. {output_part_csv}")
    print(f"    3. {output_json}")


def processar_a_partir_de_csv(caminho_csv, compiled_terms, scope="all", output_csv=OUTPUT_DEFESAS_CSV, output_part_csv=OUTPUT_PARTICIPANTES_CSV, output_json=OUTPUT_DEFESAS_JSON):
    """Filtra instantaneamente os trabalhos a partir de um CSV de defesas existente."""
    print("=" * 70)
    print(f"FILTRANDO TRABALHOS INTERSECCIONAIS A PARTIR DE: {caminho_csv}")
    print(f"Escopo de busca: {scope}")
    print("=" * 70)

    if not os.path.exists(caminho_csv):
        print(f"[!] Arquivo não encontrado: {caminho_csv}")
        return

    itens_filtrados = []
    total_lidos = 0

    with open(caminho_csv, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total_lidos += 1
            # Reconstroi lista de participantes
            part_str = row.get("participantes_banca", "")
            part_list = []
            if part_str:
                for p_raw in part_str.split(" | "):
                    if p_raw.strip():
                        part_list.append(parse_participante(p_raw))

            item = {
                "id": row.get("id_defesa"),
                "tipo": row.get("tipo"),
                "nivel": row.get("nivel"),
                "aluno": row.get("aluno"),
                "titulo": row.get("titulo"),
                "quando": row.get("quando"),
                "onde": row.get("onde"),
                "contato": row.get("contato"),
                "palavras_chave": row.get("palavras_chave"),
                "resumo": row.get("resumo"),
                "obs": row.get("obs"),
                "link_ical": row.get("link_ical"),
                "participantes": part_list,
            }

            is_match, termos, onde = avaliar_interseccionalidade(item, compiled_terms, scope=scope)
            if is_match:
                item["termos_encontrados"] = termos
                item["onde_encontrado"] = onde
                itens_filtrados.append(item)
                print(f"[+] [{onde}] {item['aluno']} | {item['titulo'][:55]}... ({termos})")

    print(f"\nTotal analisado: {total_lidos} | Total selecionado: {len(itens_filtrados)}")
    salvar_resultados_filtrados(itens_filtrados, output_csv, output_part_csv, output_json)


def executar_raspagem_interseccional(
    browser_type="chromium",
    delay=0.3,
    limit=None,
    custom_keywords=None,
    scope="all",
    output_csv=OUTPUT_DEFESAS_CSV,
    output_part_csv=OUTPUT_PARTICIPANTES_CSV,
    output_json=OUTPUT_DEFESAS_JSON,
):
    """Executa a raspagem com Playwright, mantendo o padrão de captcha e filtrando temas interseccionais."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("\n" + "=" * 70)
        print("ERRO: Playwright não está instalado.")
        print("Para instalar, execute:")
        print("  pip install playwright beautifulsoup4")
        print("  playwright install")
        print("=" * 70 + "\n")
        sys.exit(1)

    compiled_terms = compilar_termos(custom_keywords)

    print("=" * 70)
    print("PORTAL DE DEFESAS UTFPR - EXTRAÇÃO COM FILTRO DE INTERSECCIONALIDADE")
    print(f"URL: {URL_PORTAL}")
    print(f"Escopo do filtro: {scope}")
    print("=" * 70)

    with sync_playwright() as p:
        browser_launcher = getattr(p, browser_type, p.chromium)
        browser = browser_launcher.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        print("\nNavegando até a página inicial...")
        page.goto(URL_PORTAL)

        print("\n" + "=" * 70)
        print(">>> AÇÃO NECESSÁRIA NO NAVEGADOR:")
        print("1. O navegador foi aberto. Resolva o reCAPTCHA na janela aberta.")
        print("2. Se houver botão de consultar/enviar, clique nele.")
        print("3. Quando a lista completa com as defesas estiver visível na tela,")
        print("   volte aqui neste terminal e pressione [ENTER].")
        print("=" * 70)
        input("\n>>> Pressione [ENTER] aqui no terminal assim que a lista carregar: ")

        try:
            page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        time.sleep(1)

        # Procura a lista de defesas na página principal e em quaisquer iframes
        target_frame = None
        defesas_lista = []
        for alvo in [page] + page.frames:
            try:
                conteudo = alvo.content()
                itens = extrair_lista_defesas(conteudo)
                if len(itens) > len(defesas_lista):
                    defesas_lista = itens
                    target_frame = alvo
            except Exception:
                pass

        # Fallback local se defesas.html existir
        if not defesas_lista and os.path.exists("defesas.html"):
            print("\nAviso: Lendo lista de 1.340 defesas a partir do arquivo local 'defesas.html'...")
            with open("defesas.html", "r", encoding="utf-8") as f:
                defesas_lista = extrair_lista_defesas(f.read())
            target_frame = page

        if target_frame is None:
            target_frame = page

        print(f"\n[✓] Sucesso! Total de {len(defesas_lista)} defesas carregadas na listagem.")
        if limit:
            defesas_lista = defesas_lista[:limit]
            print(f"[i] Limite ativado: processando as primeiras {limit} defesas.")

        # Inspeciona endpoint
        endpoint_url = "https://sistemas2.utfpr.edu.br/dpls/sistema/acad00/mpDefesasPGPortal.pcDefesaAluno"

        total = len(defesas_lista)
        todas_defesas_coletadas = []
        defesas_interseccionais = []

        print(f"\n[+] Iniciando consulta e filtragem das {total} defesas...")

        for i, d in enumerate(defesas_lista, start=1):
            defesa_id = d["id"]
            tipo = d["tipo"]
            aluno_nome = d["aluno_nivel"]

            try:
                url_consulta = (
                    f"{endpoint_url}?p_defposgradtiponr={tipo}&p_alcuidvc={quote_plus(defesa_id)}"
                )

                resp = context.request.get(url_consulta)
                if resp.status == 200:
                    html_detalhe = decodificar_resposta(resp)
                    detalhes = extrair_detalhes_defesa(html_detalhe)
                else:
                    detalhes = {}

                registro = {**d, **detalhes}
                todas_defesas_coletadas.append(registro)

                # Avalia interseccionalidade
                is_match, termos, onde = avaliar_interseccionalidade(registro, compiled_terms, scope=scope)
                if is_match:
                    registro["termos_encontrados"] = termos
                    registro["onde_encontrado"] = onde
                    defesas_interseccionais.append(registro)
                    qtd_banca = len(registro.get("participantes", []))
                    print(
                        f"[{i}/{total}] [MATCH: {termos}] {aluno_nome[:38]:<38} | Banca: {qtd_banca} membros"
                    )
                else:
                    if i % 25 == 0 or i == total:
                        print(f"[{i}/{total}] Processando... ({len(defesas_interseccionais)} interseccionais encontradas até agora)")

                # Salva incrementalmente
                if len(defesas_interseccionais) > 0 and len(defesas_interseccionais) % 5 == 0:
                    salvar_resultados_filtrados(defesas_interseccionais, output_csv, output_part_csv, output_json)

                time.sleep(delay)

            except Exception as ex:
                print(f"[{i}/{total}] Erro ao processar ID {defesa_id}: {ex}")

        # Salva o arquivo final de defesas interseccionais
        salvar_resultados_filtrados(defesas_interseccionais, output_csv, output_part_csv, output_json)

        print("\n" + "=" * 70)
        print(f"Processamento concluído!")
        print(f"Total de defesas analisadas     : {len(todas_defesas_coletadas)}")
        print(f"Total pertinentes à interseccionalidade: {len(defesas_interseccionais)}")
        print("=" * 70)

        browser.close()


def main():
    parser = argparse.ArgumentParser(
        description="Extrai defesas e bancas do PPGTE-UTFPR pertinentes a temas de interseccionalidade."
    )
    parser.add_argument(
        "--from-csv",
        type=str,
        default=None,
        help="Caminho de um CSV existente (ex: defesas_com_banca.csv) para filtrar offline sem abrir o navegador.",
    )
    parser.add_argument(
        "--keywords",
        "-k",
        nargs="+",
        default=None,
        help="Palavras-chave customizadas (padrão: Interseccionalidade, Equidade, Gênero, Feminismo, Raça, Racismo, Negritude, Mulher).",
    )
    parser.add_argument(
        "--scope",
        choices=["all", "keywords", "keywords+title"],
        default="all",
        help="Campos para busca de termos: 'all' (palavras-chave, título e resumo), 'keywords' (apenas palavras-chave), ou 'keywords+title' (padrão: all).",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=OUTPUT_DEFESAS_CSV,
        help=f"Arquivo CSV de saída para as defesas (padrão: {OUTPUT_DEFESAS_CSV}).",
    )
    parser.add_argument(
        "--browser",
        choices=["chromium", "firefox"],
        default="chromium",
        help="Navegador do Playwright (padrão: chromium).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.3,
        help="Delay entre requisições em segundos (padrão: 0.3s).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limita a quantidade de defesas a processar (útil para testes).",
    )

    args = parser.parse_args()

    # Define nomes de arquivos de banca detalhada e JSON baseados no output
    base_name = os.path.splitext(args.output)[0]
    output_part_csv = f"{base_name}_bancas_detalhado.csv"
    output_json = f"{base_name}.json"

    compiled_terms = compilar_termos(args.keywords)

    if args.from_csv:
        processar_a_partir_de_csv(
            args.from_csv,
            compiled_terms=compiled_terms,
            scope=args.scope,
            output_csv=args.output,
            output_part_csv=output_part_csv,
            output_json=output_json,
        )
    else:
        executar_raspagem_interseccional(
            browser_type=args.browser,
            delay=args.delay,
            limit=args.limit,
            custom_keywords=args.keywords,
            scope=args.scope,
            output_csv=args.output,
            output_part_csv=output_part_csv,
            output_json=output_json,
        )


if __name__ == "__main__":
    main()

