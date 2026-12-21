#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de extração das defesas e bancas examinadoras do PPGTE - UTFPR
Página: https://sistemas2.utfpr.edu.br/dpls/sistema/acad00/mpDefesasPGPortal.inicio?campus=CT&programa=PPGTE

Fluxo de Execução:
1. Abre o navegador na página inicial do portal de defesas.
2. Aguarda o usuário resolver o reCAPTCHA.
3. Identifica todas as defesas listadas (ou lê o HTML pós-captcha).
4. Clica / consulta os detalhes de cada defesa e extrai os participantes da banca examinadora.
5. Salva os resultados incrementalmente em:
   - defesas_com_banca.csv
   - banca_participantes_detalhado.csv
   - defesas_com_banca.json
"""

import argparse
import csv
import json
import os
import re
import sys
import time
from urllib.parse import quote_plus, urljoin
from bs4 import BeautifulSoup

URL_PORTAL = (
    "https://sistemas2.utfpr.edu.br/dpls/sistema/acad00/"
    "mpDefesasPGPortal.inicio?campus=CT&programa=PPGTE"
)

OUTPUT_DEFESAS_CSV = "defesas_com_banca.csv"
OUTPUT_PARTICIPANTES_CSV = "banca_participantes_detalhado.csv"
OUTPUT_DEFESAS_JSON = "defesas_com_banca.json"


def normalizar_texto(texto):
    """Remove espaços excessivos e quebras de linha."""
    if not texto:
        return ""
    return re.sub(r"\s+", " ", texto).strip()


def parse_participante(linha_texto):
    """
    Interpreta uma linha de participante da banca e separa em nome/titulação,
    papel (Presidente/Membro) e instituição.
    Exemplos:
      - 'Prof. Dr. Valdir Fernandes - Presidente - UTFPR'
      - 'Profa. Dra. Faimara Do Rocio Strauhs - UTFPR'
      - 'Profa. Dra. Maria Do Carmo Duarte Freitas - UNIVERSIDADE FEDERAL DO PARANÁ (UFPR)'
    """
    linha_limpa = normalizar_texto(linha_texto)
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
    """
    Faz o parsing do HTML dos detalhes de uma defesa (exemplo: defesa.html).
    Extrai:
      - Nível (Mestrado/Doutorado/Qualificação)
      - Aluno
      - Título
      - Resumo e Abstract
      - Data/Hora ('Quando')
      - Local ('Onde')
      - Pessoa de contato
      - Participantes da banca (lista detalhada)
      - Palavras-chave / Keywords
      - Observações / Link videoconferência
      - Link iCal
    """
    if not html_defesa:
        return {}

    soup = BeautifulSoup(html_defesa, "html.parser")

    # Nível e Aluno a partir dos cabeçalhos <h2>
    nivel = ""
    aluno = ""
    h2s = soup.find_all("h2")
    if len(h2s) > 1:
        texto_h2 = normalizar_texto(h2s[1].get_text())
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
                titulo = normalizar_texto(strong.get_text())

    # Helper para extrair campo por label
    def get_campo(label):
        for td in soup.find_all("td"):
            strong = td.find("strong")
            if strong and label.lower() in strong.get_text().strip().lower():
                texto_inline = td.get_text().replace(strong.get_text(), "")
                texto_inline = normalizar_texto(texto_inline)
                if texto_inline:
                    return texto_inline
                # Se não estiver na mesma célula, busca na linha seguinte
                next_tr = td.find_parent("tr").find_next_sibling("tr")
                if next_tr:
                    last_td = next_tr.find_all("td")[-1]
                    return normalizar_texto(last_td.get_text())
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

    # Extrair Participantes da Banca
    participantes = []
    for td in soup.find_all("td"):
        strong = td.find("strong")
        if strong and "participante" in strong.get_text().strip().lower():
            next_tr = td.find_parent("tr").find_next_sibling("tr")
            if next_tr:
                td_participantes = next_tr.find_all("td")[-1]
                for linha in td_participantes.stripped_strings:
                    linha_limpa = normalizar_texto(linha)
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
    """
    Extrai a lista de todas as defesas listadas na página pós-captcha.
    Retorna uma lista de dicionários com:
      - tipo (0 ou 1)
      - id (código hash da defesa, ex: 'fm+6+8')
      - aluno_nivel
      - data_local
      - titulo
    """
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
            aluno_nivel = normalizar_texto(td.get_text())

            tr = td.find_parent("tr")
            prev_tr = tr.find_previous_sibling("tr") if tr else None
            data_local = normalizar_texto(prev_tr.get_text()) if prev_tr else ""

            next_tr = tr.find_next_sibling("tr") if tr else None
            titulo = normalizar_texto(next_tr.get_text()) if next_tr else ""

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


def salvar_progresso(defesas_salvas):
    """Salva os dados coletados em CSV e JSON."""
    if not defesas_salvas:
        return

    # 1. CSV Principal das Defesas
    campos_defesas = [
        "id_defesa",
        "tipo",
        "nivel",
        "aluno",
        "titulo",
        "quando",
        "onde",
        "contato",
        "qtd_participantes_banca",
        "participantes_banca",
        "palavras_chave",
        "resumo",
        "obs",
        "link_ical",
    ]

    with open(OUTPUT_DEFESAS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos_defesas)
        writer.writeheader()
        for item in defesas_salvas:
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
                    "qtd_participantes_banca": len(item.get("participantes", [])),
                    "participantes_banca": participantes_str,
                    "palavras_chave": item.get("palavras_chave"),
                    "resumo": item.get("resumo"),
                    "obs": item.get("obs"),
                    "link_ical": item.get("link_ical"),
                }
            )

    # 2. CSV Detalhado dos Membros da Banca
    campos_participantes = [
        "id_defesa",
        "tipo",
        "nivel",
        "aluno",
        "titulo",
        "ordem_membro",
        "nome_membro",
        "papel_membro",
        "instituicao_membro",
        "texto_original",
    ]

    with open(OUTPUT_PARTICIPANTES_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos_participantes)
        writer.writeheader()
        for item in defesas_salvas:
            for idx, p in enumerate(item.get("participantes", []), start=1):
                writer.writerow(
                    {
                        "id_defesa": item.get("id"),
                        "tipo": item.get("tipo"),
                        "nivel": item.get("nivel"),
                        "aluno": item.get("aluno"),
                        "titulo": item.get("titulo"),
                        "ordem_membro": idx,
                        "nome_membro": p.get("nome"),
                        "papel_membro": p.get("papel"),
                        "instituicao_membro": p.get("instituicao"),
                        "texto_original": p.get("texto_original"),
                    }
                )

    # 3. JSON Completo
    with open(OUTPUT_DEFESAS_JSON, "w", encoding="utf-8") as f:
        json.dump(defesas_salvas, f, ensure_ascii=False, indent=2)


def carregar_ids_ja_processados():
    """Lê os IDs já presentes no CSV caso o script seja reiniciado."""
    if not os.path.exists(OUTPUT_DEFESAS_CSV):
        return set()
    ids = set()
    try:
        with open(OUTPUT_DEFESAS_CSV, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("id_defesa"):
                    ids.add(row["id_defesa"])
    except Exception:
        pass
    return ids


def executar_offline_test():
    """Modo de teste rápido com os arquivos HTML de exemplo."""
    print("=" * 60)
    print("EXECUTANDO TESTE OFFLINE COM defesas.html E defesa.html")
    print("=" * 60)

    if not os.path.exists("defesas.html") or not os.path.exists("defesa.html"):
        print("Erro: Arquivos defesas.html ou defesa.html não encontrados no diretório!")
        return

    with open("defesas.html", "r", encoding="utf-8") as f:
        defesas_lista = extrair_lista_defesas(f.read())
    print(f"Total de defesas encontradas na lista: {len(defesas_lista)}")

    with open("defesa.html", "r", encoding="utf-8") as f:
        detalhes = extrair_detalhes_defesa(f.read())

    print("\n--- Exemplo de Detalhes Extraídos da Defesa ---")
    print(f"Aluno: {detalhes.get('aluno')}")
    print(f"Nível: {detalhes.get('nivel')}")
    print(f"Título: {detalhes.get('titulo')}")
    print(f"Quando: {detalhes.get('quando')}")
    print(f"Onde: {detalhes.get('onde')}")
    print(f"Pessoa de Contato: {detalhes.get('contato')}")
    print(f"Participantes da Banca ({len(detalhes.get('participantes', []))}):")
    for idx, p in enumerate(detalhes.get("participantes", []), 1):
        print(f"  {idx}. {p['nome']} | {p['papel']} | {p['instituicao']}")

    # Teste de salvamento
    item_teste = {**defesas_lista[0], **detalhes}
    salvar_progresso([item_teste])
    print("\nArquivos de teste gerados com sucesso:")
    print(f" - {OUTPUT_DEFESAS_CSV}")
    print(f" - {OUTPUT_PARTICIPANTES_CSV}")
    print(f" - {OUTPUT_DEFESAS_JSON}")
    print("=" * 60)


def decodificar_resposta(resp):
    """
    Decodifica o corpo da resposta HTTP tentando Latin-1 / ISO-8859-1 e UTF-8.
    Sistemas Oracle PL/SQL Web Toolkit da UTFPR retornam caracteres acentuados em Latin-1.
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


