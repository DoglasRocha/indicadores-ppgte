#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comparador com Fuzzy String Matching entre Docentes do PPGTE
e Coordenadores/Vice-coordenadores de Projetos de Extensão da UTFPR.
"""

import sys
import os
import re
import csv
import json
import unicodedata
import argparse

try:
    from rapidfuzz import fuzz
    RAPIDFUZZ_DISPONIVEL = True
except ImportError:
    import difflib
    RAPIDFUZZ_DISPONIVEL = False


def normalizar_texto(texto: str) -> str:
    """
    Remove acentos, pontuações, títulos acadêmicos e converte para minúsculas
    para permitir uma comparação textual justa e robusta.
    """
    if not texto:
        return ''
    
    # Remove títulos honoríficos comuns
    texto = re.sub(r'\b(prof(a)?|doutor(a)?|dr(a)?|msc|me|ma)\b\.?', '', texto, flags=re.IGNORECASE)
    
    # Decomposição unicode e remoção de marcas de acento
    nfkd = unicodedata.normalize('NFKD', texto)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    
    # Remove caracteres que não sejam letras ou números
    limpo = re.sub(r'[^a-zA-Z0-9\s]', ' ', sem_acento)
    
    # Padroniza múltiplos espaços em branco
    return ' '.join(limpo.lower().split())


def calcular_similaridade(nome1: str, nome2: str) -> dict:
    """
    Calcula múltiplos índices de similaridade fuzzy entre dois nomes.
    """
    norm1 = normalizar_texto(nome1)
    norm2 = normalizar_texto(nome2)
    
    if RAPIDFUZZ_DISPONIVEL:
        ratio = fuzz.ratio(norm1, norm2)
        sort_ratio = fuzz.token_sort_ratio(norm1, norm2)
        set_ratio = fuzz.token_set_ratio(norm1, norm2)
        
        # O score principal considera a maior pontuação entre ratio e token_sort_ratio,
        # ou token_set_ratio para casos de sobrenomes adicionais
        score_final = max(ratio, sort_ratio)
        return {
            'score': round(score_final, 2),
            'ratio': round(ratio, 2),
            'token_sort': round(sort_ratio, 2),
            'token_set': round(set_ratio, 2)
        }
    else:
        # Fallback via difflib standard library
        matcher = difflib.SequenceMatcher(None, norm1, norm2)
        ratio = round(matcher.ratio() * 100, 2)
        tokens1 = ' '.join(sorted(norm1.split()))
        tokens2 = ' '.join(sorted(norm2.split()))
        sort_ratio = round(difflib.SequenceMatcher(None, tokens1, tokens2).ratio() * 100, 2)
        score_final = max(ratio, sort_ratio)
        return {
            'score': score_final,
            'ratio': ratio,
            'token_sort': sort_ratio,
            'token_set': sort_ratio
        }


def carregar_docentes_ppgte(caminho_csv: str) -> list:
    """Carrega a lista de docentes do PPGTE a partir do CSV."""
    if not os.path.exists(caminho_csv):
        raise FileNotFoundError(f"Arquivo CSV não encontrado: {caminho_csv}")
        
    docentes = []
    with open(caminho_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            nome = row.get('Docente', '').strip()
            if nome:
                docentes.append({
                    'nome': nome,
                    'genero': row.get('Gênero', '').strip(),
                    'ano_entrada': row.get('Ano entrada', '').strip()
                })
    return docentes


def carregar_projetos(caminho_arquivo: str) -> list:
    """Carrega os projetos a partir do arquivo CSV ou JSON gerado pelo scraper."""
    if not os.path.exists(caminho_arquivo):
        raise FileNotFoundError(f"Arquivo de projetos não encontrado: {caminho_arquivo}")
        
    coordenadores_lista = []
    
    if caminho_arquivo.endswith('.json'):
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            projetos = json.load(f)
            for p in projetos:
                for c in p.get('coordenadores', []):
                    if c.strip():
                        coordenadores_lista.append({
                            'nome': c.strip(),
                            'papel': 'Coordenador(a)',
                            'projeto': p.get('nome_projeto', ''),
                            'pagina': p.get('pagina', ''),
                            'area': p.get('area', '')
                        })
                for v in p.get('vice_coordenadores', []):
                    if v.strip():
                        coordenadores_lista.append({
                            'nome': v.strip(),
                            'papel': 'Vice-coordenador(a)',
                            'projeto': p.get('nome_projeto', ''),
                            'pagina': p.get('pagina', ''),
                            'area': p.get('area', '')
                        })
    else:
        # Carrega CSV
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                coords = [c.strip() for c in row.get('coordenadores', '').split(',') if c.strip()]
                vices = [v.strip() for v in row.get('vice_coordenadores', '').split(',') if v.strip()]
                proj = row.get('nome_projeto', '')
                pag = row.get('pagina', '')
                area = row.get('area', '')
                
                for c in coords:
                    coordenadores_lista.append({
                        'nome': c,
                        'papel': 'Coordenador(a)',
                        'projeto': proj,
                        'pagina': pag,
                        'area': area
                    })
                for v in vices:
                    coordenadores_lista.append({
                        'nome': v,
                        'papel': 'Vice-coordenador(a)',
                        'projeto': proj,
                        'pagina': pag,
                        'area': area
                    })
                    
    return coordenadores_lista


def realizar_matching(docentes_ppgte: list, coordenadores_lista: list, threshold_confirmado: float = 85.0, threshold_minimo: float = 60.0):
    """
    Compara docentes com coordenadores/vice-coordenadores utilizando fuzzy matching.
    """
    resultados = []
    
    for doc in docentes_ppgte:
        nome_doc = doc['nome']
        melhor_match = None
        maior_score = 0.0
        detalhes_scores = {}
        
        for coord in coordenadores_lista:
            sim = calcular_similaridade(nome_doc, coord['nome'])
            score = sim['score']
            
            if score > maior_score:
                maior_score = score
                melhor_match = coord
                detalhes_scores = sim
                
        status = 'Não encontrado'
        if maior_score >= threshold_confirmado:
            status = 'Confirmado'
        elif maior_score >= threshold_minimo:
            status = 'Parcial / Verificar'
            
        resultados.append({
            'docente_ppgte': nome_doc,
            'genero': doc['genero'],
            'ano_entrada': doc['ano_entrada'],
            'status': status,
            'score_similaridade': maior_score,
            'detalhes_scores': detalhes_scores,
            'papel': melhor_match['papel'] if melhor_match and maior_score >= threshold_minimo else '',
            'nome_catalogo': melhor_match['nome'] if melhor_match and maior_score >= threshold_minimo else '',
            'projeto_extensao': melhor_match['projeto'] if melhor_match and maior_score >= threshold_minimo else '',
            'pagina_catalogo': melhor_match['pagina'] if melhor_match and maior_score >= threshold_minimo else '',
            'area_tematica': melhor_match['area'] if melhor_match and maior_score >= threshold_minimo else ''
        })
        
    return resultados


def exportar_resultados(resultados: list, output_csv: str, output_json: str):
    """Exporta resultados do matching para CSV e JSON."""
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    print(f"[✓] Resultados salvos em JSON: {output_json}")

    fieldnames = [
        'docente_ppgte', 'genero', 'ano_entrada', 'status', 'papel',
        'nome_catalogo', 'score_similaridade', 'projeto_extensao',
        'pagina_catalogo', 'area_tematica'
    ]
    with open(output_csv, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in resultados:
            writer.writerow({
                'docente_ppgte': r['docente_ppgte'],
                'genero': r['genero'],
                'ano_entrada': r['ano_entrada'],
                'status': r['status'],
                'papel': r['papel'],
                'nome_catalogo': r['nome_catalogo'],
                'score_similaridade': f"{r['score_similaridade']:.1f}%",
                'projeto_extensao': r['projeto_extensao'],
                'pagina_catalogo': r['pagina_catalogo'],
                'area_tematica': r['area_tematica']
            })
    print(f"[✓] Resultados salvos em CSV: {output_csv}")


def imprimir_relatorio(resultados: list):
    """Exibe relatório formatado no console."""
    confirmados = [r for r in resultados if r['status'] == 'Confirmado']
    parciais = [r for r in resultados if r['status'] == 'Parcial / Verificar']
    nao_encontrados = [r for r in resultados if r['status'] == 'Não encontrado']

    print("\n" + "="*80)
    print(" RELATÓRIO DE DOCENTES DO PPGTE EM PROJETOS DE EXTENSÃO (UTFPR CURITIBA) ")
    print("="*80)

    print(f"\n[★] DOCENTES IDENTIFICADOS COMO COORDENADORES / VICE-COORDENADORES ({len(confirmados)}):")
    print("-" * 80)
    for c in confirmados:
        print(f" • Docente:        {c['docente_ppgte']} ({c['papel']})")
        print(f"   Nome Catálogo:  {c['nome_catalogo']}")
        print(f"   Similaridade:   {c['score_similaridade']:.1f}%")
        print(f"   Projeto:        {c['projeto_extensao']}")
        print(f"   Área / Página:  {c['area_tematica']} | Página {c['pagina_catalogo']}")
        print("-" * 80)

    if parciais:
        print(f"\n[?] CORRESPONDÊNCIAS PARCIAIS / FALSOS POSITIVOS AVALIADOS ({len(parciais)}):")
        print("-" * 80)
        for p in parciais:
            print(f" • PPGTE: {p['docente_ppgte']} <--> Catálogo: {p['nome_catalogo']} ({p['score_similaridade']:.1f}%) [Projeto: {p['projeto_extensao'][:28]}...]")
        print("-" * 80)

    print(f"\n[i] Resumo Estatístico:")
    print(f" - Total de Docentes PPGTE analisados: {len(resultados)}")
    print(f" - Docentes Coordenadores Confirmados: {len(confirmados)}")
    print(f" - Docentes sem projeto no catálogo:   {len(nao_encontrados) + len(parciais)}")
    print("="*80 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Compara Docentes PPGTE com Coordenadores de Extensão usando Fuzzy Matching")
    parser.add_argument('--docentes', default="Docentes PPGTE - Página1 (1).csv", help="Caminho do CSV de Docentes PPGTE")
    parser.add_argument('--projetos', default="projetos_extensao.csv", help="Caminho do CSV/JSON de projetos gerado pelo scraper")
    parser.add_argument('--out-csv', default="docentes_projetos_extensao.csv", help="Caminho do CSV de saída")
    parser.add_argument('--out-json', default="docentes_projetos_extensao.json", help="Caminho do JSON de saída")
    parser.add_argument('--threshold-confirmado', type=float, default=85.0, help="Score mínimo para confirmação")
    parser.add_argument('--threshold-min', type=float, default=60.0, help="Score mínimo para exibir alerta parcial")
    args = parser.parse_args()

    docentes = carregar_docentes_ppgte(args.docentes)
    coordenadores = carregar_projetos(args.projetos)

    print(f"[i] Docentes PPGTE carregados: {len(docentes)}")
    print(f"[i] Coordenadores e Vice-coordenadores do catálogo: {len(coordenadores)}")

    resultados = realizar_matching(docentes, coordenadores, args.threshold_confirmado, args.threshold_min)
    exportar_resultados(resultados, args.out_csv, args.out_json)
    imprimir_relatorio(resultados)


if __name__ == '__main__':
    main()