def executar_raspagem(browser_type="chromium", delay=0.4, limit=None, force_click=False):
    """Executa a raspagem com Playwright."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("\n" + "=" * 70)
        print("ERRO: Playwright não está instalado.")
        print("Para instalar, execute no seu terminal:")
        print("  pip install playwright beautifulsoup4")
        print("  playwright install")
        print("=" * 70 + "\n")
        sys.exit(1)

    print("=" * 70)
    print("Iniciando navegador para acessar o portal de defesas UTFPR...")
    print(f"URL: {URL_PORTAL}")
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
        print("3. Quando a lista com as defesas estiver visível na tela do navegador,")
        print("   volte aqui neste terminal e pressione [ENTER].")
        print("=" * 70)
        input("\n>>> Pressione [ENTER] aqui no terminal assim que a lista carregar: ")

        # Aguarda a página estabilizar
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

        # Se não encontrou no DOM mas defesas.html existe no diretório, usa como fallback
        if not defesas_lista and os.path.exists("defesas.html"):
            print("\nAviso: Não detectamos a lista na página aberta, mas encontramos 'defesas.html' local.")
            print("Carregando 1.340 defesas a partir de 'defesas.html'...")
            with open("defesas.html", "r", encoding="utf-8") as f:
                defesas_lista = extrair_lista_defesas(f.read())
            target_frame = page

        while not defesas_lista:
            print("\n[!] Nenhuma defesa foi detectada na página ainda.")
            print("Por favor, verifique se a página com a lista de defesas carregou no navegador.")
            input("Pressione [ENTER] para tentar detectar novamente: ")
            for alvo in [page] + page.frames:
                try:
                    itens = extrair_lista_defesas(alvo.content())
                    if len(itens) > len(defesas_lista):
                        defesas_lista = itens
                        target_frame = alvo
                except Exception:
                    pass
            if not defesas_lista and os.path.exists("defesas.html"):
                with open("defesas.html", "r", encoding="utf-8") as f:
                    defesas_lista = extrair_lista_defesas(f.read())
                target_frame = page
                break

        if target_frame is None:
            target_frame = page

        print(f"\n[✓] Sucesso! Total de {len(defesas_lista)} defesas carregadas.")
        if limit:
            defesas_lista = defesas_lista[:limit]
            print(f"[i] Limite ativado: processando as primeiras {limit} defesas.")

        # Inspeciona a função fsDefesaAluno no JavaScript da página para descobrir o endpoint
        js_func = ""
        try:
            js_func = target_frame.evaluate("() => window.fsDefesaAluno ? window.fsDefesaAluno.toString() : ''")
        except Exception:
            pass
        if js_func:
            print(f"\nDefinição JavaScript de fsDefesaAluno:\n{js_func}")



        # Variáveis para capturar respostas de rede feitas pelo clique/chamada
        ultimas_respostas = {}

        def on_response(resp):
            try:
                url = resp.url
                if "mpDefesasPGPortal" in url and "inicio" not in url:
                    ultimas_respostas["url"] = url
                    ultimas_respostas["status"] = resp.status
                    ultimas_respostas["corpo"] = decodificar_resposta(resp)
            except Exception:
                pass

        page.on("response", on_response)

        # Testa a primeira defesa para identificar o mecanismo (AJAX ou Modal)
        primeira = defesas_lista[0]
        print(f"\nInvocando primeira defesa ({primeira['id']} - {primeira['aluno_nivel'][:40]})...")

        try:
            target_frame.evaluate(f"fsDefesaAluno({primeira['tipo']}, '{primeira['id']}')")
        except Exception as e:
            try:
                el = target_frame.locator(f'[onclick*="{primeira["id"]}"]').first
                el.click()
            except Exception:
                pass

        page.wait_for_timeout(2000)

        endpoint_url = ultimas_respostas.get("url")
        if endpoint_url:
            print(f"[✓] Requisição de rede interceptada com sucesso:")
            print(f"    URL: {endpoint_url}")
        elif js_func:
            match = re.search(r"['\"](mpDefesasPGPortal\.[^'\"]+)['\"]", js_func)
            if match:
                endpoint_url = urljoin(page.url, match.group(1))
                print(f"[✓] Endpoint identificado pelo código JS: {endpoint_url}")

        # Fecha eventual modal aberto no teste
        try:
            page.keyboard.press("Escape")
            fechar_btn = target_frame.locator('.ui-dialog-titlebar-close, button.close, [data-dismiss="modal"]')
            if fechar_btn.count() > 0 and fechar_btn.first.is_visible():
                fechar_btn.first.click()
        except Exception:
            pass

        # Carrega progresso anterior para permitir retomada
        ids_ja_processados = carregar_ids_ja_processados()
        if ids_ja_processados:
            print(f"Retomando progresso: {len(ids_ja_processados)} defesas já foram processadas anteriormente.")

        dados_completos = []
        # Se já existia JSON salvo, recarrega
        if os.path.exists(OUTPUT_DEFESAS_JSON):
            try:
                with open(OUTPUT_DEFESAS_JSON, "r", encoding="utf-8") as f:
                    dados_completos = json.load(f)
            except Exception:
                pass

        total = len(defesas_lista)
        processadas_nesta_execucao = 0

        # MODO 1: Se detectamos um endpoint AJAX ou se podemos consultar diretamente via sessão do navegador
        usar_requisicoes_diretas = (endpoint_url is not None) and not force_click

        if usar_requisicoes_diretas:
            print("\nModo Otimizado Ativado (Consultas diretas via sessão autenticada do navegador).")
            # Extrai a base da URL do endpoint (ex: mpDefesasPGPortal.pcMostraDefesa...)
            base_endpoint = endpoint_url.split("?")[0]

            for i, d in enumerate(defesas_lista, start=1):
                defesa_id = d["id"]
                tipo = d["tipo"]
                aluno_nome = d["aluno_nivel"]

                if defesa_id in ids_ja_processados:
                    continue

                try:
                    # Constrói os parâmetros
                    # O padrão da UTFPR no iCal é p_defposgradtiponr e p_alcuidvc
                    url_consulta = (
                        f"{base_endpoint}?p_defposgradtiponr={tipo}&p_alcuidvc={quote_plus(defesa_id)}"
                    )

                    # Executa a requisição aproveitando os cookies e sessão do Playwright
                    resp = context.request.get(url_consulta)
                    if resp.status == 200:
                        html_detalhe = decodificar_resposta(resp)
                        detalhes = extrair_detalhes_defesa(html_detalhe)
                    else:
                        print(f"[{i}/{total}] HTTP {resp.status} para {aluno_nome}")
                        detalhes = {}

                    registro = {**d, **detalhes}
                    dados_completos.append(registro)
                    ids_ja_processados.add(defesa_id)
                    processadas_nesta_execucao += 1

                    qtd_banca = len(detalhes.get("participantes", []))
                    print(
                        f"[{i}/{total}] {aluno_nome[:45]:<45} | Banca: {qtd_banca} membros"
                    )

                    # Salva a cada 5 registros
                    if processadas_nesta_execucao % 5 == 0:
                        salvar_progresso(dados_completos)

                    time.sleep(delay)

                except Exception as ex:
                    print(f"[{i}/{total}] Erro ao processar ID {defesa_id}: {ex}")

        else:
            # MODO 2: Invocação direta de cada defesa pela interface (Fallback)
            print("\nModo Interface Ativado (Invocando cada defesa no navegador)...")
            elementos = target_frame.locator('td[onclick*="fsDefesaAluno"]').all()

            for i, d in enumerate(defesas_lista, start=1):
                if limit and i > limit:
                    break

                defesa_id = d["id"]
                tipo = d["tipo"]
                aluno_nome = d["aluno_nivel"]

                if defesa_id in ids_ja_processados:
                    continue

                try:
                    # Limpa resposta anterior
                    ultimas_respostas.clear()

                    # Invocação via JavaScript diretamente no frame
                    try:
                        target_frame.evaluate(f"fsDefesaAluno({tipo}, '{defesa_id}')")
                    except Exception:
                        el = target_frame.locator(f'[onclick*="{defesa_id}"]').first
                        el.scroll_into_view_if_needed()
                        el.click()

                    page.wait_for_timeout(int(delay * 1000) + 400)

                    # Se uma resposta de rede foi capturada, usa ela (mais limpa)
                    if ultimas_respostas.get("corpo"):
                        html_detalhe = ultimas_respostas["corpo"]
                    else:
                        dialog = target_frame.locator(".ui-dialog:visible, .modal.show, #divDefesa, center table")
                        if dialog.count() > 0:
                            html_detalhe = dialog.first.inner_html()
                        else:
                            html_detalhe = target_frame.content()

                    detalhes = extrair_detalhes_defesa(html_detalhe)
                    registro = {
                        "id": defesa_id,
                        "tipo": tipo,
                        "aluno_nivel": aluno_nome,
                        **detalhes,
                    }

                    dados_completos.append(registro)
                    ids_ja_processados.add(defesa_id)
                    processadas_nesta_execucao += 1

                    qtd_banca = len(detalhes.get("participantes", []))
                    print(
                        f"[{i}/{total}] {aluno_nome[:45]:<45} | Banca: {qtd_banca} membros"
                    )

                    # Fecha modal se estiver aberto
                    try:
                        page.keyboard.press("Escape")
                        fechar_btn = target_frame.locator('.ui-dialog-titlebar-close, button.close, [data-dismiss="modal"]')
                        if fechar_btn.count() > 0 and fechar_btn.first.is_visible():
                            fechar_btn.first.click()
                    except Exception:
                        pass

                    if processadas_nesta_execucao % 5 == 0:
                        salvar_progresso(dados_completos)

                except Exception as ex:
                    print(f"[{i}/{total}] Erro ao clicar no item {i}: {ex}")

        # Salva o resultado final
        salvar_progresso(dados_completos)
        print("\n" + "=" * 70)
        print(f"Extração concluída com sucesso! Total processado: {len(dados_completos)}")
        print(f"Resultados salvos em:")
        print(f"  1. {OUTPUT_DEFESAS_CSV} (uma linha por defesa com resumo e banca)")
        print(f"  2. {OUTPUT_PARTICIPANTES_CSV} (uma linha por participante da banca)")
        print(f"  3. {OUTPUT_DEFESAS_JSON} (arquivo JSON estruturado completo)")
        print("=" * 70)

        browser.close()


def main():
    parser = argparse.ArgumentParser(
        description="Extrai defesas e membros da banca do PPGTE - UTFPR."
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Executa o teste offline do parser usando defesas.html e defesa.html locais.",
    )
    parser.add_argument(
        "--browser",
        choices=["chromium", "firefox"],
        default="chromium",
        help="Tipo de navegador do Playwright a ser aberto (padrão: chromium).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.4,
        help="Intervalo em segundos entre as requisições (padrão: 0.4s).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limita o número de defesas para processar (útil para testes).",
    )
    parser.add_argument(
        "--mode",
        choices=["auto", "click"],
        default="auto",
        help="Modo de extração: 'auto' (detecta endpoint e usa requisições de sessão) ou 'click' (clica na interface).",
    )

    args = parser.parse_args()

    if args.test:
        executar_offline_test()
    else:
        executar_raspagem(
            browser_type=args.browser,
            delay=args.delay,
            limit=args.limit,
            force_click=(args.mode == "click"),
        )


if __name__ == "__main__":
    main()

